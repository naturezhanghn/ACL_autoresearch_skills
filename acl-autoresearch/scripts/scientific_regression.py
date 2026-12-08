#!/usr/bin/env python3
"""Compare a candidate against a baseline for scientific regressions.

This gate is deliberately narrower than a paper-quality judgment. It checks
whether a candidate regresses named metrics or breaks frozen protocol
invariants (split hash, evaluator hash, leakage flag, and similar).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured, normalize_direction


SCHEMA_VERSION = "1.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def finite_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number


def compare(spec: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(spec.get("metrics"), dict) or not spec["metrics"]:
        raise ValueError("metrics must be a non-empty object")
    direction = normalize_direction(str(spec.get("direction", "higher_is_better")))
    metric_rows: list[dict[str, Any]] = []
    hard_regressions: list[str] = []

    for name, raw in spec["metrics"].items():
        if not isinstance(raw, dict):
            raise ValueError(f"metric {name} must be an object")
        baseline = finite_number(raw.get("baseline"), f"{name}.baseline")
        candidate = finite_number(raw.get("candidate"), f"{name}.candidate")
        tolerance = finite_number(raw.get("min_delta", 0.0), f"{name}.min_delta")
        if tolerance < 0:
            raise ValueError(f"{name}.min_delta must be non-negative")
        delta = candidate - baseline
        metric_direction = normalize_direction(str(raw.get("direction", direction)))
        if metric_direction == "higher_is_better":
            regressed = candidate < baseline - tolerance
        else:
            regressed = candidate > baseline + tolerance
        row = {
            "metric": name,
            "direction": metric_direction,
            "baseline": baseline,
            "candidate": candidate,
            "delta": delta,
            "min_delta": tolerance,
            "regressed": regressed,
        }
        metric_rows.append(row)
        if regressed:
            hard_regressions.append(name)

    invariant_rows: list[dict[str, Any]] = []
    invariant_mismatches: list[str] = []
    invariants = spec.get("invariants", {})
    if not isinstance(invariants, dict):
        raise ValueError("invariants must be an object")
    for name, raw in invariants.items():
        if not isinstance(raw, dict) or "baseline" not in raw or "candidate" not in raw:
            raise ValueError(f"invariant {name} must contain baseline and candidate")
        equal = raw["baseline"] == raw["candidate"]
        row = {
            "invariant": name,
            "baseline": raw["baseline"],
            "candidate": raw["candidate"],
            "equal": equal,
        }
        invariant_rows.append(row)
        if not equal:
            invariant_mismatches.append(name)

    verdict = "STABLE" if not hard_regressions and not invariant_mismatches else "REVISE"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "direction": direction,
        "verdict": verdict,
        "hard_regressions": hard_regressions,
        "invariant_mismatches": invariant_mismatches,
        "metrics": metric_rows,
        "invariants": invariant_rows,
        "note": "STABLE means no measured green-to-red transition; it is not paper acceptance.",
    }


def markdown_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Scientific regression report",
        "",
        f"- Verdict: **{payload['verdict']}**",
        f"- Direction: `{payload['direction']}`",
        f"- Hard regressions: {', '.join(payload['hard_regressions']) or 'none'}",
        f"- Invariant mismatches: {', '.join(payload['invariant_mismatches']) or 'none'}",
        "",
        "| Metric | Direction | Baseline | Candidate | Delta | Regressed |",
        "|---|---|---:|---:|---:|:---:|",
    ]
    for row in payload["metrics"]:
        lines.append(
            f"| {row['metric']} | {row['direction']} | {row['baseline']} | {row['candidate']} | "
            f"{row['delta']:+.6g} | {'yes' if row['regressed'] else 'no'} |"
        )
    if payload["invariants"]:
        lines.extend(
            [
                "",
                "| Invariant | Baseline | Candidate | Equal |",
                "|---|---|---|---:|",
            ]
        )
        for row in payload["invariants"]:
            lines.append(
                f"| {row['invariant']} | `{row['baseline']}` | `{row['candidate']}` | "
                f"{'yes' if row['equal'] else 'no'} |"
            )
    lines.extend(["", payload["note"], ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_compare = sub.add_parser("compare", help="compare a baseline and candidate specification")
    p_compare.add_argument("--spec", required=True)
    p_compare.add_argument("--output", default="")
    p_compare.add_argument("--format", choices=["json", "md"], default="json")
    p_compare.set_defaults(func=cmd_compare)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_compare(args: argparse.Namespace) -> int:
    payload = compare(load_structured(Path(args.spec)))
    if args.format == "md":
        rendered = markdown_report(payload)
        print(rendered)
        if args.output:
            output = Path(args.output).expanduser().resolve()
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(rendered, encoding="utf-8")
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        if args.output:
            atomic_write_json(Path(args.output), payload)
    return 0 if payload["verdict"] == "STABLE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
