"""Read ordered mock reviews, retain open issues and route evidence-based revisions."""
import hashlib
import json
import re
from pathlib import Path


REPAIR_HOPS = ("data_gate", "pilot", "experiment", "analysis", "figures", "writing", "citation_audit")
TARGETS = {"data": "data_gate", "method": "pilot", "experiment": "experiment",
           "analysis": "analysis", "figures": "figures", "writing": "writing", "citations": "citation_audit"}


def panel_mean(policy, decision, directory):
    """Validate the separately authored reports bound to this PDF, then average their scores."""
    if not isinstance(policy, dict):
        raise ValueError("invalid review policy")
    count, threshold, maximum = (policy.get(k) for k in ("reviewers", "minimum_mean", "scale_max"))
    if (type(count) is not int or count < 1 or type(maximum) is not int or maximum < 1
            or type(threshold) not in (int, float) or not 1 <= threshold <= maximum):
        raise ValueError("invalid mock-review policy: reviewers, minimum_mean, scale_max")
    panel = decision.get("panel")
    if not isinstance(panel, list) or len(panel) != count:
        raise ValueError(f"round {decision['round']} requires {count} separate reviewer reports")
    authors, reports, scores = set(), set(), []
    contents, sessions = set(), set()
    for entry in panel:
        if not isinstance(entry, dict):
            raise ValueError("invalid review panel entry")
        author, score, name = (entry.get(k) for k in ("reviewer", "score", "report"))
        if (not isinstance(author, str) or not author.strip() or author.strip().casefold() in authors
                or type(score) not in (int, float) or not 1 <= score <= maximum
                or not isinstance(name, str)):
            raise ValueError("missing or repeated reviewer or invalid score")
        path = (directory / name).resolve()
        if (not path.is_relative_to(directory.resolve()) or path in reports or not path.is_file()
                or path.parent == directory.resolve() and path.name.startswith("mock_review_round_")):
            raise ValueError("review report must be a distinct reviewer file in reviews/")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != entry.get("report_sha256"):
            raise ValueError(f"changed reviewer report: {name}")
        note = raw.decode("utf-8")
        match = re.search(r"(?im)^Score:\s*(\d+(?:\.\d+)?)\s*/\s*(\d+)\s*$", note)
        if (decision["pdf_sha256"] not in note or not match or float(match[1]) != score
                or int(match[2]) != maximum):
            raise ValueError(f"review score or PDF mismatch in {name}")
        # Changing a path, PDF hash or score line does not create a second opinion.
        body = re.sub(r"(?im)^\s*(?:score|pdf|reviewer|session(?:_id)?|model_family)\s*:.*$", "",
                      note.replace(decision["pdf_sha256"], ""))
        signature = " ".join(body.casefold().split())
        if not signature or signature in contents:
            raise ValueError(f"empty or duplicate reviewer report content: {name}")
        contents.add(signature)
        if policy.get("require_sources") is True or "session_id" in entry:
            session, source = entry.get("session_id"), entry.get("source")
            if (not isinstance(session, str) or not session.strip() or session.strip() in sessions
                    or source not in ("model", "human")):
                raise ValueError("each reviewer needs a distinct session_id and a model or human source")
            if source == "model" and (not isinstance(entry.get("model_family"), str) or not entry["model_family"].strip()):
                raise ValueError(f"missing model family for {author}")
            sessions.add(session.strip())
        authors.add(author.strip().casefold())
        reports.add(path)
        scores.append(score)
    result = sum(scores) / count
    if decision.get("verdict") == "PASS" and result < threshold:
        raise ValueError(f"review mean {result:.3g} below required {threshold}")
    return result


