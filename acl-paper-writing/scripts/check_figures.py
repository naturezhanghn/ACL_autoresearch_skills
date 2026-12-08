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
    root = path.resolve().parent
    issues: list[tuple[str, str]] = []

    def expand(file, ancestors):
        if file in ancestors:
            raise ValueError(f"Circular input: {file}")
        text = re.sub(r"(?<!\\)%[^\n]*", "", file.read_text(encoding="utf-8"))
        def include(match):
            target = root / match[1].strip()
            if not target.is_file() and target.suffix != ".tex":
                target = Path(str(target) + ".tex")
            return expand(target.resolve(), ancestors | {file})
        return re.sub(r"\\(?:input|include)\s*\{([^{}]+)\}", include, text)

    try:
        text = expand(path.resolve(), set())
    except (OSError, ValueError) as exc:
        print(f"Source inspection failed: {exc}")
        return 1
    for pattern, message in [
        (
            r"\bcvpr\.sty\b"
            r"|\\documentclass(?:\[[^\]]*\])?\{cvpr\}",
            "non-ACL template leakage",
        ),
        (r"\\usepackage(?:\[[^\]]*\])?\{neurips\}", "non-ACL template package"),
    ]:
        if re.search(pattern, text, re.I):
            issues.append(("ERROR", message))
    linked = {
        label.strip()
        for group in re.findall(r"\\(?:ref|autoref|[cC]ref|[cC]pageref|pageref)\*?\s*\{([^}]+)\}", text)
        for label in group.split(",")
    }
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
                candidates = [target] if target.suffix else [
                    target.with_suffix(ext) for ext in (".pdf", ".png", ".jpg", ".jpeg", ".eps")
                ]
                if not any(candidate.is_file() for candidate in candidates):
                    issues.append(("ERROR", f"missing graphic: {graphic}"))
    for label, kind in labels.items():
        if label not in linked:
            issues.append(("WARN", f"{kind} label not referenced in body: {label}"))
    print(f"{path}: {'PASS' if not any(x[0] == 'ERROR' for x in issues) else 'FAIL'}")
    for level, message in issues:
        print(f"  {level}: {message}")
    return 1 if any(level == "ERROR" for level, _ in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
