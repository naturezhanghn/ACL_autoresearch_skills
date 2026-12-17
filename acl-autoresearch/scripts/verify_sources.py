#!/usr/bin/env python3
"""Locate declared evidence strings on the specified physical PDF pages, offline.

A match establishes presence. It cannot establish interpretation, novelty or support.
Supply only local PDFs acquired from trusted primary sources, with a file digest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from check_scientific_scale import digest, evidence_file
from literature_records import identifiers, read_records
from research_design import meaningful


def require(value, reason):
    if not value:
        raise ValueError(reason)


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = text.replace("\u00ad", "").replace("\u200b", "").replace("−", "-")
    return " ".join(text.split())


def variants(text):
    # Wrapped English words may have either an inserted or a lexical hyphen.
    wrap = r"(?<=[a-zA-Z])-\s*\n\s*(?=[a-zA-Z])"
    return {normalize(re.sub(wrap, token, text)) for token in ("", "-", "- ")}


def title_key(value):
    return "".join(c for c in normalize(value) if c.isalnum())


def locate_title(item, first_page):
    """Retain the catalog title for citation. A documented a/an typo may be checked separately."""
    title = item["title"]
    alternative = item.get("pdf_title")
    key = item["paper_id"]
    if "pdf_title" in item or "title_difference" in item:
        require(meaningful(alternative) and meaningful(item.get("title_difference")),
                f"{key}: record the printed title and the verified title discrepancy together")
        pairs = [re.findall(r"\w+", normalize(t)) for t in (title, alternative)]
        require(len(pairs[0]) == len(pairs[1]), f"{key}: material title change requires manual review")
        changes = [(a, b) for a, b in zip(*pairs) if a != b]
        require(len(changes) == 1 and set(changes[0]) == {"a", "an"},
                f"{key}: only one documented a/an discrepancy is supported")
        title = alternative
    # A cited paper can be named in a first-page abstract or paragraph.
    # Anchor the entire heading, not an arbitrary substring of that page.
    lines = [line.strip() for line in first_page.splitlines() if line.strip()]
    boundary = re.compile(
        r"^(?:(?:1|i)[.\s]+)?(?:abstract|introduction|keywords|references|摘要|引言)"
        r"(?:$|\s*[:.。—–-]\s*)", re.IGNORECASE)
    stop = next((j for j, line in enumerate(lines) if boundary.match(line)), len(lines))
    keys = [title_key(line) for line in lines[:stop]]
    query = title_key(title)
    ends = []
    for start in range(min(len(keys), 20)):
        candidate = ""
        for end in range(start, len(keys)):
            candidate += keys[end]
            if candidate == query:
                ends.append(end + 1)
                break
            if not query.startswith(candidate):
                break
    require(query and ends,
            f"{key}: no complete heading in the first-page title block; inspect the source manually")
    if "author_anchors" in item:
        anchors = item["author_anchors"]
        require(isinstance(anchors, list) and anchors and
                all(isinstance(v, str) and title_key(v) for v in anchors),
                f"{key}: provide author_anchors as a nonempty list of printed author names")
        require(len(set(map(title_key, anchors))) == len(anchors),
                f"{key}: duplicate author anchor")
        # Bound the byline before the body. Match entire names or surnames,
        # allowing superscript affiliation digits but not substrings of names.
        left = min(ends)
        byline = normalize(" ".join(lines[left:min(stop, left + 16)]))
        for name in anchors:
            needle = re.escape(normalize(name))
            require(re.search(r"(?<![^\W\d_])" + needle + r"(?![^\W\d_])", byline),
                    f"{key}: author anchor missing from byline; inspect the source manually")
    return (dict(pdf_title=title, note=item["title_difference"]) if alternative else None)


def present(needle, pages):
    target = normalize(needle)
    if not target:
        return False
    # Avoid matching e.g. a positive 2.5 inside -2.5 or 12.51.
    before = r"(?<![\d.+-])" if target[0].isdigit() or target[0] == "." else ""
    after = r"(?!\d|\.\d)" if target[-1].isdigit() else ""
    pattern = re.compile(before + re.escape(target) + after)
    return any(pattern.search(t) for t in pages)


def inspect_pdf(root, item):
    key = item.get("paper_id")
    require(all(meaningful(item.get(k)) for k in ("paper_id", "title", "claim", "pdf_path", "source_sha256")),
            f"{key}: give the ID, title, claim, pdf_path and source_sha256")
    acl = {k for k in identifiers(item) if k.startswith("acl:")}
    require(len(acl) <= 1, f"{key}: inconsistent Anthology identifiers")
    if acl:
        year = next(iter(acl))[4:8]
        require(not year.isdigit() or year == str(item.get("year")), f"{key}: year disagrees with Anthology ID")
    path = evidence_file(root, item["pdf_path"])
    sha = digest(path)
    require(path.suffix.lower() == ".pdf" and sha == item["source_sha256"], f"{key}: missing or changed source PDF")
    refs = item.get("page_anchors")
    require(isinstance(refs, list) and refs, f"{key}: supply page_anchors as lists of [physical_page, term, ...]")
    try:
        import pymupdf
    except ImportError as exc:
        raise ValueError("local PDF evidence needs PyMuPDF in the selected checking environment") from exc
    matched, tables = {}, []
    try:
        with pymupdf.open(path) as pdf:
            require(pdf.is_pdf and not pdf.needs_pass and len(pdf), f"{key}: inaccessible PDF")
            discrepancy = locate_title(item, pdf[0].get_text())
            for row in refs:
                require(isinstance(row, list) and len(row) > 1 and type(row[0]) is int and 0 < row[0] <= len(pdf)
                        and all(meaningful(t) for t in row[1:]), f"{key}: invalid page or anchor")
                number = row[0]
                require(str(number) not in matched, f"{key}: combine anchors for page {number}")
                page_text = variants(pdf[number - 1].get_text())
                for index, token in enumerate(row[1:], 1):
                    require(present(token, page_text), f"{key}: anchor {index} missing on PDF page {number}")
                matched[str(number)] = len(row) - 1
            if "table_checks" in item:
                from source_tables import audit_tables
                tables = audit_tables(pdf, item["table_checks"], matched)
    except (RuntimeError, IndexError, pymupdf.FileDataError) as exc:
        raise ValueError(f"{key}: cannot read publication text") from exc
    require(sha == digest(path), f"{key}: source changed during verification")
    result = dict(source_sha256=sha, located_by_page=matched,
                  record_sha256=hashlib.sha256(json.dumps(item, sort_keys=True, allow_nan=False).encode()).hexdigest())
    result["author_anchors_checked"] = len(item.get("author_anchors", []))
    if discrepancy:
        result["title_discrepancy"] = discrepancy
    if tables:
        result["verified_tables"] = tables
    return result


def verify_papers(root, records, *, require_all=False):
    require(isinstance(records, list), "expected a list of publications")
    registered = [r for r in records if isinstance(r, dict)
                  and any(k in r for k in ("pdf_path", "page_anchors", "table_checks", "pdf_title", "title_difference", "author_anchors"))]
    if not require_all and not registered:
        return None
    require(registered and (not require_all or len(records) == len(registered)),
            "supply a PDF and page anchors for every requested source")
    _, _, errors = read_records(registered)
    require(not errors, " | ".join(errors))
    result = {}
    seen = set()
    for item in registered:
        entry = inspect_pdf(root, item)
        require(entry["source_sha256"] not in seen, "same PDF used for multiple publications")
        seen.add(entry["source_sha256"])
        result[item["paper_id"]] = entry
    pages = [n for row in result.values() for n in row["located_by_page"].values()]
    return dict(records=len(records), located=len(result), pages=len(pages), anchors=sum(pages), papers=result,
                note="Location check only. Read the table, population, direction and limitations before citing.")


def verify_file(root, path, *, require_all=False):
    from replay_results import records
    try:
        return verify_papers(root, list(records(path)), require_all=require_all)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"invalid literature record: {exc}") from exc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--records", default="logs/literature_evidence.jsonl", help="project-relative JSONL")
    p.add_argument("--require-all", action="store_true")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        root = args.root.resolve(strict=True)
        report = verify_file(root, evidence_file(root, args.records), require_all=args.require_all)
        require(report, "no PDF page checks registered")
        if args.output:
            with args.output.open("x", encoding="utf-8") as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
                f.write("\n")
        print(json.dumps({k: v for k, v in report.items() if k != "papers"}))
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