def review_history(root: Path, pdf: Path) -> dict:
    directory = root / "reviews"
    numbered = {}
    for path in directory.glob("mock_review_round_*"):
        match = re.fullmatch(r"mock_review_round_([1-9][0-9]*)\.(md|json)", path.name)
        if match:
            numbered.setdefault(int(match[1]), {})[match[2]] = path
    if not numbered:
        raise ValueError("no mock-review rounds recorded")
    policy_path = root / "logs" / "review_policy.json"
    policy = json.loads(policy_path.read_text(encoding="utf-8")) if policy_path.is_file() else None
    issues = {}
    for expected, number in enumerate(sorted(numbered), 1):
        pair = numbered[number]
        if number != expected or set(pair) != {"md", "json"}:
            raise ValueError(f"round {expected} needs its numbered Markdown review and JSON decision")
        if not pair["md"].read_text(encoding="utf-8").strip():
            raise ValueError(f"empty review in round {number}")
        data = json.loads(pair["json"].read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("round") != number:
            raise ValueError(f"invalid round number in {pair['json'].name}")
        verdict = data.get("verdict")
        if verdict not in ("PASS", "REVISE", "BLOCKED"):
            raise ValueError(f"invalid verdict in round {number}")
        assessment = data.get("assessment")
        if not isinstance(assessment, str) or not assessment.strip() or not re.fullmatch("[0-9a-f]{64}", str(data.get("pdf_sha256"))):
            raise ValueError(f"round {number} needs a substantive assessment and the reviewed PDF hash")
        if policy is None and "panel" in data:
            raise ValueError("panel present without its original logs/review_policy.json")
        mean = panel_mean(policy, data, directory) if policy is not None else None
        rows = data.get("findings")
        if not isinstance(rows, list):
            raise ValueError(f"round {number} needs a findings list")
        seen = set()
        for row in rows:
            if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k].strip()
                                                    for k in ("id", "issue", "criterion", "target", "status")):
                raise ValueError(f"incomplete finding in round {number}")
            key = row["id"]
            if key in seen or row["target"] not in TARGETS or row["status"] not in ("open", "resolved", "scoped"):
                raise ValueError(f"invalid or repeated finding {key} in round {number}")
            seen.add(key)
            if key in issues and row["criterion"] != issues[key]["criterion"]:
                raise ValueError(f"closure criterion changed for {key}; record a separate finding")
            if key in issues and row["target"] != issues[key]["target"]:
                raise ValueError(f"target changed for {key}; record a separate finding")
            if row["status"] == "resolved" and row["target"] in {"method", "experiment"}:
                if not isinstance(row.get("run_id"), str) or not row["run_id"].strip():
                    raise ValueError(f"closure of {key} needs the verification run ID and its measured output")
            if row["status"] != "open":
                evidence = row.get("evidence")
                if not isinstance(evidence, str) or not evidence.strip():
                    raise ValueError(f"closure of {key} needs an evidence file")
                path = (root / evidence).resolve()
                if not path.is_relative_to(root.resolve()) or not path.is_file() or not path.stat().st_size:
                    raise ValueError(f"missing project evidence for {key}: {evidence}")
            issues[key] = row
        open_issues = [row for row in issues.values() if row["status"] == "open"]
        if verdict == "PASS" and open_issues:
            raise ValueError(f"round {number} passes with unresolved issues: {[row['id'] for row in open_issues]}")
        if verdict != "PASS" and not open_issues:
            raise ValueError(f"{verdict} needs an actionable open finding")
    if not pdf.is_file() or hashlib.sha256(pdf.read_bytes()).hexdigest() != data["pdf_sha256"]:
        raise ValueError("latest mock review does not cover the current PDF")
    targets = {TARGETS[row["target"]] for row in open_issues}
    resume = next((hop for hop in REPAIR_HOPS if hop in targets), None)
    return {"panel_mean": mean, "round": number, "verdict": verdict, "resume_at": resume,
            "review_evidence": ("LEGACY_UNSCORED" if policy is None else
                                "SOURCE_RECORDS" if policy.get("require_sources") is True else "REPORTS_ONLY"),
            "open_issues": open_issues, "reviewed_pdf_sha256": data["pdf_sha256"]}
