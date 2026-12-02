#!/usr/bin/env python3
"""Report AI-like and defensive prose patterns in Markdown or LaTeX drafts."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
PATTERNS = {
    "not_x_but_y": re.compile(r"\bnot\s+(?:only\s+|just\s+|merely\s+)?[^.!?\n]{1,100}\bbut\b", re.I),
    "key_insight_formula": re.compile(r"\b(?:our\s+)?key\s+insight\s+is\b", re.I),
    "boilerplate_attention": re.compile(r"\b(?:has attracted increasing attention|in recent years)\b", re.I),
    "boilerplate_experiments": re.compile(r"\bextensive experiments demonstrate\b", re.I),
    "empty_role": re.compile(r"\bplays? an important role\b", re.I),
    "defensive_disclaimer": re.compile(
        r"\b(?:unfortunately|we do not claim|does not establish|remains? to be (?:evaluated|tested))\b", re.I
    ),
}
PARTICIPIAL_TAIL = re.compile(
    r",\s*(?:making|enabling|allowing|extending|bringing|highlighting|underscoring|thereby)\b[^.!?\n]*[.!?]",
    re.I,
)
DASH_RE = re.compile(r"(\u2014|\u2013|---|(?<=\s)--(?=\s))")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def text_from_file(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".tex":
        text = re.sub(r"(?<!\\)%.*", "", text)
        text = re.sub(r"\\(?:cite|ref|label|includegraphics|todo)\{[^}]*\}", " ", text)
        text = re.sub(r"\\[A-Za-z]+\*?(?:\[[^\]]*\])?", " ", text)
        text = text.replace("{", " ").replace("}", " ")
    return re.sub(r"\s+", " ", text).strip()


def analyze(text: str) -> dict[str, Any]:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text)
    sentence_lengths = [len(re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", s)) for s in sentences]
    matches = {name: len(pattern.findall(text)) for name, pattern in PATTERNS.items()}
    participial = len(PARTICIPIAL_TAIL.findall(text))
    dashes = len(DASH_RE.findall(text))
    warnings = []
    for name, count in matches.items():
        if count:
            warnings.append(f"{name}: {count}")
    if participial:
        warnings.append(f"participial_tail: {participial}")
    if dashes:
        warnings.append(f"dashes: {dashes}")
    mean = sum(sentence_lengths) / len(sentence_lengths) if sentence_lengths else 0.0
    if sentence_lengths and (mean < 14 or mean > 30):
        warnings.append(f"sentence_length_mean_outside_14_30: {mean:.1f}")
    return {
        "words": len(words),
        "sentences": len(sentences),
        "mean_sentence_length": round(mean, 2),
        "short_sentence_ratio": round(
            sum(1 for value in sentence_lengths if value <= 12) / len(sentence_lengths), 4
        ) if sentence_lengths else 0.0,
        "patterns": matches,
        "participial_tail": participial,
        "dashes": dashes,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check Markdown/LaTeX draft files")
    p_check.add_argument("files", nargs="+")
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
    rows = []
    for value in args.files:
        path = Path(value).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)
        rows.append({"file": str(path), **analyze(text_from_file(path))})
    warnings = [f"{row['file']}: {w}" for row in rows for w in row["warnings"]]
    verdict = "WARN" if warnings else "PASS"
    payload = {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "verdict": verdict,
        "files": rows,
        "warnings": warnings,
        "note": "Warnings are editorial candidates; inspect them in context, not as a publication score.",
    }
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 1 if args.strict and warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
