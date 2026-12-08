#!/usr/bin/env python3
"""Smoke checks for an ACL cultural-QA manuscript directory.

This is a router, not a replacement for project-specific numerical, citation,
or artifact gates.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from pathlib import Path


OVERCLAIMS = (
    "causal role",
    "coverage explains",
    "proves cultural",
    "validated cultural correctness",
)


def run(command: list[str]) -> str:
    if not shutil.which(command[0]):
        return ""
    try:
        return subprocess.check_output(
            command,
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return ""


def find_heading_page(pages: list[str], heading: str) -> int | None:
    """Return a one-based PDF page number for a section heading."""
    pattern = re.compile(
        rf"(?im)^\s*(?:\d+\s+)?{re.escape(heading)}\b"
    )
    for index, page in enumerate(pages, start=1):
        if pattern.search(page):
            return index
    return None


def find_appendix_page(pages: list[str], after_page: int | None) -> int | None:
    """Find the first appendix page after the references section."""
    start = (after_page or 0)
    for index, page in enumerate(pages[start:], start=start + 1):
        first = next((line for line in page.splitlines() if line.strip()), "")
        if re.match(r"^\s*(?:\d+\s+)?(?:Appendix|[A-Z]\s{2,}[A-Z])", first):
            return index
    return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--paper-dir", type=Path, required=True)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    paper = args.paper_dir
    pdf = paper / "main.pdf"
    warnings = []
    facts = {}
    if pdf.exists():
        info = run(["pdfinfo", str(pdf)])
        pages = re.search(r"Pages:\s+(\d+)", info)
        facts["pages"] = int(pages.group(1)) if pages else None
        text = run(["pdftotext", "-layout", str(pdf), "-"])
        page_text = text.split("\f")
        references_page = find_heading_page(page_text, "References")
        appendix_page = find_heading_page(page_text, "Appendix")
        if appendix_page is None:
            appendix_page = find_appendix_page(page_text, references_page)
        facts["references_start_page"] = references_page
        facts["body_pages"] = references_page - 1 if references_page else None
        facts["appendix_start_page"] = appendix_page
        facts["appendix_pages"] = (
            facts["pages"] - appendix_page + 1
            if facts["pages"] and appendix_page
            else None
        )
        if references_page is None:
            warnings.append("References heading not found in PDF text")
        if appendix_page is None:
            warnings.append("Appendix heading not found in PDF text")
    else:
        warnings.append("main.pdf not found")
    tex = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted((paper / "sections").glob("*.tex"))
    ) if (paper / "sections").exists() else ""
    for phrase in OVERCLAIMS:
        if phrase.lower() in tex.lower():
            warnings.append(f"possibly overbroad phrase: {phrase}")
    for marker in ("TODO", "PLACEHOLDER", "qwen-flash", "qwen3-4b"):
        if marker.lower() in tex.lower():
            warnings.append(f"possible stale marker: {marker}")
    result_files = [
        paper.parent / "results" / "model_panel.json",
        paper.parent / "results" / "cross_family_gate.json",
        paper.parent / "results" / "gate_stability.json",
    ]
    facts["result_files_present"] = {
        path.name: path.exists() for path in result_files
    }
    if not all(facts["result_files_present"].values()):
        warnings.append("one or more headline result files are absent")
    print({"facts": facts, "warnings": warnings})
    if warnings or not facts.get("pages"):
        raise SystemExit(1 if args.strict else 0)


if __name__ == "__main__":
    main()
