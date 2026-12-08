#!/usr/bin/env python3
"""Check citation-to-source coverage and manuscript/BibTeX consistency.

This validates an auditable record, not whether a source really supports a
claim. Human or independent full-text verification remains necessary.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from manuscript import bibliography_files, manuscript_text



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
    errors: list[str] = []
    audit_path = Path(args.audit)
    if not audit_path.exists():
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

    def read(name: str) -> str:
        path = Path(name)
        if not path.exists():
            errors.append(f"missing file: {name}")
            return ""
        return path.read_text(encoding="utf-8")

    try:
        tex = manuscript_text(Path(args.tex))
    except (OSError, ValueError) as exc:
        errors.append(str(exc))
        tex = ""
    bib_paths = args.bib or bibliography_files(Path(args.tex), tex)
    if not bib_paths:
        errors.append("No bibliography specified or declared in the manuscript")
    bib = "\n".join(read(path) for path in bib_paths)
    bib_keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bib))
    cited: set[str] = set()
    for group in re.findall(r"\\cite\w*\*?(?:\[[^\]]*\])*\{([^}]+)\}", tex):
        cited.update(key.strip() for key in group.split(",") if key.strip())
    for key in sorted(cited - bib_keys):
        errors.append(f"cited key missing from BibTeX: {key}")
    for key in sorted(bib_keys - cited):
        errors.append(f"uncited BibTeX entry: {key}")
    for key in sorted(cited - audited):
        errors.append(f"citation not audited: {key}")
    if len(bib_keys) < 20:
        errors.append(
            f"expected at least 20 verified references for an ACL paper, "
            f"found {len(bib_keys)}"
        )
    source = root / "logs" / "literature_evidence.jsonl"
    if not source.exists():
        errors.append("literature evidence is missing")
    elif not source.read_text(encoding="utf-8").strip():
        errors.append("literature evidence is empty")
    recent = 0
    for line in source.read_text(encoding="utf-8").splitlines() if source.exists() else []:
        if not line.strip():
            continue
        try:
            evidence = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"invalid literature evidence JSON: {exc}")
            continue
        for field in ("paper_id", "url", "venue", "year", "read_fulltext", "claim", "page_refs", "check_queries"):
            value = evidence.get(field)
            if value is None or value == "" or value == []:
                errors.append(f"literature evidence {evidence.get('paper_id', 'unknown')}: missing {field}")
        year = evidence.get("year")
        if isinstance(year, int) and year >= datetime.now(timezone.utc).year - 1:
            recent += 1
        if evidence.get("read_fulltext") is not True:
            errors.append(f"literature evidence {evidence.get('paper_id', 'unknown')}: not full text")
    if recent < 6:
        errors.append(f"expected at least six recent full-text literature records, found {recent}")
    payload = {
        "verdict": "PASS" if not errors else "BLOCKED",
        "cited_count": len(cited),
        "bib_count": len(bib_keys),
        "audited_count": len(audited),
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "errors": errors,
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
