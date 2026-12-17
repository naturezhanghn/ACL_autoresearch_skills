#!/usr/bin/env python3
"""Lightweight ACL paper smoke check.

Reports page boundaries, duplicate PDFs, unresolved placeholders, and a small
set of overclaim cues. It is a router, not a replacement for the citation,
claim, figure, or ARR readiness gates.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


from pdf_layout import body_page_target, inspect_pdf


UNFINISHED = re.compile(r"\b(?:TODO|FIXME|TBD|PLACEHOLDER)\b|"
                        r"(?i:\[\s*(?:todo|fixme|tbd|placeholder)\b|<\s*placeholder\s*>|lorem ipsum)")
OVERCLAIM_CUES = (
    "state of the art",
    "state-of-the-art",
    "first ever",
    "proves that",
    "guarantees that",
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-dir", type=Path, default=Path("paper"))
    parser.add_argument("--paper-type", choices=("long", "short"), default="long")
    parser.add_argument(
        "--expected-body-pages",
        type=int,
        default=None,
        help="Explicit body-page target; defaults to long=8 or short=4",
    )
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    expected_body_pages = body_page_target(args.paper_type, args.expected_body_pages)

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
    text = ""
    if pdf.exists():
        layout = inspect_pdf(pdf, expected_body_pages, include_pages=True)
        if layout["status"] != "READABLE":
            warnings.append(f"PDF unreadable: {layout['error']}")
        references_page, limitations_page = layout.get("references_page"), layout.get("limitations_page")
        text = "\n".join(layout.get("page_texts", []))
        facts.update(pages=layout.get("pages"), references_start_page=references_page,
                     limitations_page=limitations_page, body_pages=layout.get("body_pages"),
                     appendix_start_page=layout.get("appendix_start_page"))
        if references_page is None:
            warnings.append("References heading not found in PDF text")
        elif facts["body_pages"] != expected_body_pages:
            warnings.append(
                f"body has {facts['body_pages']} pages before References; "
                f"expected exactly {expected_body_pages} for a {args.paper_type} paper"
            )
        if limitations_page is None:
            warnings.append("Limitations heading not found in PDF text")
        elif references_page and layout.get("limitations_before_references") is not True:
            warnings.append("Could not verify that Limitations appears before References")
    else:
        warnings.append("main.pdf not found")

    if not text.strip():
        warnings.append("No rendered text available for the wording check")
    tex = text
    for marker in sorted(set(UNFINISHED.findall(tex))):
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
