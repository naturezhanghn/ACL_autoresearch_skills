"""Read-only audit snapshot for an autoresearch workspace.

This script never edits the workspace. It assumes each idea folder has a
paper/main.pdf and optionally the standard tables/, figures/, reviews/ and logs/
layout. It is intentionally conservative: missing tools or unreadable PDFs are
reported as NOT_VERIFIED, not as pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def run(command: list[str]) -> tuple[int, str]:
    try:
        process = subprocess.run(command, text=True, capture_output=True)
        return process.returncode, process.stdout + process.stderr
    except FileNotFoundError:
        return 127, f"missing executable: {command[0]}"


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
    code, info = run(["pdfinfo", str(pdf)])
    if code != 0:
        return {"status": "UNREADABLE", "path": "paper/main.pdf", "detail": info[-500:]}
    pages_match = re.search(r"Pages:\s+(\d+)", info)
    pages = int(pages_match.group(1)) if pages_match else None
    code, text = run(["pdftotext", "-raw", str(pdf), "-"])
    if code != 0:
        return {"status": "TEXT_EXTRACTION_FAILED", "pages": pages, "path": "paper/main.pdf", "detail": text[-500:]}
    page_texts = text.split("\f")
    limitation_page = None
    reference_page = None
    for index, page in enumerate(page_texts, 1):
        if limitation_page is None and re.search(
            r"(?im)^\s*(?:\d+\s+)?limitations(?:\s+\d+)?\s*$", page
        ):
            limitation_page = index
        if reference_page is None and re.search(
            r"(?im)^\s*(?:\d+\s+)?references(?:\s+\d+)?\s*$", page
        ):
            reference_page = index
    body_pages = reference_page - 1 if reference_page else None
    return {
        "status": "READABLE",
        "path": "paper/main.pdf",
        "sha256": sha256(pdf),
        "pages": pages,
        "body_pages_before_references": body_pages,
        "limitations_page": limitation_page,
        "references_page": reference_page,
        "text_extractable": True,
    }


def inspect_idea(root: Path, idea: Path) -> dict:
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
    return {
        "idea_id": idea.name,
        "pdf": pdf,
        "tables_final": len(list(tables.glob("*.tex"))) if tables.exists() else 0,
        "figures_final": len(list(figures.glob("*.pdf"))) if figures.exists() else 0,
        "reviews": review_files,
        "stats": locate_stats(idea, idea.name),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True, help="directory containing one folder per idea")
    parser.add_argument("--output", type=Path, help="optional JSON output path")
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.exists():
        raise SystemExit(f"root does not exist: {root}")
    ideas = sorted(
        child for child in root.iterdir()
        if child.is_dir() and (child / "paper" / "main.pdf").exists()
    )
    snapshot = {
        "root": str(root),
        "idea_count": len(ideas),
        "ideas": [inspect_idea(root, idea) for idea in ideas],
        "state": "READ_ONLY_SNAPSHOT",
        "note": "READY_FOR_SUPERVISOR_AUDIT is not submission completion.",
    }
    encoded = json.dumps(snapshot, indent=2, sort_keys=True, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return 0


if __name__ == "__main__":
    sys.exit(main())
