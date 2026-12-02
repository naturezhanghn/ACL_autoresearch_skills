#!/usr/bin/env python3
"""Detect stale research runs without making any quality judgment."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"


def parse_time(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def check(state_path: Path, stale_seconds: int, now: datetime | None = None) -> dict[str, Any]:
    if not state_path.exists():
        return {
            "schema_version": SCHEMA_VERSION,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "state": str(state_path),
            "status": "BLOCKED",
            "stale": True,
            "age_seconds": None,
            "note": "Missing run state; this is a blocker, not a quality verdict.",
        }
    state = json.loads(state_path.read_text(encoding="utf-8"))
    updated = parse_time(str(state["updated_at"]))
    current = now or datetime.now(timezone.utc)
    age = max(0.0, (current - updated).total_seconds())
    stale = age > stale_seconds
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": current.isoformat(),
        "state": str(state_path),
        "run_id": state.get("run_id", ""),
        "status": "STALE" if stale else "HEALTHY",
        "stale": stale,
        "age_seconds": round(age, 3),
        "stale_seconds": stale_seconds,
        "note": "STALE asks for a heartbeat or human nudge; it never judges quality.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a run heartbeat")
    p_check.add_argument("--state", required=True)
    p_check.add_argument("--stale-seconds", type=int, default=3600)
    p_check.add_argument("--now", default="", help="ISO timestamp for deterministic tests")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    now = parse_time(args.now) if args.now else None
    payload = check(Path(args.state).expanduser().resolve(), args.stale_seconds, now)
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if payload["status"] == "HEALTHY":
        return 0
    return 1 if payload["status"] == "STALE" else 3


if __name__ == "__main__":
    raise SystemExit(main())
