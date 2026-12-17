#!/usr/bin/env python3
"""Strict, evidence-oriented ACL artifact gate.

This gate complements the narrower contract checkers. It fails when a paper has
only a fluent draft but lacks full-text related-work evidence, a claim map,
data/figure provenance, or a real compiled PDF at the exact body-page target.
When the paper makes a formal or mathematical claim, ``--require-derivation``
also enforces a non-decorative formula-to-code-to-experiment chain. A PASS is
artifact readiness for independent review, never a promise of acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pdf_layout import body_page_target, gate_config, inspect_pdf
from check_idea_report import verify_idea_receipt
from literature_records import limits, read_file
from manuscript import bibliography_files, manuscript_text


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def load_yaml(path: Path) -> Any:
    try:
        import yaml
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def recent_fulltexts(path: Path) -> tuple[int, int, list[str]]:
    return read_file(path, legacy=True)


def check(
    idea: Path,
    min_appendix: int,
    expected_body_pages: int,
    require_derivation: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    paper = idea / "paper"
    tex_path = paper / "main.tex"
    if not tex_path.exists():
        # Support projects that keep the source one level deeper, but report the
        # canonical path so the caller can repair the layout.
        nested = paper / "paper" / "main.tex"
        tex_path = nested if nested.exists() else tex_path
    try:
        tex = manuscript_text(tex_path)
    except (OSError, ValueError) as exc:
        errors.append(str(exc))
        tex = ""
    if not tex:
        errors.append("paper/main.tex is missing")
    if not bibliography_files(tex_path, tex):
        errors.append("manuscript must contain a bibliography")
    has_formula = bool(
        re.search(r"\\begin\{(?:equation|align|gather|multline)\*?\}|\\\[|\\\(", tex)
    )
    derivation_spec = idea / "logs/derivation/derivation.yaml"
    has_derivation = derivation_spec.exists()
    if not has_formula:
        message = "manuscript has no mathematical display or inline formula"
        (errors if require_derivation else warnings).append(message)
    if has_formula and not re.search(
        r"(?:eq:|Equation|formula|objective|loss|estimator)", tex, re.I
    ):
        warnings.append("manuscript has a formula but does not connect it to prose")
    if has_derivation and not re.search(
        r"(?:Experiments|Results).*?(?:eq:|formula|deriv|verify|gradient|bound)",
        tex,
        re.I | re.S,
    ):
        errors.append("Experiments do not explicitly verify the derived quantity")
    if require_derivation and not has_derivation:
        errors.append("missing derivation spec: logs/derivation/derivation.yaml")

    evidence_total, evidence_recent, evidence_errors = recent_fulltexts(idea / "logs" / "literature_evidence.jsonl")
    if not evidence_errors:
        from verify_sources import verify_file
        try:
            verify_file(idea, idea / "logs/literature_evidence.jsonl")
        except (ValueError, OSError) as exc:
            errors.append(f"source pages: {exc}")
    min_fulltext, min_recent = limits()
    if evidence_total < min_fulltext:
        errors.append(f"need at least {min_fulltext} full-text literature records, found {evidence_total}")
    if evidence_recent < min_recent:
        errors.append(f"need at least {min_recent} recent full-text records from the last two years, found {evidence_recent}")
    errors.extend(evidence_errors)
    try:
        verify_idea_receipt(idea)
    except (ValueError, OSError, RuntimeError) as exc:
        errors.append(f"idea review: {exc}")

    required = {
        "idea report": idea / "logs/idea_lab/idea-lab.json",
        "idea gate": idea / "logs/idea_lab/idea_gate.json",
        "claim map": idea / "logs/claim_map.yaml",
        "math verification": idea / "reviews/math_verification.md",
        "appendix map": idea / "logs/appendix_map.json",
        "data card": idea / "data/dataset_card.md",
        "split manifest": idea / "data/splits.json",
        "acquisition manifest": idea / "data/acquisition.yaml",
        "figure spec": idea / "docs/figure/spec.yaml",
        "visual audit": idea / "reviews/visual_audit.md",
    }
    maps = [idea / "logs" / f"claim_map.{ext}" for ext in ("yaml", "yml", "json")]
    active = [p for p in maps if p.is_file()]
    if len(active) > 1:
        errors.append("multiple claim maps. Keep one current map in logs/")
    elif active:
        from check_claim_map import check_claim_map
        from contract_lib import load_structured
        required["claim map"] = active[0]
        try:
            checked = check_claim_map(load_structured(active[0]), idea, strict=True)
            errors.extend(f"claim map: {msg}" for msg in checked["errors"])
            warnings.extend(f"claim map: {msg}" for msg in checked["warnings"])
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append(f"claim map: {exc}")
    if not required["split manifest"].exists():
        processed_split = idea / "data/processed/splits.json"
        if processed_split.exists():
            required["split manifest"] = processed_split
    if not required["acquisition manifest"].exists():
        # Older runs may have kept the source manifest under processed data.
        processed_manifest = idea / "data/processed/manifest.json"
        if processed_manifest.exists():
            required["acquisition manifest"] = processed_manifest
        else:
            warnings.append(
                "missing data/acquisition.yaml; document the source, version, "
                "license, and retrieval command"
            )
    if not required["figure spec"].exists():
        for candidate in (idea / "logs/figure/spec.yaml", idea / "figures/spec.yaml"):
            if candidate.exists():
                required["figure spec"] = candidate
                break
    for label, path in required.items():
        if not path.exists():
            message = f"missing {label}: {path.relative_to(idea)}"
            if label in {"math verification"} and not has_derivation:
                warnings.append(message)
            elif label == "acquisition manifest":
                # Already reported above with the concrete repair hint.
                continue
            elif label == "appendix map" and min_appendix <= 0:
                warnings.append(message)
            else:
                errors.append(message)

    derivation = load_yaml(derivation_spec) if has_derivation else None
    if require_derivation and not isinstance(derivation, dict):
        errors.append("derivation spec is missing or not a valid YAML object")
    if isinstance(derivation, dict):
        for field in ("theory_contribution", "nontriviality", "counterexamples", "formula_code_map", "experiment_verifications"):
            if not derivation.get(field):
                errors.append(f"derivation must contain non-decorative field {field}")
        if not derivation.get("paper_locations", {}).get("body") or not derivation.get("paper_locations", {}).get("experiments"):
            errors.append("derivation must map to both Method and Experiments")

    min_last_page_chars = int(gate_config().get("last_body_page_min_chars", 400))
    pdf = inspect_pdf(paper / "main.pdf", expected_body_pages, min_last_page_chars)
    if pdf.get("status") == "MISSING" and (paper / "paper" / "main.pdf").exists():
        pdf = inspect_pdf(paper / "paper" / "main.pdf", expected_body_pages, min_last_page_chars)
    if pdf.get("status") != "READABLE":
        errors.append("compiled paper PDF is missing or unreadable")
    else:
        if pdf["last_body_page_sparse_trailing_column"]:
            warnings.append("last body page has a sparse trailing right column; inspect the rendered page")
        body = pdf.get("body_pages")
        if body != expected_body_pages:
            errors.append(
                f"body must be exactly {expected_body_pages} pages before References, found {body}; "
                "References and appendices are excluded"
            )
        if min_appendix > 0 and (pdf.get("appendix_pages") or 0) < min_appendix:
            errors.append(f"compiled appendix must be at least {min_appendix} pages, found {pdf.get('appendix_pages')}")
        if pdf.get("appendix_start_page"):
            if not pdf.get("references_page") or pdf["appendix_start_page"] <= pdf["references_page"]:
                errors.append("appendix must start after References")

    appendix = load_json(required["appendix map"])
    if not required["appendix map"].exists() and min_appendix <= 0:
        warnings.append("no appendix map; keep an empty appendix or document why none is needed")
    elif isinstance(appendix, dict):
        sections = appendix.get("sections") or []
        pages = sum(section.get("pages", 0) for section in sections if isinstance(section, dict))
        if min_appendix > 0 and pages < min_appendix:
            errors.append(f"appendix plan budget must be at least {min_appendix} pages, found {pages}")

    verdict = "PASS" if not errors else "BLOCKED"
    return {
        "schema_version": "1.0", "checked_at": datetime.now(timezone.utc).isoformat(),
        "idea_dir": str(idea), "verdict": verdict, "errors": errors, "warnings": warnings,
        "pdf": pdf, "literature": {"fulltext": evidence_total, "recent_fulltext": evidence_recent},
        "active_tex_sha256": hashlib.sha256(tex.encode()).hexdigest() if tex else None,
        "source_sha256": sha256(tex_path) if tex_path.exists() else None,
        "note": "PASS means the artifact can enter independent review. It does not establish ACL acceptance.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--idea-dir", type=Path, required=True)
    parser.add_argument("--paper-type", choices=("long", "short"), default="long")
    parser.add_argument("--body-pages", type=int, default=None, help="Explicit body-page target; defaults to long=8 or short=4")
    parser.add_argument("--min-appendix", type=int, default=0)
    parser.add_argument(
        "--require-derivation",
        action="store_true",
        help="require a formal derivation contract and its empirical verification",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--record-stats", action="store_true", help="Append this check to run telemetry")
    args = parser.parse_args()
    body_pages = body_page_target(args.paper_type, args.body_pages)
    payload = check(
        args.idea_dir.resolve(),
        args.min_appendix,
        body_pages,
        args.require_derivation,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.record_stats:
        from record_stats import auto_record_stage
        auto_record_stage(Path(args.idea_dir).resolve(), "acl_quality", payload["verdict"],
                          "passed" if payload["verdict"] == "PASS" else "blocked", str(args.output))
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
