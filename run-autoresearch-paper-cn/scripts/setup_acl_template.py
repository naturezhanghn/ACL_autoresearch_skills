#!/usr/bin/env python3
"""Copy the bundled official ACL style files into a paper directory.

The skill ships the complete acl-style-files-master tree under assets/.
This helper prepares a paper directory with the style dependencies and one
entry-point .tex file, while refusing to overwrite existing work by default.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ROOT = SKILL_ROOT / "assets" / "acl-style-files-master"
COMMON_FILES = (
    "acl.sty",
    "acl_natbib.bst",
    "anthology.bib.txt",
    "custom.bib",
    "acl_latex.tex",
    "acl_lualatex.tex",
    "formatting.md",
    "README.md",
)


def copy_one(src: Path, dst: Path, force: bool, results: list[tuple[str, str]]) -> None:
    if not src.is_file():
        raise FileNotFoundError(f"missing template file: {src}")
    if dst.exists():
        if dst.is_file() and src.read_bytes() == dst.read_bytes():
            results.append((str(dst), "unchanged"))
            return
        if not force:
            raise FileExistsError(f"refusing to overwrite {dst}; pass --force")
    shutil.copy2(src, dst)
    results.append((str(dst), "copied"))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prepare an ACL paper directory from the bundled template."
    )
    parser.add_argument("--target", required=True, help="destination paper directory")
    parser.add_argument(
        "--engine",
        choices=("latex", "lualatex"),
        default="latex",
        help="choose acl_latex.tex or acl_lualatex.tex as main.tex",
    )
    parser.add_argument(
        "--main-name",
        default="main.tex",
        help="entry-point filename copied from the selected ACL template",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite existing destination files with different contents",
    )
    parser.add_argument(
        "--include-tests",
        action="store_true",
        help="also copy upstream .github and tests directories",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable summary",
    )
    args = parser.parse_args()

    if not TEMPLATE_ROOT.is_dir():
        raise FileNotFoundError(
            f"bundled ACL template is missing: {TEMPLATE_ROOT}. "
            "Reinstall the skill or restore assets/acl-style-files-master."
        )
    target = Path(args.target).expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, str]] = []

    for name in COMMON_FILES:
        src = TEMPLATE_ROOT / name
        dst_name = name
        if name == "formatting.md":
            dst_name = "ACL_FORMATTING.md"
        elif name == "README.md":
            dst_name = "ACL_TEMPLATE_README.md"
        copy_one(src, target / dst_name, args.force, results)

    selected = "acl_latex.tex" if args.engine == "latex" else "acl_lualatex.tex"
    copy_one(TEMPLATE_ROOT / selected, target / args.main_name, args.force, results)

    if args.include_tests:
        for dirname in (".github", "tests"):
            src = TEMPLATE_ROOT / dirname
            dst = target / f"acl-template-{dirname.lstrip('.')}"
            if dst.exists() and not args.force:
                raise FileExistsError(f"refusing to overwrite {dst}; pass --force")
            shutil.copytree(src, dst, dirs_exist_ok=args.force)
            results.append((str(dst), "copied-tree"))

    if args.json:
        import json

        print(
            json.dumps(
                {
                    "template": str(TEMPLATE_ROOT),
                    "target": str(target),
                    "engine": args.engine,
                    "main": str(target / args.main_name),
                    "files": results,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(f"ACL template: {TEMPLATE_ROOT}")
        print(f"Paper target: {target}")
        print(f"Entry point: {target / args.main_name}")
        for path, status in results:
            print(f"{status:12} {path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1)
