#!/usr/bin/env python3
"""Manage isolated Git-worktree branches for fork-and-flush research rounds.

The script prepares worktrees and records branch metrics. It does not spawn
agents, merge code, push, or delete branches automatically.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
DEFAULT_BRANCH_PREFIX = "autoresearch/lab"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def git(repo: Path, *args: str, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def git_root(repo: Path) -> Path:
    root = Path(git(repo, "rev-parse", "--show-toplevel")).resolve()
    return root


def safe_name(value: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-")
    if not clean:
        raise ValueError("branch identifier cannot be empty")
    return clean[:72]


def load_manifest(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"manifest not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported manifest schema: {payload.get('schema_version')}")
    if not isinstance(payload.get("branches"), list) or not payload["branches"]:
        raise ValueError("manifest branches must be a non-empty list")
    return payload


def brief_text(manifest: dict[str, Any], branch: dict[str, Any]) -> str:
    assignment = branch.get("assignment")
    assigned = assignment if assignment else "Choose your own highest-leverage experiment."
    return (
        "# Autoresearch branch brief\n\n"
        f"Goal: {manifest['goal']}\n\n"
        f"Metric: {manifest['metric']} ({manifest['direction']})\n\n"
        f"Base commit: `{manifest['base_commit']}`\n\n"
        f"Split hash: `{manifest.get('split_hash', 'not-recorded')}`\n\n"
        f"Evaluator hash: `{manifest.get('evaluator_hash', 'not-recorded')}`\n\n"
        f"Seed: `{manifest.get('seed', 'not-recorded')}`\n\n"
        f"Branch iteration budget: {manifest.get('branch_iteration_budget', 'not-recorded')}\n\n"
        f"Branch kind: **{branch['kind']}**\n\n"
        f"Assigned experiment: {assigned}\n\n"
        "Read only the repository artifacts and results log available in this worktree. "
        "Do not assume the leader's hidden reasoning. Make one focused change per iteration, "
        "commit before verification, run Verify and Guard, and preserve failed attempts in the log. "
        "Do not inspect or tune on the test/holdout split. Do not share scores or hidden reasoning "
        "with another branch before selection.\n"
    )


def round_schedule(
    iterations: int,
    current_iteration: int,
    last_fork_iteration: int = 0,
    iterations_since_keep: int = 0,
    fork_count: int = 4,
    guided_fraction: float = 0.5,
) -> dict[str, Any]:
    if iterations < 1:
        raise ValueError("iterations must be positive")
    if current_iteration < 0 or last_fork_iteration < 0 or iterations_since_keep < 0:
        raise ValueError("iteration counters must be non-negative")
    if fork_count < 2 or fork_count > 8:
        raise ValueError("fork_count must be between 2 and 8")
    if not 0.0 <= guided_fraction <= 1.0:
        raise ValueError("guided_fraction must be between 0 and 1")
    if iterations < 12:
        scheduled = [max(1, round(0.5 * iterations))]
    else:
        scheduled = [max(1, round(0.33 * iterations)), max(1, round(0.66 * iterations))]
    next_scheduled = next((point for point in scheduled if point > last_fork_iteration), None)
    due_scheduled = next_scheduled is not None and current_iteration >= next_scheduled
    due_early = iterations_since_keep >= 5
    trigger = "scheduled" if due_scheduled else "early" if due_early else ""
    return {
        "iterations": iterations,
        "current_iteration": current_iteration,
        "last_fork_iteration": last_fork_iteration,
        "iterations_since_keep": iterations_since_keep,
        "scheduled_points": scheduled,
        "next_scheduled_iteration": next_scheduled,
        "due": bool(trigger),
        "trigger": trigger,
        "branch_iteration_budget": max(2, round(0.06 * iterations)),
        "fork_count": fork_count,
        "guided_fraction": guided_fraction,
    }


def cmd_create(args: argparse.Namespace) -> int:
    repo = git_root(Path(args.repo).expanduser().resolve())
    root = Path(args.root).expanduser().resolve()
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"lab root is not empty: {root}")
    count = int(args.count)
    if count < 2 or count > 8:
        raise ValueError("count must be between 2 and 8")
    guided_fraction = float(args.guided_fraction)
    if not 0.0 <= guided_fraction <= 1.0:
        raise ValueError("guided_fraction must be between 0 and 1")
    guided_count = int(math.floor(count * guided_fraction))
    assignments = list(args.assignment or [])
    if guided_count > 0 and len(assignments) < guided_count:
        raise ValueError("provide one --assignment per guided branch")
    base_commit = git(repo, "rev-parse", args.base or "HEAD")
    iteration_budget = int(args.iteration_budget)
    if iteration_budget < 1:
        raise ValueError("iteration_budget must be positive")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    prefix = f"{DEFAULT_BRANCH_PREFIX}-{stamp}"
    root.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_at": utc_now(),
        "repo": str(repo),
        "root": str(root),
        "base_commit": base_commit,
        "goal": args.goal,
        "metric": args.metric,
        "direction": args.direction,
        "iteration_budget": iteration_budget,
        "branch_iteration_budget": max(2, round(0.06 * iteration_budget)),
        "round_trigger": args.round_trigger,
        "split_hash": args.split_hash,
        "evaluator_hash": args.evaluator_hash,
        "seed": args.seed,
        "guided_fraction": guided_fraction,
        "branches": [],
    }
    briefs_dir = root / "_briefs"
    briefs_dir.mkdir(parents=True, exist_ok=True)
    for index in range(1, count + 1):
        kind = "guided" if index <= guided_count else "random"
        assignment = assignments[index - 1] if kind == "guided" else None
        branch_name = f"{prefix}-{index:02d}"
        worktree = root / f"branch-{index:02d}"
        branch = {
            "id": f"branch-{index:02d}",
            "kind": kind,
            "assignment": assignment,
            "branch": branch_name,
            "worktree": str(worktree),
            "status": "created",
            "metric": None,
            "commit": base_commit,
            "notes": "",
        }
        brief = briefs_dir / f"{branch['id']}.md"
        brief.write_text(brief_text(manifest, branch), encoding="utf-8")
        branch["brief"] = str(brief)
        if not args.dry_run:
            git(repo, "worktree", "add", "-b", branch_name, str(worktree), base_commit)
        manifest["branches"].append(branch)
    manifest_path = root / "manifest.json"
    atomic_write_json(manifest_path, manifest)
    print(json.dumps({"manifest": str(manifest_path), "branches": manifest["branches"]},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).expanduser().resolve()
    manifest = load_manifest(manifest_path)
    branch = next((x for x in manifest["branches"] if x["id"] == args.branch_id), None)
    if branch is None:
        raise ValueError(f"unknown branch: {args.branch_id}")
    if args.metric is not None:
        metric = float(args.metric)
        if not math.isfinite(metric):
            raise ValueError("metric must be finite")
        branch["metric"] = metric
    if args.commit:
        branch["commit"] = args.commit
    if args.status:
        branch["status"] = args.status
    if args.notes:
        branch["notes"] = args.notes
    branch["updated_at"] = utc_now()
    manifest["updated_at"] = branch["updated_at"]
    atomic_write_json(manifest_path, manifest)
    print(json.dumps({"manifest": str(manifest_path), "branch": branch},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_select(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).expanduser().resolve()
    manifest = load_manifest(manifest_path)
    eligible = [x for x in manifest["branches"] if x.get("metric") is not None]
    if not eligible:
        raise ValueError("no branch has a recorded metric")
    direction = manifest["direction"]
    if direction not in {"higher_is_better", "lower_is_better"}:
        raise ValueError("manifest direction must be higher_is_better or lower_is_better")
    winner = (
        max(eligible, key=lambda x: x["metric"])
        if direction == "higher_is_better"
        else min(eligible, key=lambda x: x["metric"])
    )
    payload = {
        "schema_version": SCHEMA_VERSION,
        "selected_at": utc_now(),
        "metric_direction": direction,
        "winner": winner,
        "candidates": eligible,
    }
    winner_path = manifest_path.parent / "winner.json"
    atomic_write_json(winner_path, payload)
    print(json.dumps({"winner": winner_path, **payload}, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    manifest = load_manifest(Path(args.manifest).expanduser().resolve())
    rows = [
        {
            "id": x["id"],
            "kind": x["kind"],
            "status": x["status"],
            "metric": x["metric"],
            "commit": x["commit"],
            "assignment": x.get("assignment"),
        }
        for x in manifest["branches"]
    ]
    print(json.dumps({"goal": manifest["goal"], "metric": manifest["metric"],
                      "direction": manifest["direction"],
                      "branch_iteration_budget": manifest.get("branch_iteration_budget"),
                      "split_hash": manifest.get("split_hash"),
                      "evaluator_hash": manifest.get("evaluator_hash"),
                      "branches": rows},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_schedule(args: argparse.Namespace) -> int:
    payload = round_schedule(
        args.iterations,
        args.current_iteration,
        args.last_fork_iteration,
        args.iterations_since_keep,
        args.fork_count,
        args.guided_fraction,
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create", help="create isolated branches and worktrees")
    p_create.add_argument("--repo", required=True)
    p_create.add_argument("--root", required=True)
    p_create.add_argument("--count", type=int, default=4)
    p_create.add_argument("--guided-fraction", type=float, default=0.5)
    p_create.add_argument("--assignment", action="append", default=[],
                          help="one experiment assignment per guided branch")
    p_create.add_argument("--base", default="HEAD")
    p_create.add_argument("--goal", required=True)
    p_create.add_argument("--metric", required=True)
    p_create.add_argument("--direction", choices=["higher_is_better", "lower_is_better"],
                          required=True)
    p_create.add_argument("--iteration-budget", type=int, default=25)
    p_create.add_argument("--round-trigger", default="manual")
    p_create.add_argument("--split-hash", default="")
    p_create.add_argument("--evaluator-hash", default="")
    p_create.add_argument("--seed", default="")
    p_create.add_argument("--dry-run", action="store_true")
    p_create.set_defaults(func=cmd_create)

    p_record = sub.add_parser("record", help="record one branch result")
    p_record.add_argument("--manifest", required=True)
    p_record.add_argument("--branch-id", required=True)
    p_record.add_argument("--metric", type=float)
    p_record.add_argument("--commit", default="")
    p_record.add_argument("--status", choices=["created", "running", "keep", "reject",
                                               "failed", "blocked"], default="")
    p_record.add_argument("--notes", default="")
    p_record.set_defaults(func=cmd_record)

    p_select = sub.add_parser("select", help="select the best recorded branch")
    p_select.add_argument("--manifest", required=True)
    p_select.set_defaults(func=cmd_select)

    p_status = sub.add_parser("status", help="show branch results")
    p_status.add_argument("--manifest", required=True)
    p_status.set_defaults(func=cmd_status)

    p_schedule = sub.add_parser("schedule", help="compute whether a fork-and-flush round is due")
    p_schedule.add_argument("--iterations", type=int, required=True)
    p_schedule.add_argument("--current-iteration", type=int, required=True)
    p_schedule.add_argument("--last-fork-iteration", type=int, default=0)
    p_schedule.add_argument("--iterations-since-keep", type=int, default=0)
    p_schedule.add_argument("--fork-count", type=int, default=4)
    p_schedule.add_argument("--guided-fraction", type=float, default=0.5)
    p_schedule.set_defaults(func=cmd_schedule)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
