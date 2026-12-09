#!/usr/bin/env python3
"""Report the canonical paper PDF, its pages/SHA, and duplicate paper PDFs."""

from __future__ import annotations

import argparse
from pathlib import Path


from pdf_layout import body_page_target, inspect_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--pdf", default=None)
    parser.add_argument("--paper-type", choices=("long", "short"), default="long")
    parser.add_argument(
        "--expected-body-pages",
        type=int,
        default=None,
        help="Explicit body-page target; defaults to long=8 or short=4",
    )
    args = parser.parse_args()
    expected_body_pages = body_page_target(args.paper_type, args.expected_body_pages)
    root = Path(args.root).resolve()
    paper_pdfs = sorted(
        {p.resolve() for p in root.glob("*.pdf")} | {p.resolve() for p in (root / "paper").glob("*.pdf") if p.is_file()}
    )
    if args.pdf:
        target = Path(args.pdf).resolve()
        paper_pdfs = sorted(set(paper_pdfs) | {target})
    elif paper_pdfs:
        target = paper_pdfs[0]
    else:
        raise SystemExit(f"no paper PDFs under {root}")
    if not target.is_file():
        raise SystemExit(f"missing {target}")
    layout = inspect_pdf(target, expected_body_pages)
    if layout["status"] != "READABLE":
        print(f"ERROR: {layout['error']}")
        return 1
    pages, sha = layout["pages"], layout["sha256"]
    references_page, body_pages = layout["references_page"], layout["body_pages"]
    print(f"pdf: {target}")
    print(f"pages: {pages}")
    print(f"sha256: {sha}")
    print(f"limitations page: {layout['limitations_page']}")
    print(f"references page: {references_page}")
    print(f"body pages before references: {body_pages}")
    print(f"appendix start page: {layout['appendix_start_page']}")
    print(f"paper type: {args.paper_type}")
    print(f"expected body pages: {expected_body_pages}")
    print("paper PDFs found:")
    for pdf in paper_pdfs:
        print(f"  {pdf}")
    if len(paper_pdfs) > 1:
        print("WARNING: more than one paper PDF; keep one deliverable and back up the rest.")
        return 1
    if body_pages != expected_body_pages:
        print(
            f"ERROR: body has {body_pages} pages before References; "
            f"expected exactly {expected_body_pages} for a {args.paper_type} paper."
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
