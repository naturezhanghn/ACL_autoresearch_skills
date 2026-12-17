#!/usr/bin/env python3
"""Check measured resource use, optionally including the next job's reservation."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
KEYS = ("total_tokens", "cost_usd", "gpu_hours", "reviewer_calls", "api_calls", "wall_seconds",
        "optimizer_steps", "training_tokens", "peak_memory_mib")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def nested_get(payload: Any, path: str) -> Any:
    current = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(path)
        current = current[part]
    return current


def numeric(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative")
    return number


def check_budget(budget: dict[str, Any], usage: dict[str, Any], allow_missing: bool = False,
                 reserve: dict[str, Any] | None = None) -> dict[str, Any]:
    expected = {f"max_{k}" for k in KEYS}
    unknown = {key for key in budget if key.startswith("max_")} - expected
    if unknown:
        raise ValueError("unknown budget limits: " + ", ".join(sorted(unknown)))
    if not any(budget.get(k) is not None for k in expected):
        raise ValueError("declare at least one resource limit")
    if reserve is not None and (allow_missing or set(reserve) - set(KEYS)):
        raise ValueError("reservations require known resource names and complete usage")
    warn_fraction = float(budget.get("warn_fraction", 0.8))
    if not 0 < warn_fraction <= 1:
        raise ValueError("warn_fraction must be in (0, 1]")
    rows: list[dict[str, Any]] = []
    blocked = False
    warned = False
    for key in KEYS:
        max_value = budget.get(f"max_{key}")
        if max_value is None:
            continue
        maximum = numeric(max_value, f"max_{key}")
        try:
            used = numeric(nested_get(usage, key), key)
        except KeyError:
            status = "warn" if allow_missing else "blocked"
            rows.append({"metric": key, "status": status, "used": None, "max": maximum,
                         "detail": "usage missing"})
            blocked |= status == "blocked"
            warned |= status == "warn"
            continue
        reserved = numeric(nested_get(reserve, key), key) if reserve is not None and key in reserve else 0
        if reserve is not None and key not in reserve:
            raise ValueError(f"reservation missing {key}, use zero only when the job does not consume it")
        projected = max(used, reserved) if key == "peak_memory_mib" else used + reserved
        ratio = projected / maximum if maximum else float(projected > 0)
        if projected > maximum:
            status = "blocked"
            blocked = True
        elif ratio >= warn_fraction:
            status = "warn"
            warned = True
        else:
            status = "pass"
        rows.append({"metric": key, "status": status, "used": used, "max": maximum,
                     "reserved": reserved, "projected": projected,
                     "ratio": round(ratio, 6)})
    verdict = "BLOCKED" if blocked else "WARN" if warned else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "verdict": verdict,
        "budget": budget,
        "usage": usage,
        "rows": rows,
        "note": "A budget PASS is an execution constraint, not a paper-quality verdict.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="compare usage against a budget")
    p_check.add_argument("--budget", required=True)
    p_check.add_argument("--usage", required=True)
    p_check.add_argument("--reserve", help="estimated upper bounds for the next job, using the usage keys")
    p_check.add_argument("--allow-missing", action="store_true")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    budget = load_structured(Path(args.budget).expanduser().resolve())
    usage = load_structured(Path(args.usage).expanduser().resolve())
    reserve = load_structured(Path(args.reserve)) if args.reserve else None
    payload = check_budget(budget, usage, args.allow_missing, reserve)
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
