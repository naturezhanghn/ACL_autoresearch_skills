#!/usr/bin/env python3
"""Create a reusable autoresearch output skeleton and stats record."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from pdf_layout import gate_value


SUBDIRS = [
    "paper",
    "data",
    "code",
    "tables/source",
    "tables/final",
    "figures/source",
    "figures/final",
    "logs/gpu",
    "reviews",
    "artifacts",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idea-dir", required=True)
    parser.add_argument("--idea-id")
    parser.add_argument("--stats-root")
    args = parser.parse_args()

    idea_dir = Path(args.idea_dir).expanduser().resolve()
    idea_id = args.idea_id or idea_dir.name
    if not idea_id or "/" in idea_id or "\\" in idea_id or idea_id in {".", ".."}:
        parser.error("--idea-id must be a simple directory name")
    if not idea_dir.exists() or not idea_dir.is_dir():
        parser.error(f"idea directory does not exist: {idea_dir}")

    logs = idea_dir / "logs"
    new_idea = not (logs / "stats_location.json").exists() and not (logs / "idea_lab/idea_gate.json").exists()
    for subdir in SUBDIRS:
        (idea_dir / subdir).mkdir(parents=True, exist_ok=True)

    stats_root = (
        Path(args.stats_root).expanduser().resolve()
        if args.stats_root
        else idea_dir.parent / "_auto_research_stats"
    )
    stats_root.mkdir(parents=True, exist_ok=True)
    stats_path = stats_root / f"{idea_id}_stats.json"
    timeline_path = stats_root / f"{idea_id}_timeline.log"

    now = utc_now()
    if stats_path.exists():
        with stats_path.open(encoding="utf-8") as handle:
            stats = json.load(handle)
        stats["updated_at"] = now
    else:
        stats = {
            "idea_id": idea_id,
            "status": "initialized",
            "idea_dir": str(idea_dir),
            "started_at": now,
            "updated_at": now,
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

    if not stats_path.exists():
        atomic_write_json(stats_path, stats)
    if new_idea and not (logs / "idea_policy.json").exists():
        atomic_write_json(logs / "idea_policy.json", {"schema_version": "1.1", "require_design": True})
    atomic_write_json(idea_dir / "logs" / "stats_location.json",
                      {"stats": os.path.relpath(stats_path, idea_dir) if stats_path.drive == idea_dir.drive else str(stats_path)})
    policy_path = idea_dir / "logs" / "review_policy.json"
    if not policy_path.exists() and not any((idea_dir / "reviews").glob("mock_review_round_*.json")):
        atomic_write_json(policy_path, {
            "reviewers": int(gate_value("review", "reviewers", 5)),
            "require_sources": True,
            "minimum_mean": float(gate_value("review", "minimum_mean", 4.0)),
            "scale_max": int(gate_value("review", "scale_max", 5)),
        })
    with timeline_path.open("a", encoding="utf-8") as handle:
        handle.write(f"{now}\tinitialized\t{idea_dir}\n")

    print(json.dumps({"idea_dir": str(idea_dir), "stats": str(stats_path)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
