#!/usr/bin/env python3
"""Describe basic style metrics for ACL abstract/introduction drafts."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


HEDGES = {"may", "might", "could", "possibly", "perhaps", "arguably", "suggest"}
BOOSTERS = {"clearly", "obviously", "significantly", "substantially", "dramatically", "novel", "first"}


def strip_latex(text: str) -> str:
    text = re.sub(r"(?m)^\s*%.*$", "", text)
    text = re.sub(r"\\(?:cite[pt]?|ref|label|input|includegraphics)(?:\[[^\]]*\])?\{[^}]*\}", " ", text)
    text = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", text)
    text = text.replace("{", " ").replace("}", " ")
    text = re.sub(r"\$[^$]*\$", " MATH ", text)
    return re.sub(r"\s+", " ", text).strip()


def sentences(text: str) -> list[str]:
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]


def metrics(text: str) -> dict:
    clean = strip_latex(text)
    sents = sentences(clean)
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9'_-]*", clean)
    numbers = re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?%?", clean)
    return {
        "words": len(words),
        "sentences": len(sents),
        "mean_sentence_words": round(len(words) / max(len(sents), 1), 1),
        "numbers": len(numbers),
        "hedges": sum(w.lower() in HEDGES for w in words),
        "boosters": sum(w.lower() in BOOSTERS for w in words),
        "em_dashes": clean.count("—") + clean.count("---"),
        "semicolons": clean.count(";"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    payload = {name: metrics(Path(name).read_text(encoding="utf-8")) for name in args.files}
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        for name, values in payload.items():
            print(name)
            for key, value in values.items():
                print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
