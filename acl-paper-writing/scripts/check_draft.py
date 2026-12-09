#!/usr/bin/env python3
"""Mechanical checks for ACL abstract/introduction drafts."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from manuscript import manuscript_text
from style_metrics import metrics, strip_latex


DOCUMENT_CLASS_RE = re.compile(r"\\documentclass(?:\[[^\]]*\])?\{([^{}]+)\}")
ALLOWED_DOCUMENT_CLASSES = {"article", "acl"}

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
    try:
        text = manuscript_text(path)
    except (OSError, ValueError) as exc:
        return [("ERROR", f"Source inspection failed: {exc}")]
    clean = strip_latex(text)
    issues: list[tuple[str, str]] = []
    for match in DOCUMENT_CLASS_RE.finditer(text):
        document_class = match.group(1).strip().lower()
        if document_class not in ALLOWED_DOCUMENT_CLASSES:
            issues.append(("ERROR", f"non-ACL document class: {document_class}"))
            break
    for pattern, message in ERROR_PATTERNS:
        if re.search(pattern, clean, re.I):
            issues.append(("ERROR", message))
    for pattern, message in WARN_PATTERNS:
        if re.search(pattern, clean, re.I):
            issues.append(("WARN", message))
    m = metrics(text)
    name = path.name.lower()
    section = r"\\section\*?\s*(?:\[[^\]]*\]\s*)?\{"
    abstract = re.search(r"\\begin\s*\{abstract\}(.*?)\\end\s*\{abstract\}", text, re.S)
    intro = re.search(section + r"\s*Introduction\s*\}(.*?)(?=" + section +
                      r"|\\appendix\b|\\bibliography\b|\\end\{document\}|\Z)", text, re.S | re.I)
    for label, match, fallback in (("abstract", abstract, "abstract"), ("introduction", intro, "intro")):
        if match is None and fallback not in name:
            continue
        excerpt = match[1] if match is not None else text
        summary = metrics(excerpt)
        if re.search(DEFENSIVE_PATTERN, strip_latex(excerpt), re.I):
            issues.append(("WARN", f"Check whether the qualification in the {label} defines the result or repeats a caveat"))
        if label == "abstract":
            if not 120 <= summary["words"] <= 320:
                issues.append(("WARN", f"abstract has {summary['words']} words; aim for 150-250"))
            if summary["numbers"] > 6:
                issues.append(("WARN", f"abstract has {summary['numbers']} numbers; keep the decisive evidence"))
        elif not 600 <= summary["words"] <= 1400:
            issues.append(("WARN", f"introduction has {summary['words']} words; aim for 800-1,000"))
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
