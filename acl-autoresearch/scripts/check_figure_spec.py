#!/usr/bin/env python3
"""Validate a paper figure plan before drawing or placing figures."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
FIGURE_TYPES = {
    "figure1", "method-overview", "results", "qualitative", "plot",
    "concept", "diagnosis", "showcase", "system", "resource", "ablation", "teaser",
}
STATUSES = {"draft", "draw-now", "placeholder", "final"}
RESULT_TYPES = {"results", "qualitative", "plot", "ablation"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def resolve_path(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def check_figures(spec: dict[str, Any], root: Path) -> dict[str, Any]:
    figures = spec.get("figures")
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(figures, list) or not figures:
        errors.append("figures must be a non-empty list")
        figures = []
    seen: set[str] = set()
    for index, figure in enumerate(figures, start=1):
        if not isinstance(figure, dict):
            errors.append(f"figures[{index}] must be an object")
            continue
        fid = str(figure.get("id", "")).strip()
        if not fid:
            errors.append(f"figures[{index}] missing id")
            continue
        if fid in seen:
            errors.append(f"duplicate figure id: {fid}")
        seen.add(fid)
        if not str(figure.get("claim", "")).strip():
            errors.append(f"{fid}: missing claim")
        if figure.get("type") not in FIGURE_TYPES:
            errors.append(f"{fid}: invalid type")
        if figure.get("status") not in STATUSES:
            errors.append(f"{fid}: invalid status")
        for field in ("place", "caption_takeaway"):
            if not str(figure.get(field, "")).strip():
                errors.append(f"{fid}: missing {field}")
        panels = figure.get("panels")
        if not isinstance(panels, list) or not panels:
            errors.append(f"{fid}: panels must be non-empty")
        materials = figure.get("materials")
        if not isinstance(materials, list) or not materials:
            errors.append(f"{fid}: materials must be non-empty")
        if figure.get("status") == "placeholder":
            if not str(figure.get("placeholder_description", "")).strip():
                errors.append(f"{fid}: placeholder needs placeholder_description")
        source = figure.get("source")
        if figure.get("status") == "final" and figure.get("type") in RESULT_TYPES:
            if not isinstance(source, str) or not source:
                errors.append(f"{fid}: final result figure needs source artifact")
            elif not resolve_path(root, source).is_file():
                errors.append(f"{fid}: source not found: {source}")
        if figure.get("type") in RESULT_TYPES and figure.get("status") == "draw-now":
            warnings.append(f"{fid}: result figure marked draw-now; verify real data")

    final = spec.get("final", False) or (
        figures and all(isinstance(figure, dict) and figure.get("status") == "final" for figure in figures)
    )
    final_figures = [figure for figure in figures if isinstance(figure, dict)]
    if final and any(figure.get("status") != "final" for figure in final_figures):
        errors.append("every figure in a final paper must have final status")
    if final:
        for index, figure in enumerate(final_figures, start=1):
            artifact = figure.get("artifact")
            if not isinstance(artifact, str) or not artifact:
                errors.append(f"figures[{index}]: final figure needs artifact")
            else:
                rendered = resolve_path(root, artifact)
                if not rendered.is_file() or not rendered.stat().st_size:
                    errors.append(f"figures[{index}]: missing or empty rendered figure: {artifact}")
                elif rendered.suffix.lower() not in {".pdf", ".png", ".svg", ".jpg", ".jpeg", ".eps"}:
                    errors.append(f"figures[{index}]: expected a rendered figure file: {artifact}")
        types = {figure.get("type") for figure in final_figures}
        if not types & {"figure1", "teaser", "diagnosis"}:
            errors.append("final plan needs a teaser/visual thesis")
        if "method-overview" not in types:
            errors.append("final plan needs a method-overview")
        if not types & RESULT_TYPES:
            errors.append("final plan needs a result figure")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "root": str(root),
        "verdict": verdict,
        "figure_count": len(seen),
        "final": bool(final),
        "errors": errors,
        "warnings": warnings,
        "note": "PASS checks planning fields; it does not judge scientific or visual quality.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a figure specification")
    p_check.add_argument("--spec", required=True)
    p_check.add_argument("--root", default=".")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    payload = check_figures(
        load_structured(Path(args.spec).expanduser().resolve()), root
    )
    payload["source_sha256"] = hashlib.sha256(Path(args.spec).expanduser().resolve().read_bytes()).hexdigest()
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
