#!/usr/bin/env python3
"""Check ACL LaTeX figures and tables for basic structural defects."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from manuscript import manuscript_text

DOCUMENT_CLASS_RE = re.compile(r"\\documentclass(?:\[[^\]]*\])?\{([^{}]+)\}")
ALLOWED_DOCUMENT_CLASSES = {"article", "acl"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex")
    args = parser.parse_args()
    path = Path(args.tex)
    root = path.resolve().parent
    issues: list[tuple[str, str]] = []

    try:
        text = manuscript_text(path)
    except (OSError, ValueError) as exc:
        print(f"Source inspection failed: {exc}")
        return 1
    for match in DOCUMENT_CLASS_RE.finditer(text):
        document_class = match.group(1).strip().lower()
        if document_class not in ALLOWED_DOCUMENT_CLASSES:
            issues.append(("ERROR", f"non-ACL document class: {document_class}"))
            break
    linked = {
        label.strip()
        for group in re.findall(r"\\(?:ref|autoref|[cC]ref|[cC]pageref|pageref)\*?\s*\{([^}]+)\}", text)
        for label in group.split(",")
    }
    graphic_dirs = [root]
    for group in re.findall(r"\\graphicspath\s*\{\s*((?:\{[^{}]+\}\s*)+)\}", text):
        graphic_dirs.extend(root / name for name in re.findall(r"\{([^{}]+)\}", group))
    # Inline graphics and those inside a macro invocation also need an on-disk asset.
    for graphic in re.findall(r"\\includegraphics\*?\s*(?:\[[^\]]*\]\s*)?\{([^{}]+)\}", text):
        if "#" in graphic or "\\" in graphic:
            issues.append(("WARN", f"dynamic graphic path requires inspection: {graphic}"))
            continue
        matched = None
        for directory in graphic_dirs:
            target = directory / graphic.strip()
            for suffix in ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps"):
                candidate = Path(str(target) + suffix)
                if candidate.is_file():
                    matched = candidate
                    break
            if matched:
                break
        if matched is None:
            issues.append(("ERROR", f"missing graphic: {graphic}"))
        elif matched.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            issues.append(("WARN", f"raster graphic ({matched.name}); inspect the final print resolution"))
    labels: dict[str, str] = {}
    for kind in ("figure", "table"):
        for block in re.findall(rf"\\begin\{{{kind}\*?\}}(.+?)\\end\{{{kind}\*?\}}", text, re.S):
            if "\\caption" not in block:
                issues.append(("ERROR", f"{kind} without caption"))
            if "\\label" not in block:
                issues.append(("WARN", f"{kind} without label"))
            for label in re.findall(r"\\label\{([^}]+)\}", block):
                labels[label] = kind
    for label, kind in labels.items():
        if label not in linked:
            issues.append(("WARN", f"{kind} label not referenced in body: {label}"))
    print(f"{path}: {'PASS' if not any(x[0] == 'ERROR' for x in issues) else 'FAIL'}")
    for level, message in issues:
        print(f"  {level}: {message}")
    return 1 if any(level == "ERROR" for level, _ in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
