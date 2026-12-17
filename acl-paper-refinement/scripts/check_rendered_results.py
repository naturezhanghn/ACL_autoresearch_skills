#!/usr/bin/env python3
"""Check linked empirical results in a compiled PDF independently of submission readiness."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from pdf_layout import inspect_pdf


def audit(root, filename, draft=False):
    core = Path(__file__).resolve().parents[2] / "acl-autoresearch/scripts"
    if not (core / "scientific_handoff.py").is_file():
        raise ValueError("install acl-autoresearch beside acl-paper-refinement")
    sys.path.insert(0, str(core))
    try:
        return _audit(root, filename, draft)
    finally:
        sys.path.pop(0)


def _audit(root, filename, draft):
    from check_scientific_scale import evidence_file
    from scientific_handoff import current_study, delivery_numbers

    target = evidence_file(root, filename)
    before = hashlib.sha256(target.read_bytes()).hexdigest()
    details = inspect_pdf(target, include_pages=True)
    if details["status"] != "READABLE":
        raise ValueError("cannot extract a complete text layer from this PDF")
    end = details["body_pages"]
    if end is None and not draft:
        raise ValueError("no standalone References heading. For an excerpt use --draft")
    count = details["pages"] if end is None else end
    if count < 1:
        raise ValueError("no body before References")
    study = current_study(root)
    checked = delivery_numbers(root, study, details["page_texts"][:count])
    if not checked or not checked["matched_body_pages"]:
        raise ValueError("no linked empirical result spans found in the body")
    if details["sha256"] != before or before != hashlib.sha256(target.read_bytes()).hexdigest():
        raise ValueError("PDF changed during review")
    return dict(status=checked["status"], pdf_sha256=before, matrix_sha256=study["matrix_sha256"],
                claim_map_sha256=checked["claim_map_sha256"], page_count=count,
                page_scope="excerpt" if end is None else "before_references",
                claim_pages=checked["matched_body_pages"], values=len(checked["checked_numbers"]),
                verified_result_sentences=checked["verified_result_sentences"],
                manual_semantic_review=checked["manual_semantic_review"],
                note="Check each claim in context, including omissions, interpretation, and the strength of the evidence.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--pdf", default="paper/main.pdf", help="project-relative PDF path")
    parser.add_argument("--draft", action="store_true", help="allow an excerpt without References")
    args = parser.parse_args()
    try:
        result = audit(args.root.resolve(strict=True), args.pdf, args.draft)
    except (ImportError, ValueError, OSError, TypeError, KeyError, RuntimeError, ArithmeticError) as exc:
        print(json.dumps(dict(status="BLOCKED", error=str(exc)), ensure_ascii=False))
        return 3
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
