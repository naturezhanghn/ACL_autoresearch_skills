"""Read-only, fail-closed ACL paper/artifact audit.

The default mode emits a descriptive snapshot. ``--strict`` enforces the
project's exactly-8 body pages, optional appendix floor, and required evidence
artifacts.
No check here decides scientific novelty or conference acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from manuscript import bibliography_files, manuscript_text
from pdf_layout import body_page_target, inspect_pdf as inspect_pdf_layout
from review_feedback import review_history


def load_json(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def locate_stats(root: Path, idea_name: str) -> dict:
    candidates = [
        root / "_auto_research_stats" / f"{idea_name}_stats.json",
        root.parent / "_auto_research_stats" / f"{idea_name}_stats.json",
        root / "logs" / f"{idea_name}_stats.json",
        root / "_stats" / f"{idea_name}_stats.json",
    ]
    for path in candidates:
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as error:
                return {"path": str(path.relative_to(root.parent)), "status": "INVALID_JSON", "error": str(error)}
            return {
                "path": str(path.relative_to(root.parent)),
                "status": data.get("status", "UNSPECIFIED"),
                "token_basis": data.get("tokens", {}).get("source", "UNSPECIFIED"),
                "estimated": data.get("tokens", {}).get("estimated"),
            }
    return {"path": None, "status": "MISSING"}


def inspect_pdf(idea: Path) -> dict:
    pdf = idea / "paper" / "main.pdf"
    if not pdf.exists():
        return {"status": "MISSING", "path": "paper/main.pdf"}
    layout = inspect_pdf_layout(pdf)
    if layout["status"] != "READABLE":
        return {
            "status": "UNREADABLE" if layout["status"] == "UNREADABLE" else "TEXT_EXTRACTION_FAILED",
            "path": "paper/main.pdf",
            "detail": layout.get("error", "PDF could not be read"),
        }
    return {
        "status": "READABLE",
        "path": "paper/main.pdf",
        "sha256": sha256(pdf),
        "pages": layout["pages"],
        "body_pages_before_references": layout["body_pages"],
        "limitations_page": layout["limitations_page"],
        "references_page": layout["references_page"],
        "appendix_start_page": layout["appendix_start_page"],
        "appendix_pages": layout["appendix_pages"],
        "text_extractable": True,
    }



def inspect_idea(
    root: Path,
    idea: Path,
    strict: bool,
    min_appendix: int,
    expected_body_pages: int,
    require_derivation: bool = False,
) -> dict:
    pdf = inspect_pdf(idea)
    reviews = idea / "reviews"
    tables = idea / "tables" / "final"
    figures = idea / "figures" / "final"
    review_files = {
        "citation_audit": (reviews / "citation_audit.csv").exists(),
        "arr_compliance": (reviews / "arr_compliance.md").exists(),
        "responsible_nlp": (reviews / "responsible_nlp_checklist.md").exists(),
        "mock_reviews": len(list(reviews.glob("mock_review_round_*.md"))) if reviews.exists() else 0,
    }
    tables_count = len(list(tables.glob("*.tex"))) if tables.exists() else 0
    figures_count = len(list(figures.glob("*.pdf"))) if figures.exists() else 0
    gates = {
        "idea": load_json(idea / "logs/idea_lab/idea_gate.json"),
        "figures": load_json(idea / "logs/figure_gate.json"),
    }
    if min_appendix > 0 or (idea / "logs/appendix_map.json").exists():
        gates["appendix"] = load_json(idea / "logs/appendix_gate.json")
    has_derivation = (idea / "logs/derivation/derivation.yaml").exists()
    if require_derivation or has_derivation:
        gates["derivation"] = load_json(idea / "logs/derivation/derivation_gate.json")
        gates["math_report"] = load_json(idea / "logs/derivation/math_verification_gate.json")
    errors: list[str] = []
    warnings: list[str] = []
    if strict:
        if pdf.get("status") != "READABLE":
            errors.append("PDF is missing or unreadable")
        else:
            body = pdf.get("body_pages_before_references")
            if body != expected_body_pages:
                errors.append(
                    f"expected exactly {expected_body_pages} body pages before References, found {body}; "
                    "references and appendices are excluded"
                )
            if min_appendix > 0 and (pdf.get("appendix_pages") or 0) < min_appendix:
                errors.append(f"expected at least {min_appendix} appendix pages; found {pdf.get('appendix_pages')}")
            if not pdf.get("limitations_page") or not pdf.get("references_page") or pdf["limitations_page"] >= pdf["references_page"]:
                errors.append("Limitations must precede References")
        try:
            feedback = review_history(idea, idea / "paper/main.pdf")
            if feedback["round"] < 2 or feedback["verdict"] != "PASS":
                errors.append("final snapshot requires a passing re-review with all critical findings closed")
        except (ValueError, OSError) as exc:
            errors.append(f"mock review: {exc}")
        for name, present in review_files.items():
            if name != "mock_reviews" and not present:
                errors.append(f"missing {name}")
        for name, gate in gates.items():
            if gate is None or gate.get("verdict") != "PASS":
                errors.append(f"missing or failing {name} gate")
        sections = load_json(idea / "logs/section_word_counts.json")
        if sections is None or not isinstance(sections.get("sections"), dict):
            errors.append("section word counts are missing or invalid")
        else:
            for section, bounds in sections["sections"].items():
                if not isinstance(bounds, dict) or not {"min", "max", "actual"} <= set(bounds):
                    errors.append(f"invalid word-count record: {section}")
                elif not bounds["min"] <= bounds["actual"] <= bounds["max"]:
                    warnings.append(f"section {section} outside planning range")
            expected = {"Abstract", "Introduction", "Related Work", "Method", "Experiments", "Conclusion"}
            missing = expected - set(sections["sections"])
            if missing:
                errors.append(f"missing section word counts: {sorted(missing)}")
        required_relatives = [
            "data/dataset_card.md", "data/splits.json", "logs/pilot.log",
            "logs/section_authoring.jsonl", "logs/final_validation.md",
            "reviews/visual_audit.md",
        ]
        if "appendix" in gates:
            required_relatives.append("logs/appendix_map.json")
        for relative in required_relatives:
            if not (idea / relative).exists():
                errors.append(f"missing {relative}")
        stats = load_json(root / "_auto_research_stats" / f"{idea.name}_stats.json")
        if stats is None:
            errors.append("canonical stats missing or invalid")
        elif stats.get("tokens", {}).get("estimated") is not False:
            errors.append("token accounting cannot be estimated")
        for name, path in {
            "idea": "logs/idea_lab/idea-lab.json",
            "derivation": "logs/derivation/derivation.yaml",
            "math_report": "reviews/math_verification.md",
            "figures": "docs/figure/spec.yaml",
            "appendix": "logs/appendix_map.json",
        }.items():
            gate = gates.get(name)
            if gate and gate.get("source_sha256"):
                if not (idea / path).exists() or gate["source_sha256"] != sha256(idea / path):
                    errors.append(f"stale {name} gate receipt")
        tex_path = idea / "paper" / "main.tex"
        if tex_path.exists():
            try:
                tex = manuscript_text(tex_path)
            except (OSError, ValueError) as exc:
                errors.append(str(exc))
                tex = ""
            if not bibliography_files(tex_path, tex):
                errors.append("missing active bibliography declaration")
            if "appendix" in gates and "\\appendix" not in tex:
                errors.append("missing LaTeX appendix marker")
            if re.search(r"\b(?:TODO|PLACEHOLDER)\b", tex):
                errors.append("manuscript contains TODO/PLACEHOLDER")
    return {
        "idea_id": idea.name, "verdict": "BLOCKED" if errors else "PASS",
        "pdf": pdf,
        "tables_final": tables_count,
        "figures_final": figures_count,
        "reviews": review_files,
        "gates": {key: value.get("verdict") if value else "MISSING" for key, value in gates.items()},
        "stats": locate_stats(idea, idea.name),
        "warnings": warnings,
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="directory containing one folder per idea")
    parser.add_argument("--output", type=Path, help="optional JSON output path")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--body-pages", type=int, default=None)
    parser.add_argument("--min-appendix", type=int, default=0)
    parser.add_argument(
        "--require-derivation",
        action="store_true",
        help="require derivation and math-verification gates for every audited paper",
    )
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.exists():
        raise SystemExit(f"root does not exist: {root}")
    ideas = sorted(
        child for child in root.iterdir()
        if child.is_dir() and (child / "paper" / "main.pdf").exists()
    )
    expected_body_pages = args.body_pages or body_page_target("long")
    results = [
        inspect_idea(
            root,
            idea,
            args.strict,
            args.min_appendix,
            expected_body_pages,
            args.require_derivation,
        )
        for idea in ideas
    ]
    snapshot = {
        "root": str(root),
        "idea_count": len(ideas),
        "ideas": results,
        "verdict": "PASS" if results and all(item["verdict"] == "PASS" for item in results) else "BLOCKED",
        "state": "READ_ONLY_STRICT_AUDIT" if args.strict else "READ_ONLY_SNAPSHOT",
        "note": "An audit PASS is research-artifact readiness, not ACL acceptance or submission permission.",
    }
    encoded = json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return 0 if snapshot["verdict"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
