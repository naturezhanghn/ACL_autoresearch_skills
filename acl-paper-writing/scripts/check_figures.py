#!/usr/bin/env python3
"""Check ACL LaTeX figures and tables for basic structural defects."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex")
    args = parser.parse_args()
    path = Path(args.tex)
    text = path.read_text(encoding="utf-8")
    root = path.parent
    issues: list[tuple[str, str]] = []
    for pattern, message in [
        (
            r"\bcvpr\.sty\b"
            r"|\\(?:input|include)\{[^}]*preamble(?:\.tex)?\}"
            r"|sec/0_abstract|sec/1_intro|\\strip\b",
            "non-ACL template leakage",
        ),
        (r"\\usepackage(?:\[[^\]]*\])?\{neurips\}", "non-ACL template package"),
    ]:
        if re.search(pattern, text, re.I):
            issues.append(("ERROR", message))
    labels: dict[str, str] = {}
    for kind in ("figure", "table"):
        for block in re.findall(rf"\\begin\{{{kind}\*?\}}(.+?)\\end\{{{kind}\*?\}}", text, re.S):
            if "\\caption" not in block:
                issues.append(("ERROR", f"{kind} without caption"))
            if "\\label" not in block:
                issues.append(("WARN", f"{kind} without label"))
            for label in re.findall(r"\\label\{([^}]+)\}", block):
                labels[label] = kind
            for graphic in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", block):
                target = Path(graphic)
                if not target.is_absolute():
                    target = root / target
                if not target.exists():
                    issues.append(("ERROR", f"missing graphic: {graphic}"))
    for label, kind in labels.items():
        if not re.search(rf"\\(?:ref|autoref|cref)\{{{re.escape(label)}\}}", text):
            issues.append(("WARN", f"{kind} label not referenced in body: {label}"))
    print(f"{path}: {'PASS' if not any(x[0] == 'ERROR' for x in issues) else 'FAIL'}")
    for level, message in issues:
        print(f"  {level}: {message}")
    return 1 if any(level == "ERROR" for level, _ in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
