#!/usr/bin/env python3
"""Lightweight ACL paper smoke check.

Reports page boundaries, duplicate PDFs, unresolved placeholders, and a small
set of overclaim cues. It is a router, not a replacement for the citation,
claim, figure, or ARR readiness gates.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from pathlib import Path


PLACEHOLDER_MARKERS = ("TODO", "PLACEHOLDER", "LOREM IPSUM")
OVERCLAIM_CUES = (
    "state of the art",
    "state-of-the-art",
    "first ever",
    "proves that",
    "guarantees that",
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
    pattern = re.compile(rf"(?im)^\s*(?:\d+\s+)?{re.escape(heading)}\b")
    for index, page in enumerate(pages, start=1):
        if pattern.search(page):
            return index
    return None


def find_appendix_page(pages: list[str], after_page: int | None) -> int | None:
    start = after_page or 0
    for index in range(start + 1, len(pages) + 1):
        first = next((line for line in pages[index - 1].splitlines() if line.strip()), "")
        if re.match(r"^\s*(?:\d+\s+)?(?:Appendix|[A-Z]\s{2,}[A-Z])", first):
            return index
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-dir", type=Path, default=Path("paper"))
    parser.add_argument("--expected-body-pages", type=int, default=8)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    paper = args.paper_dir
    warnings: list[str] = []
    facts: dict[str, object] = {}

    pdfs = sorted(
        {p.resolve() for p in paper.glob("*.pdf")} |
        {p.resolve() for p in paper.parent.glob("*.pdf")}
    )
    facts["paper_pdfs"] = [str(path) for path in pdfs]
    if len(pdfs) > 1:
        warnings.append("more than one paper PDF is present; keep one canonical PDF")

    pdf = paper / "main.pdf"
    if not pdf.exists() and pdfs:
        pdf = pdfs[0]
    if pdf.exists():
        info = run(["pdfinfo", str(pdf)])
        pages_match = re.search(r"Pages:\s+(\d+)", info)
        facts["pages"] = int(pages_match.group(1)) if pages_match else None
        text = run(["pdftotext", "-layout", str(pdf), "-"])
        page_text = text.split("\f") if text else []
        references_page = find_heading_page(page_text, "References")
        limitations_page = find_heading_page(page_text, "Limitations")
        appendix_page = find_heading_page(page_text, "Appendix")
        if appendix_page is None:
            appendix_page = find_appendix_page(page_text, references_page)
        facts.update(
            {
                "references_start_page": references_page,
                "limitations_page": limitations_page,
                "body_pages": references_page - 1 if references_page else None,
                "appendix_start_page": appendix_page,
            }
        )
        if references_page is None:
            warnings.append("References heading not found in PDF text")
        elif facts["body_pages"] != args.expected_body_pages:
            warnings.append(
                f"body has {facts['body_pages']} pages before References; "
                f"expected exactly {args.expected_body_pages}"
            )
        if limitations_page is None:
            warnings.append("Limitations heading not found in PDF text")
        elif references_page and limitations_page > references_page:
            warnings.append("Limitations appears after References")
    else:
        warnings.append("main.pdf not found")

    tex_files = sorted(paper.rglob("*.tex")) if paper.exists() else []
    tex = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in tex_files)
    for marker in PLACEHOLDER_MARKERS:
        if marker.lower() in tex.lower():
            warnings.append(f"possible unresolved marker: {marker}")
    for cue in OVERCLAIM_CUES:
        if cue in tex.lower():
            warnings.append(f"possible overclaim cue: {cue}")

    print({"facts": facts, "warnings": warnings})
    if args.strict and warnings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
