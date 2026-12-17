"""Bind the paper handoff to the measured study and the selected paper type."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from check_scientific_scale import digest, evaluate_matrix, evidence_file, infer_matrix_from_idea_dir, load_structured
from check_idea_report import verify_idea_receipt


def linked_study(root: Path) -> bool:
    """Distinguish enrolled revisions from incoming manuscripts without a study."""
    receipt = root / "logs/scientific_scale_gate.json"
    if receipt.exists() or receipt.is_symlink():
        return True
    for ext in ("json", "yaml", "yml"):
        name = f"logs/claim_map.{ext}"
        if (root / name).is_file():
            data = load_structured(evidence_file(root, name))
            if isinstance(data, dict) and ("brief_format" in data or any(
                    isinstance(row, dict) and "result_sentence" in row for row in data.get("claims") or [])):
                return True
    return False


def current_study(root: Path, paper_type: str | None = None) -> dict:
    matrix = infer_matrix_from_idea_dir(root)
    if paper_type is not None and matrix.get("paper_type") != paper_type:
        raise ValueError("scientific scale: selected paper type differs from the frozen matrix")
    current = evaluate_matrix(matrix, verify_dir=root)
    if current["verdict"] != "PASS":
        raise ValueError("scientific scale: " + " | ".join(current["errors"]))
    receipt = root / "logs/scientific_scale_gate.json"
    if not receipt.is_file():
        raise ValueError("scientific scale: save the verified gate receipt before the handoff")
    saved = json.loads(receipt.read_text(encoding="utf-8"))
    for key in ("verdict", "matrix_sha256", "evidence_sha256", "paper_type", "contribution_track"):
        if not isinstance(saved, dict) or saved.get(key) != current[key]:
            raise ValueError("scientific scale: stale receipt; rerun the gate on current evidence")
    study = {key: current[key] for key in ("paper_type", "matrix_sha256", "evidence_sha256", "contribution_track")}
    idea_sha = verify_idea_receipt(root)
    if idea_sha:
        study["idea_sha256"] = idea_sha
    if "population" in current:
        if saved.get("population") != current["population"]:
            raise ValueError("scientific scale: stale population audit")
        study["population"] = current["population"]
    if "training_audit" in current:
        if saved.get("training_audit") != current["training_audit"]:
            raise ValueError("scientific scale: stale training audit")
        study["training_audit"] = current["training_audit"]
    if "result_replay" in current:
        if saved.get("result_replay") != current["result_replay"]:
            raise ValueError("scientific scale: stale result check; rerun the gate on current evidence")
        study["result_replay"] = current["result_replay"]
    return study


def plain_span(text: str) -> str:
    """Normalize ligatures, typographic signs and line wrapping, preserving digits and units."""
    text = unicodedata.normalize("NFKC", text).replace("−", "-").replace(r"\%", "%")
    text = re.sub(r"(?<=\w)-[ \t]*\n\s*(?=[a-z])", "", text)
    return re.sub(r"\s+", "", text).casefold()


def delivery_numbers(root: Path, study: dict, body_pages: list[str]) -> dict | None:
    """At full delivery bind the claim map and distinguish replay from a documented external check."""
    replay = study.get("result_replay")
    if not replay:
        return None  # formal and primary qualitative studies have separate evidence roles
    from check_claim_map import check_claim_map
    import result_sentence
    paths = [root / "logs" / f"claim_map.{ext}" for ext in ("yaml", "yml", "json")]
    maps = [p for p in paths if p.is_file()]
    if len(maps) != 1:
        raise ValueError("keep one active logs/claim_map.yaml, .yml or .json for the empirical paper")
    path = evidence_file(root, str(maps[0].relative_to(root)))
    data = load_structured(path)
    if not isinstance(data, dict):
        raise ValueError("expected a claim map object")
    checked = check_claim_map(data, root, strict=True)
    if checked["errors"]:
        raise ValueError(" | ".join(checked["errors"]))
    if data.get("brief_format") == result_sentence.FORMAT:
        if data.get("matrix_sha256") != study["matrix_sha256"] or data.get("inputs") != study["evidence_sha256"]:
            raise ValueError("stale result brief. Regenerate after replay")
        if "registered_decision" not in data or data["registered_decision"] != result_sentence.decision(study):
            raise ValueError("registered result decision differs from the verified study")
    pages = [plain_span(p) for p in body_pages]
    matches = {}
    for claim in data["claims"]:
        if "result_sentence" in claim:
            try:
                result_sentence.check_replay(claim, replay)
            except (KeyError, ValueError, IndexError, TypeError) as exc:
                raise ValueError(f"{claim['id']}: invalid result sentence for this study: {exc}") from exc
        if claim["type"] == "headline" and claim["status"] != "supported":
            raise ValueError(f"{claim['id']}: narrow or demote a partially supported headline")
        if not any("display" in item for item in claim["evidence"]):
            continue
        if claim["type"] == "table_only":
            continue
        needle = plain_span(claim["text"])
        hits = [i for i, page in enumerate(pages, 1) if needle in page]
        if not hits:
            raise ValueError(f"{claim['id']}: numerical claim missing from the compiled body. "
                             "Use a short verbatim span from one page, including the result and unit.")
        matches[claim["id"]] = hits
    result = dict(claim_map_sha256=digest(path), checked_numbers=checked["checked_numbers"],
                  verified_result_sentences=checked["verified_result_sentences"],
                  manual_semantic_review=checked["manual_semantic_review"],
                  matched_body_pages=matches)
    if replay["status"] == "REPLAYED":
        primary = False
        covered = set()
        reference = (study.get("training_audit") or {}).get("summary", {}).get("reference")
        compared_reference = set()
        for claim in data["claims"]:
            for item in claim["evidence"]:
                if not item.get("display") or item.get("metric") != replay["metric"]:
                    continue
                if item["run_id"] != replay["run_id"] and claim["type"] != "headline":
                    continue
                loc = item["json_path"]
                interval = loc.startswith("intervals.") or (loc == "confidence" and "condition" not in item)
                source = "intervals_path" if interval else "scores_path"
                if ((root / item["path"]).resolve() != (root / replay[source]).resolve()
                        or item["run_id"] != replay["run_id"] or item["split"] != replay["split"]
                        or item["method"] != replay["method"]):
                    raise ValueError(f"{claim['id']}: use the replayed file and confirmed run, split and method")
                if (claim["id"] in matches and claim["status"] == "supported"
                        and loc in ("scores." + replay["method"], "deltas." + replay["comparator"])):
                    primary = True
                    if loc == "deltas." + replay["comparator"] and "condition" in item:
                        covered.add((item["dataset"], item["condition"]))
                if (reference and claim["id"] in matches and claim["status"] == "supported"
                        and loc == "deltas." + reference
                        and item.get("condition") == (replay.get("design") or {}).get("primary_condition")):
                    compared_reference.add(item.get("dataset"))
        if not primary:
            raise ValueError("link a supported body result to the replayed primary score or difference")
        references_needed = set(replay.get("conditions") or {}) if replay.get("design") else {None}
        if reference and references_needed - compared_reference:
            raise ValueError("report the primary-condition difference against the registered reference " + reference)
        design = replay.get("design")
        if design:
            required = {(ds, design[key]) for ds in replay["conditions"]
                        for key in ("primary_condition", "control_condition")}
            if required - covered:
                raise ValueError("show the signed primary difference for both focal and control conditions "
                                 f"in the body. Missing {sorted(required - covered)}")
        return dict(result, status="REPLAYED")

    # Preserve an independent report for judge scores or unsupported estimators.
    check_file = evidence_file(root, "reviews/numeric_recheck.json")
    record = load_structured(check_file)
    if (not isinstance(record, dict) or record.get("verdict") != "CONSISTENT" or
            any(record.get(k) != study[k] for k in ("matrix_sha256", "evidence_sha256")) or
            any(not isinstance(record.get(k), str) or not record[k].strip() for k in ("reviewer", "run_id", "procedure"))):
        raise ValueError("missing or stale independent check of the headline numbers")
    report = evidence_file(root, record.get("report"))
    if (report in (check_file, path) or not report.read_bytes().strip() or digest(report) != record.get("report_sha256")
            or record.get("claim_map_sha256") != result["claim_map_sha256"]):
        raise ValueError("missing or changed independent numerical report")
    return dict(result, status="EXTERNAL_RECORD", record_sha256=digest(check_file), report_sha256=digest(report))

