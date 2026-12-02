#!/usr/bin/env python3
"""Validate a paper claim map against saved evidence."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
CLAIM_TYPES = {"headline", "supporting", "table_only"}
WORDING_STRENGTHS = {
    "proof", "consistent_results", "controlled_experiment",
    "single_setting", "explanation",
}
CLAIM_STATUSES = {"supported", "partial", "unsupported", "todo"}
EVIDENCE_KINDS = {"experiment", "table", "figure", "derivation", "proof", "analysis"}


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


def check_claim_map(spec: dict[str, Any], root: Path, strict: bool) -> dict[str, Any]:
    claims = spec.get("claims")
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a non-empty list")
        claims = []
    seen: set[str] = set()
    for index, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            errors.append(f"claim[{index}] must be an object")
            continue
        cid = str(claim.get("id", "")).strip()
        if not cid:
            errors.append(f"claim[{index}] missing id")
            continue
        if cid in seen:
            errors.append(f"duplicate claim id: {cid}")
        seen.add(cid)
        text = str(claim.get("text", "")).strip()
        if not text:
            errors.append(f"{cid}: missing text")
        if "[TODO" in text and strict:
            errors.append(f"{cid}: TODO remains in strict mode")
        elif "[TODO" in text:
            warnings.append(f"{cid}: TODO remains")
        if claim.get("type") not in CLAIM_TYPES:
            errors.append(f"{cid}: invalid type")
        if claim.get("wording_strength") not in WORDING_STRENGTHS:
            errors.append(f"{cid}: invalid wording_strength")
        if claim.get("status") not in CLAIM_STATUSES:
            errors.append(f"{cid}: invalid status")
        if claim.get("status") == "unsupported":
            errors.append(f"{cid}: unsupported claim")
        if claim.get("status") == "todo" and strict:
            errors.append(f"{cid}: todo claim in strict mode")
        elif claim.get("status") == "todo":
            warnings.append(f"{cid}: todo claim")
        if claim.get("wording_strength") == "single_setting" and not str(claim.get("scope", "")).strip():
            warnings.append(f"{cid}: single_setting claim has no scope")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{cid}: evidence must be non-empty")
            continue
        for ev_index, item in enumerate(evidence, start=1):
            if not isinstance(item, dict):
                errors.append(f"{cid}: evidence[{ev_index}] must be an object")
                continue
            path_value = item.get("path")
            if not isinstance(path_value, str) or not path_value:
                errors.append(f"{cid}: evidence[{ev_index}] missing path")
                continue
            path = resolve_path(root, path_value)
            if not path.exists():
                errors.append(f"{cid}: evidence not found: {path_value}")
            if item.get("kind") is not None and item.get("kind") not in EVIDENCE_KINDS:
                errors.append(f"{cid}: invalid evidence kind {item.get('kind')!r}")
            if item.get("metric") and not str(item.get("run_id", "")).strip():
                warnings.append(f"{cid}: metric evidence has no run_id")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "root": str(root),
        "verdict": verdict,
        "claim_count": len(seen),
        "errors": errors,
        "warnings": warnings,
        "note": "A claim map is a planning gate, not a substitute for manuscript review.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a claim map")
    p_check.add_argument("--spec", required=True)
    p_check.add_argument("--root", default=".")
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
    root = Path(args.root).expanduser().resolve()
    payload = check_claim_map(
        load_structured(Path(args.spec).expanduser().resolve()), root, args.strict
    )
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
