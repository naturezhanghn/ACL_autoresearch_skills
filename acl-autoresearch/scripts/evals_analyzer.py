#!/usr/bin/env python3
"""Analyze an ACL metric-loop results TSV for plateaus and failure patterns."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
DIRECTION_COMMENT_RE = re.compile(r"metric_direction:\s*(higher_is_better|lower_is_better)")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def parse_float(value: str, label: str) -> float | None:
    text = value.strip()
    if text in {"", "-", "None", "null"}:
        return None
    try:
        number = float(text)
    except ValueError as exc:
        raise ValueError(f"invalid {label}: {value!r}") from exc
    if not math.isfinite(number):
        raise ValueError(f"{label} must be finite")
    return number


def load_tsv(path: Path) -> tuple[list[dict[str, Any]], str]:
    if not path.exists():
        raise FileNotFoundError(f"results TSV not found: {path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    direction = ""
    header: list[str] | None = None
    rows: list[dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        if line.startswith("#"):
            match = DIRECTION_COMMENT_RE.search(line)
            if match:
                direction = match.group(1)
            continue
        if header is None:
            header = line.split("\t")
            if "iteration" not in header or "metric" not in header or "status" not in header:
                raise ValueError("TSV must contain iteration, metric, and status columns")
            continue
        values = line.split("\t")
        if len(values) != len(header):
            raise ValueError(f"TSV row has {len(values)} fields, expected {len(header)}")
        raw = dict(zip(header, values))
        rows.append(
            {
                "iteration": int(raw["iteration"]),
                "metric": parse_float(raw.get("metric", ""), "metric"),
                "delta": parse_float(raw.get("delta", ""), "delta"),
                "status": raw.get("status", "").strip(),
                "guard": raw.get("guard", "-").strip(),
                "description": raw.get("description", "").strip(),
            }
        )
    if header is None:
        raise ValueError("TSV has no header")
    if not rows:
        raise ValueError("TSV has no data rows")
    return rows, direction


def analyze(rows: list[dict[str, Any]], direction: str, plateau_window: int, min_delta: float,
            target: float | None = None) -> dict[str, Any]:
    if direction not in {"higher_is_better", "lower_is_better"}:
        raise ValueError("direction must be higher_is_better or lower_is_better")
    baseline_row = next((row for row in rows if row["status"] == "baseline"), None)
    numeric = [row for row in rows if row["metric"] is not None]
    if not numeric:
        raise ValueError("no numeric metric rows")
    eligible = [
        row for row in numeric
        if row["status"] in {"baseline", "keep"}
    ] or numeric
    baseline = (
        baseline_row["metric"]
        if baseline_row is not None and baseline_row["metric"] is not None
        else numeric[0]["metric"]
    )

    def gain(candidate: float) -> float:
        delta = candidate - baseline
        return delta if direction == "higher_is_better" else -delta

    best_row = max(eligible, key=lambda row: (row["metric"], -row["iteration"]))
    if direction == "lower_is_better":
        best_row = min(eligible, key=lambda row: (row["metric"], row["iteration"]))

    running_best = baseline
    plateau_run = 0
    max_plateau_run = 0
    numeric_values: list[float] = []
    for row in numeric:
        value = row["metric"]
        if value is None:
            continue
        numeric_values.append(value)
        row_gain = gain(value)
        best_gain = gain(running_best)
        if row["status"] in {"baseline", "keep"} and row_gain > best_gain + min_delta:
            running_best = value
            plateau_run = 0
        elif row["status"] != "baseline":
            plateau_run += 1
            max_plateau_run = max(max_plateau_run, plateau_run)

    status_counts = Counter(row["status"] for row in rows)
    non_baseline = [row for row in rows if row["status"] != "baseline"]
    keep_count = status_counts.get("keep", 0)
    keep_rate = keep_count / len(non_baseline) if non_baseline else 0.0

    anomalies: list[str] = []
    discard_streak = 0
    for row in rows:
        if row["status"] == "discard":
            discard_streak += 1
            if discard_streak == 3:
                anomalies.append("three_or_more_consecutive_discards")
        else:
            discard_streak = 0
    if status_counts.get("guard-fail", 0):
        anomalies.append("guard_failures")
    if status_counts.get("crash", 0):
        anomalies.append("verify_crashes")
    if status_counts.get("metric-error", 0):
        anomalies.append("metric_parse_errors")
    if status_counts.get("budget-error", 0):
        anomalies.append("fixed_budget_mismatches")
    if len(numeric_values) >= 4:
        signs = [1 if b > a else -1 if b < a else 0 for a, b in zip(numeric_values, numeric_values[1:])]
        sign_changes = sum(1 for a, b in zip(signs, signs[1:]) if a and b and a != b)
        if sign_changes >= 3:
            anomalies.append("metric_oscillation")

    total_gain = gain(best_row["metric"])
    recommendation = "STOP" if target is not None and gain(target) <= total_gain else (
        "FORK_OR_STOP" if max_plateau_run >= plateau_window else "CONTINUE"
    )
    return {
        "schema_version": SCHEMA_VERSION,
        "analyzed_at": utc_now(),
        "direction": direction,
        "iterations_run": max(row["iteration"] for row in rows),
        "baseline": baseline,
        "best": best_row["metric"],
        "best_iteration": best_row["iteration"],
        "gain": total_gain,
        "keep_count": keep_count,
        "keep_rate": keep_rate,
        "status_counts": dict(sorted(status_counts.items())),
        "guard_failures": status_counts.get("guard-fail", 0),
        "crashes": status_counts.get("crash", 0),
        "metric_errors": status_counts.get("metric-error", 0),
        "budget_errors": status_counts.get("budget-error", 0),
        "plateau_window": plateau_window,
        "max_plateau_run": max_plateau_run,
        "plateau_detected": max_plateau_run >= plateau_window,
        "anomalies": anomalies,
        "target": target,
        "recommendation": recommendation,
    }


def markdown_report(payload: dict[str, Any]) -> str:
    lines = [
        "# Metric-loop eval report",
        "",
        f"- Direction: `{payload['direction']}`",
        f"- Iterations: {payload['iterations_run']}",
        f"- Baseline: {payload['baseline']}",
        f"- Best: {payload['best']} at iteration {payload['best_iteration']}",
        f"- Gain: {payload['gain']:+.6g}",
        f"- Plateau: {payload['plateau_detected']} ({payload['max_plateau_run']} rows)",
        f"- Recommendation: **{payload['recommendation']}**",
        f"- Anomalies: {', '.join(payload['anomalies']) or 'none'}",
        "",
        "## Status counts",
        "",
        "| Status | Count |",
        "|---|---:|",
    ]
    for status, count in payload["status_counts"].items():
        lines.append(f"| {status} | {count} |")
    lines.append("")
    return "\n".join(lines)


def cmd_analyze(args: argparse.Namespace) -> int:
    rows, detected_direction = load_tsv(Path(args.tsv).expanduser().resolve())
    direction = args.direction or detected_direction
    if not direction:
        raise ValueError("direction missing from TSV comment; pass --direction")
    payload = analyze(rows, direction, args.plateau_window, args.min_delta, args.target)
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
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_analyze = sub.add_parser("analyze", help="analyze a results TSV")
    p_analyze.add_argument("--tsv", required=True)
    p_analyze.add_argument(
        "--direction",
        choices=["higher_is_better", "lower_is_better"],
        default="",
        help="override the direction stored in the TSV comment",
    )
    p_analyze.add_argument("--plateau-window", type=int, default=5)
    p_analyze.add_argument("--min-delta", type=float, default=0.0)
    p_analyze.add_argument("--target", type=float)
    p_analyze.add_argument("--format", choices=["json", "md"], default="json")
    p_analyze.add_argument("--output", default="")
    p_analyze.set_defaults(func=cmd_analyze)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
