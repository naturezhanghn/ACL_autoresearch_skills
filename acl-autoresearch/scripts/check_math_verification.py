#!/usr/bin/env python3
"""Check the human-readable mathematical verification report."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
REQUIRED_HEADINGS = {
    "symbols": "symbols",
    "assumptions": "assumptions",
    "formula-code": "formula code mapping",
    "symbolic": "symbolic or numeric checks",
    "boundary": "boundary or degenerate cases",
    "complexity": "complexity",
    "cross-section": "cross-section consistency",
    "claim map": "claim map",
    "experiment": "experiment-level verification",
    "residual risks": "residual risks",
}
PLACEHOLDER_RE = re.compile(r"\b(?:TODO|PLACEHOLDER)\b|待补充|待验证", re.I)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def check_report(path: Path, strict: bool) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    headings = [
        re.sub(r"^#+\s*", "", line).strip().lower()
        for line in text.splitlines()
        if re.match(r"^#{1,6}\s+", line)
    ]
    combined = "\n".join(headings)
    missing = [label for token, label in REQUIRED_HEADINGS.items() if token not in combined]
    placeholders = PLACEHOLDER_RE.findall(text)
    errors = []
    warnings = []
    if missing:
        errors.append(f"missing sections: {missing}")
    if placeholders:
        message = f"placeholders remain: {len(placeholders)}"
        if strict:
            errors.append(message)
        else:
            warnings.append(message)
    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "report": str(path),
        "verdict": verdict,
        "headings": headings,
        "missing": missing,
        "errors": errors,
        "warnings": warnings,
        "note": "This checks report completeness, not mathematical correctness.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a mathematical verification report")
    p_check.add_argument("--report", required=True)
    p_check.add_argument("--strict", action="store_true")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    payload = check_report(Path(args.report).expanduser().resolve(), args.strict)
    payload["source_sha256"] = hashlib.sha256(Path(args.report).expanduser().resolve().read_bytes()).hexdigest()
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
