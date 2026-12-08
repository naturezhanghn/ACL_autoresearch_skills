#!/usr/bin/env python3
"""Report the canonical paper PDF, its pages/SHA, and duplicate paper PDFs."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
from pathlib import Path


def pdf_pages(pdf: Path) -> tuple[int, list[str]]:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True)
    pages = 0
    for line in info.stdout.splitlines():
        if line.startswith("Pages:"):
            pages = int(line.split(":", 1)[1].strip())
    text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    return pages, text.split("\f")


def first_page(pages: list[str], needle: str) -> int | None:
    for index, page in enumerate(pages, 1):
        if any(line.strip() == needle for line in page.splitlines()):
            return index
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--pdf", default=None)
    parser.add_argument("--expected-body-pages", type=int, default=8)
    args = parser.parse_args()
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
    pages, texts = pdf_pages(target)
    sha = hashlib.sha256(target.read_bytes()).hexdigest()
    references_page = first_page(texts, "References")
    body_pages = references_page - 1 if references_page else None
    print(f"pdf: {target}")
    print(f"pages: {pages}")
    print(f"sha256: {sha}")
    print(f"limitations page: {first_page(texts, 'Limitations')}")
    print(f"references page: {references_page}")
    print(f"body pages before references: {body_pages}")
    print(f"expected body pages: {args.expected_body_pages}")
    print("paper PDFs found:")
    for pdf in paper_pdfs:
        print(f"  {pdf}")
    if len(paper_pdfs) > 1:
        print("WARNING: more than one paper PDF; keep one deliverable and back up the rest.")
        return 1
    if body_pages != args.expected_body_pages:
        print(
            f"ERROR: body has {body_pages} pages before References; "
            f"expected exactly {args.expected_body_pages}."
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
