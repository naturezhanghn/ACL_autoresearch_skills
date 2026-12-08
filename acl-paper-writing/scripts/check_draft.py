#!/usr/bin/env python3
"""Mechanical checks for ACL abstract/introduction drafts."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from style_metrics import metrics, strip_latex


TEMPLATE_PATTERNS = [
    (
        r"\\(?:input|include)\{[^}]*preamble(?:\.tex)?\}"
        r"|sec/0_abstract|sec/1_intro|\\strip\b"
        r"|\\documentclass(?:\[[^\]]*\])?\{cvpr\}",
        "non-ACL template structure",
    ),
    (r"\\usepackage(?:\[[^\]]*\])?\{neurips\}", "non-ACL template package"),
]

ERROR_PATTERNS = [
    (r"\bTODO\b|\bPLACEHOLDER\b|\[TODO:", "unresolved placeholder"),
    (r"→", "workflow arrow in prose"),
]

WARN_PATTERNS = [
    (
        r"\bnovel\b|\bstate[- ]of[- ]the[- ]art\b|\bSOTA\b",
        "novelty/SOTA wording needs a concrete comparison",
    ),
    (
        r"has attracted (increasing|growing|more and more|much) attention",
        "boilerplate opening",
    ),
    (
        r"plays an? (important|vital|key|crucial|significant) role",
        "bare importance claim",
    ),
    (
        r"extensive experiments (demonstrate|show|verify|validate) the (effectiveness|superiority)",
        "boilerplate claim",
    ),
    (
        r"\bmerely\b|\bsimple extension\b|\bunfortunately\b",
        "self-weakening wording",
    ),
    (r"it is worth noting that|it can be seen that", "filler"),
]

DEFENSIVE_PATTERN = (
    r"does not (establish|imply|guarantee|isolate|prove)"
    r"|do not (establish|imply|isolate)"
)


def check_file(path: Path) -> list[tuple[str, str]]:
    text = path.read_text(encoding="utf-8")
    clean = strip_latex(text)
    issues: list[tuple[str, str]] = []
    for pattern, message in TEMPLATE_PATTERNS:
        if re.search(pattern, text, re.I):
            issues.append(("ERROR", message))
    for pattern, message in ERROR_PATTERNS:
        if re.search(pattern, clean, re.I):
            issues.append(("ERROR", message))
    for pattern, message in WARN_PATTERNS:
        if re.search(pattern, clean, re.I):
            issues.append(("WARN", message))
    m = metrics(text)
    name = path.name.lower()
    if ("abstract" in name or "intro" in name) and re.search(
        DEFENSIVE_PATTERN, clean, re.I
    ):
        issues.append(("ERROR", "defensive disclaimer in abstract/introduction"))
    if "abstract" in name:
        if not 120 <= m["words"] <= 320:
            issues.append(("WARN", f"abstract has {m['words']} words; aim for 150-250"))
        if m["numbers"] > 6:
            issues.append(("WARN", f"abstract has {m['numbers']} numbers; keep the decisive evidence"))
    elif "intro" in name:
        if not 600 <= m["words"] <= 1400:
            issues.append(("WARN", f"introduction has {m['words']} words; aim for 800-1,000"))
    if m["em_dashes"] > 0:
        issues.append(("ERROR", "em dash in ACL prose; use a colon, comma, or short sentence"))
    if m["mean_sentence_words"] > 32:
        issues.append(("WARN", f"mean sentence length is {m['mean_sentence_words']} words; split long sentences"))
    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    errors = 0
    for name in args.files:
        path = Path(name)
        issues = check_file(path)
        print(f"{path}: {'PASS' if not issues else 'REVIEW'}")
        for level, message in issues:
            print(f"  {level}: {message}")
            errors += level == "ERROR"
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
