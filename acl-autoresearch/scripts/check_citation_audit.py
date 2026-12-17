#!/usr/bin/env python3
"""Check citation-to-source coverage and manuscript/BibTeX consistency.

This validates an auditable record, not whether a source really supports a
claim. Human or independent full-text verification remains necessary.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from manuscript import bibliography_files, manuscript_text
from literature_records import limits, read_records
from research_design import meaningful


def literal_field(entry: str, name: str) -> str:
    """Read literal BibTeX fields, including title case braces. Leave string macros for review."""
    match = re.search(r"(?:^|,)\s*" + name + r"\s*=\s*", entry, re.I)
    if not match:
        return ""
    val = entry[match.end():]
    if val[:1] not in ('"', '{'):
        return val[:4] if name == "year" and re.match(r"\d{4}\b", val) else ""
    depth = 0
    for i in range(1, len(val)):
        if val[i - 1] == "\\":
            continue
        if depth == 0 and val[i] == ('"' if val[0] == '"' else '}'):
            return "" if val[i + 1:].lstrip().startswith("#") else val[1:i].strip()
        if val[i] in "{}":
            depth += 1 if val[i] == "{" else -1
    return ""


def title_key(text: str) -> str:
    text = re.sub(r"\\(?:textit|emph|textbf|textsc|textrm|mathrm|texttt|protect)\b", "", text)
    return "".join(c for c in unicodedata.normalize("NFKD", text).casefold() if c.isalnum())


def check_metadata(row, entry, errors):
    key = row["key"].strip()
    title, year, doi = (literal_field(entry, name) for name in ("title", "year", "doi"))
    if title and title_key(title) != title_key(row.get("title") or ""):
        errors.append(f"{key}: audit title differs from BibTeX")
    if re.fullmatch(r"\d{4}", year) and year != (row.get("year") or "").strip():
        errors.append(f"{key}: audit year differs from BibTeX")
    locator = row.get("doi/url") or row.get("DOI/URL") or row.get("url") or ""
    a, b = (re.search(r"10\.\d{4,9}/[^\s]+", x.strip().lower()) for x in (locator, doi))
    if a and b and a[0].rstrip("./") != b[0].rstrip("./"):
        errors.append(f"{key}: audit DOI differs from BibTeX")



def citation_coverage(audit_path: Path, tex: str, bib_paths: list[Path], *, require_trimmed_bib: bool = False):
    """Check the actual manuscript citations against bibliography entries and source-audit rows."""
    errors: list[str] = []
    if not audit_path.is_file():
        errors.append("citation audit is missing")
        rows: list[dict[str, str]] = []
    else:
        with audit_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    required = {"key", "title", "authors", "year", "venue", "claimed fact", "source passage or page", "support"}
    if rows:
        missing = required - set(rows[0])
        if missing:
            errors.append(f"audit columns missing: {sorted(missing)}")
    if not rows:
        errors.append("citation audit has no rows")
    audited: set[str] = set()
    for index, row in enumerate(rows, start=2):
        key = (row.get("key") or "").strip()
        if not key:
            errors.append(f"row {index}: missing key")
            continue
        if key in audited:
            errors.append(f"duplicate audit key: {key}")
        audited.add(key)
        for field in required - {"key"}:
            if not (row.get(field) or "").strip():
                errors.append(f"{key}: missing {field}")
        if (row.get("support") or "").strip().lower() != "yes":
            errors.append(f"{key}: support must be yes after full-text verification")
        if not (row.get("doi/url") or row.get("DOI/URL") or row.get("url") or "").strip():
            errors.append(f"{key}: missing DOI/URL")

    def read(path: Path) -> str:
        if not path.is_file():
            errors.append(f"missing file: {path}")
            return ""
        return path.read_text(encoding="utf-8")

    if not bib_paths:
        errors.append("No bibliography specified or declared in the manuscript")
    bib = "\n".join(read(path) for path in bib_paths)
    starts = list(re.finditer(r"(?im)^\s*@(?!string\b|comment\b|preamble\b)\w+\s*[{(]\s*([^,\s]+)\s*,", bib))
    entries = {}
    for i, match in enumerate(starts):
        key = match[1]
        if key in entries:
            errors.append(f"duplicate BibTeX key: {key}")
        end = starts[i + 1].start() if i + 1 < len(starts) else len(bib)
        entries[key] = bib[match.end():end]
    bib_keys = set(entries)
    cited: set[str] = set()
    for group in re.findall(r"\\(?:[Cc]ite\w*|nocite|parencite|textcite|autocite|footcite)\*?(?:\[[^\]]*\])*\s*\{([^}]+)\}", tex):
        cited.update(key.strip() for key in group.split(",") if key.strip())
    if "*" in cited:
        cited.discard("*")
        cited.update(bib_keys)
    if not cited:
        errors.append("no active citation keys found in the manuscript")
    for key in sorted(cited - bib_keys):
        errors.append(f"cited key missing from BibTeX: {key}")
    if require_trimmed_bib:
        for key in sorted(bib_keys - cited):
            errors.append(f"uncited BibTeX entry: {key}")
    for key in sorted(cited - audited):
        errors.append(f"citation not audited: {key}")
    for row in rows:
        key = (row.get("key") or "").strip()
        if key in cited and key in entries:
            check_metadata(row, entries[key], errors)
    return errors, cited, bib_keys, audited


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--audit", required=True)
    check.add_argument("--bib", action="append", help="bibliography path; repeat for multiple files, or infer from the working TeX")
    check.add_argument("--tex", required=True)
    check.add_argument("--root", required=True)
    check.add_argument("--output", default="")
    args = parser.parse_args()
    if args.command != "check":
        return 2
    root = Path(args.root).resolve()
    try:
        tex = manuscript_text(Path(args.tex))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 3
    bib_paths = list(map(Path, args.bib)) if args.bib else bibliography_files(Path(args.tex), tex)
    errors, cited, bib_keys, audited = citation_coverage(Path(args.audit), tex, bib_paths, require_trimmed_bib=True)
    warnings = []
    if len(bib_keys) < 20:
        warnings.append("Check coverage of the closest and foundational work. Do not add unrelated citations to meet a count.")
    source = root / "logs" / "literature_evidence.jsonl"
    if not source.exists():
        errors.append("literature evidence is missing")
    elif not source.read_text(encoding="utf-8").strip():
        errors.append("literature evidence is empty")
    records = []
    for line in source.read_text(encoding="utf-8").splitlines() if source.exists() else []:
        if not line.strip():
            continue
        try:
            evidence = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"invalid literature evidence JSON: {exc}")
            continue
        records.append(evidence)
        if not isinstance(evidence, dict):
            continue
        for field in ("paper_id", "url", "venue", "claim", "page_refs", "check_queries"):
            value = evidence.get(field)
            if field in ("page_refs", "check_queries"):
                valid = isinstance(value, list) and value and all(meaningful(item) for item in value)
            else:
                valid = meaningful(value)
            if not valid:
                errors.append(f"literature evidence {evidence.get('paper_id', 'unknown')}: missing {field}")
        if evidence.get("read_fulltext") is not True:
            errors.append(f"literature evidence {evidence.get('paper_id', 'unknown')}: not full text")
    fulltexts, recent, issues = read_records(records)
    errors.extend(issues)
    from verify_sources import verify_file
    locations = None
    if not errors:
        try:
            locations = verify_file(root, source)
        except (OSError, ValueError) as exc:
            errors.append(f"source pages: {exc}")
    minimum, min_recent = limits()
    if fulltexts < minimum:
        errors.append(f"insufficient distinct full-text sources: {fulltexts}")
    if recent < min_recent:
        errors.append(f"insufficient distinct recent full-text sources: {recent}")
    if source.is_file():
        evidence_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    else:
        evidence_digest = None
    payload = {
        "verdict": "PASS" if not errors else "BLOCKED",
        "active_tex_sha256": hashlib.sha256(tex.encode()).hexdigest(),
        "literature_sha256": evidence_digest,
        "source_pages": locations,
        "fulltext_count": fulltexts,
        "recent_fulltext_count": recent,
        "cited_count": len(cited),
        "bib_count": len(bib_keys),
        "audited_count": len(audited),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "errors": errors,
        "warnings": warnings,
        "note": "PASS checks coverage and consistency; claim support still requires source inspection.",
    }
    encoded = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        output = Path(args.output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return 0 if not errors else 3


if __name__ == "__main__":
    sys.exit(main())
