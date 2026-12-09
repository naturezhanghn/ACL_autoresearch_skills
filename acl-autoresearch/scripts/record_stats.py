#!/usr/bin/env python3
"""Record elapsed wall time, observed usage, stage outcomes and their artifacts."""

from __future__ import annotations

from contextlib import contextmanager
from importlib import metadata
import platform
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _compute_elapsed(started_at: str | None, now_iso: str) -> float:
    if not started_at:
        return 0.0
    try:
        t0 = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        t1 = datetime.fromisoformat(now_iso.replace("Z", "+00:00"))
        return round(max(0.0, (t1 - t0).total_seconds()), 3)
    except Exception:
        return 0.0


def load(path: Path) -> dict[str, Any]:
    if not path.exists():
        now = utc_now()
        return {
            "idea_id": path.stem.removesuffix("_stats"),
            "status": "running",
            "started_at": now,
            "updated_at": now,
            "finished_at": None,
            "elapsed_seconds": 0.0,
            "tokens": {
                "prompt": None,
                "completion": None,
                "total": None,
                "source": "unavailable",
                "estimated": False,
            },
            "stages": [],
            "gpu": {"devices": [], "peak_memory_mib": {}, "average_utilization_pct": {}},
            "artifacts": [],
            "blockers": [],
        }
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def add_unique(items: list[Any], values: list[Any]) -> None:
    existing = {json.dumps(item, sort_keys=True, ensure_ascii=False) for item in items}
    for value in values:
        marker = json.dumps(value, sort_keys=True, ensure_ascii=False)
        if marker not in existing:
            items.append(value)
            existing.add(marker)


def find_stats_file(idea_dir: Path) -> Path | None:
    idea_dir = idea_dir.expanduser().resolve()
    location = idea_dir / "logs" / "stats_location.json"
    if location.is_file():
        return (idea_dir / json.loads(location.read_text(encoding="utf-8"))["stats"]).resolve()
    name = idea_dir.name
    candidates = [
        idea_dir.parent / "_auto_research_stats" / f"{name}_stats.json",
        idea_dir / "logs" / "run_stats.json",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


@contextmanager
def stats_lock(path: Path):
    """Serialize the read/modify/replace and timeline append across local processes."""
    with path.with_suffix(".lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            if lock.tell() == 0:
                lock.write(b"0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def update_stats_file(
    stats_path: Path,
    *,
    phase: str = "",
    event: str = "",
    status: str | None = None,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    token_source: str = "unavailable",
    estimated: bool = False,
    elapsed_seconds: float | None = None,
    artifacts: list[str] | None = None,
    blockers: list[str] | None = None,
    finish: bool = False,
    gpu: dict | None = None,
    environment: dict | None = None,
) -> dict[str, Any]:
    stats_path = stats_path.expanduser().resolve()
    stats_path.parent.mkdir(parents=True, exist_ok=True)
    with stats_lock(stats_path):
        return update_locked(stats_path, phase, event, status, prompt_tokens, completion_tokens,
                             token_source, estimated, elapsed_seconds, artifacts, blockers, finish, gpu, environment)


def update_locked(stats_path, phase, event, status, prompt_tokens, completion_tokens,
                  token_source, estimated, elapsed_seconds, artifacts, blockers, finish, gpu, environment=None):
    stats = load(stats_path)
    now = utc_now()
    stats["updated_at"] = now

    if status:
        stats["status"] = status
    if elapsed_seconds is not None:
        stats["elapsed_seconds"] = round(float(elapsed_seconds), 3)
    else:
        stats["elapsed_seconds"] = _compute_elapsed(stats.get("started_at"), now)

    if prompt_tokens is not None or completion_tokens is not None:
        prompt = prompt_tokens or 0
        completion = completion_tokens or 0
        stats["tokens"]["prompt"] = (stats["tokens"].get("prompt") or 0) + prompt
        stats["tokens"]["completion"] = (stats["tokens"].get("completion") or 0) + completion
        stats["tokens"]["total"] = stats["tokens"]["prompt"] + stats["tokens"]["completion"]
        stats["tokens"]["source"] = token_source
        stats["tokens"]["estimated"] = bool(estimated)

    if phase or event or environment is not None:
        stats.setdefault("stages", []).append(
            {
                "timestamp": now,
                "phase": phase,
                "event": event,
                **({"environment": environment} if environment is not None else {}),
                "status": status or "running",
                "elapsed_seconds": stats["elapsed_seconds"],
            }
        )
    if artifacts:
        add_unique(stats.setdefault("artifacts", []), artifacts)
    if blockers:
        for blocker in blockers:
            add_unique(stats.setdefault("blockers", []), [{"timestamp": now, "text": blocker}])
    if gpu is not None:
        stats["gpu"] = gpu
    if finish:
        stats["finished_at"] = now
        stats["status"] = "complete"

    stats_path.parent.mkdir(parents=True, exist_ok=True)
    temp = stats_path.with_suffix(stats_path.suffix + ".tmp")
    temp.write_text(json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, stats_path)

    # Mirror concise timeline line beside *_stats.json if a timeline file exists
    timeline_path = stats_path.with_name(stats_path.name.replace("_stats.json", "_timeline.log"))
    if timeline_path != stats_path and timeline_path.parent.is_dir():
        with timeline_path.open("a", encoding="utf-8") as fh:
            fh.write(f"{now}\t{phase or '-'}\t{status or stats['status']}\t{event or '-'}\n")
    return stats


def auto_record_stage(
    idea_dir: Path,
    phase: str,
    event: str,
    status: str,
    artifact: str | None = None,
    finish: bool = False,
) -> Path | None:
    """Safely record a pipeline stage if a stats file exists (or create under logs/)."""
    stats_path = find_stats_file(idea_dir) or idea_dir / "logs" / "run_stats.json"
    update_stats_file(stats_path, phase=phase, event=event, status=status,
                      artifacts=[artifact] if artifact else None, finish=finish)
    return stats_path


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
    parser.add_argument("--dependency", action="append", default=[], metavar="DIST",
                        help="Record an installed Python distribution version in this event")
    parser.add_argument("--gpu-json", type=Path, help="JSON snapshot from gpu_status.py")
    parser.add_argument("--finish", action="store_true")
    args = parser.parse_args()

    environment = None
    if args.dependency:
        try:
            packages = {name: metadata.version(name) for name in args.dependency}
        except metadata.PackageNotFoundError as exc:
            parser.error(f"distribution not installed: {exc.name}")
        environment = {"python": platform.python_version(), "packages": packages}
    stats = update_stats_file(
        Path(args.stats),
        environment=environment,
        phase=args.phase,
        event=args.event,
        status=args.status,
        prompt_tokens=args.prompt_tokens,
        completion_tokens=args.completion_tokens,
        token_source=args.token_source,
        estimated=args.estimated,
        elapsed_seconds=args.elapsed_seconds,
        artifacts=args.artifact,
        blockers=args.blocker,
        finish=args.finish,
        gpu=json.loads(args.gpu_json.read_text(encoding="utf-8")) if args.gpu_json else None,
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
