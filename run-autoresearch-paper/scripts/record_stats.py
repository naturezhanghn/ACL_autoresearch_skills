#!/usr/bin/env python3
"""Atomically update an autoresearch statistics record."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load(path: Path) -> dict:
    if not path.exists():
        return {
            "idea_id": path.stem.removesuffix("_stats"),
            "status": "running",
            "started_at": utc_now(),
            "updated_at": utc_now(),
            "finished_at": None,
            "elapsed_seconds": 0,
            "tokens": {
                "prompt": None,
                "completion": None,
                "total": None,
                "source": "unavailable",
                "estimated": False,
            },
            "stages": [],
            "gpu": {
                "devices": [],
                "peak_memory_mib": {},
                "average_utilization_pct": {},
            },
            "artifacts": [],
            "blockers": [],
        }
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def add_unique(items: list, values: list) -> None:
    existing = {json.dumps(item, sort_keys=True, ensure_ascii=False) for item in items}
    for value in values:
        marker = json.dumps(value, sort_keys=True, ensure_ascii=False)
        if marker not in existing:
            items.append(value)
            existing.add(marker)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stats", required=True)
    parser.add_argument("--phase", default="")
    parser.add_argument("--event", default="")
    parser.add_argument("--status", choices=["initialized", "running", "passed", "blocked", "complete"])
    parser.add_argument("--prompt-tokens", type=int)
    parser.add_argument("--completion-tokens", type=int)
    parser.add_argument("--token-source", default="unavailable")
    parser.add_argument("--estimated", action="store_true")
    parser.add_argument("--elapsed-seconds", type=float)
    parser.add_argument("--artifact", action="append", default=[])
    parser.add_argument("--blocker", action="append", default=[])
    parser.add_argument("--gpu-json", help="JSON snapshot from gpu_status.py")
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()

    stats_path = Path(args.stats).expanduser().resolve()
    stats = load(stats_path)
    now = utc_now()
    stats["updated_at"] = now

    if args.status:
        stats["status"] = args.status
    if args.elapsed_seconds is not None:
        stats["elapsed_seconds"] = round(float(args.elapsed_seconds), 3)

    if args.prompt_tokens is not None or args.completion_tokens is not None:
        prompt = args.prompt_tokens or 0
        completion = args.completion_tokens or 0
        previous_prompt = stats["tokens"].get("prompt") or 0
        previous_completion = stats["tokens"].get("completion") or 0
        stats["tokens"]["prompt"] = previous_prompt + prompt
        stats["tokens"]["completion"] = previous_completion + completion
        stats["tokens"]["total"] = stats["tokens"]["prompt"] + stats["tokens"]["completion"]
        stats["tokens"]["source"] = args.token_source
        stats["tokens"]["estimated"] = bool(args.estimated)

    if args.phase or args.event:
        stats["stages"].append(
            {
                "timestamp": now,
                "phase": args.phase,
                "event": args.event,
                "status": args.status or "running",
            }
        )

    add_unique(stats["artifacts"], args.artifact)
    for blocker in args.blocker:
        add_unique(stats["blockers"], [{"timestamp": now, "text": blocker}])

    if args.gpu_json:
        with Path(args.gpu_json).expanduser().resolve().open(encoding="utf-8") as handle:
            gpu = json.load(handle)
        stats["gpu"] = gpu

    if args.finish:
        stats["finished_at"] = now
        stats["status"] = "complete"

    stats_path.parent.mkdir(parents=True, exist_ok=True)
    temp = stats_path.with_suffix(stats_path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(stats, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, stats_path)
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
