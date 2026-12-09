#!/usr/bin/env python3
"""Plan a full-utilization multi-GPU launch that coexists with neighbor jobs.

Reads a gpu_status.py snapshot (or captures one live), classifies each co-resident
process, and emits a per-GPU memory fraction + visibility + launch topology.

Key policy: a *yielding* neighbor (e.g. gpu_busy.py, which releases its CUDA context
when it detects another GPU process) is NOT a fixed occupant. Against a yielding
neighbor we plan near-full capacity and let it back off; against a fixed occupant we
coexist with a reserve. This script never launches or terminates anything; it only
produces a plan and a ready-to-run command for the agent to execute.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


YIELDING_HINTS = ("gpu_busy",)


def load_snapshot(args) -> dict:
    if args.snapshot:
        with Path(args.snapshot).expanduser().resolve().open(encoding="utf-8") as handle:
            return json.load(handle)
    script = Path(__file__).resolve().parent / "gpu_status.py"
    completed = subprocess.run(
        [sys.executable, str(script), "--format", "json"],
        check=True, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return json.loads(completed.stdout)


def is_yielding(proc: dict, assume_yield: bool) -> bool:
    if assume_yield:
        return True
    name = (proc.get("process_name") or "").lower()
    return any(hint in name for hint in YIELDING_HINTS)


def plan_device(gpu: dict, procs: list[dict], uuid_map: dict, args) -> dict:
    total = gpu["memory_total_mib"]
    used = gpu["memory_used_mib"]
    free = gpu["memory_free_mib"]
    mapped = bool(gpu.get("uuid")) and bool(uuid_map)
    if mapped:
        external = [
            p for p in procs
            if uuid_map.get(p.get("gpu_uuid")) == gpu["index"]
        ]
    else:
        external = list(procs)
    yielding = any(is_yielding(p, args.assume_yield) for p in external)
    has_external = bool(external)

    if not has_external:
        mode = "exclusive"
        usable = free - args.reserve_mib
    elif args.neighbor_policy == "full_if_yields" or args.assume_yield:
        mode = "full_if_yields"
        usable = free - args.reserve_mib
    elif args.neighbor_policy == "auto" and yielding and all(is_yielding(p, False) for p in external):
        # Neighbor releases on detecting our process; plan near-full and verify via telemetry.
        mode = "full_if_yields"
        usable = total - args.reserve_mib
    else:
        mode = "co_reside_fixed"
        usable = max(0, free - args.reserve_mib)

    usable = max(0, usable)
    fraction = round(min(0.98, usable / total), 3) if total else 0.0
    return {
        "index": gpu["index"],
        "name": gpu["name"],
        "memory_total_mib": total,
        "memory_used_mib": used,
        "memory_free_mib": free,
        "external_processes": external,
        "neighbor_yielding": yielding,
        "process_attribution": "uuid" if mapped else "global_fallback",
        "mode": mode,
        "usable_mib": usable,
        "per_process_memory_fraction": fraction,
        "current_utilization_pct": gpu.get("utilization_gpu_pct"),
    }


def build_launch(plans: list[dict], args) -> dict:
    devices = [p["index"] for p in plans]
    visibility = ",".join(str(d) for d in devices)
    n = len(devices)
    if args.entrypoint:
        if n > 1 and args.topology in ("auto", "ddp"):
            command = (
                f"CUDA_VISIBLE_DEVICES={visibility} "
                f"PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True "
                f"torchrun --nproc_per_node={n} {args.entrypoint}"
            )
            topology = "ddp"
        else:
            command = (
                f"CUDA_VISIBLE_DEVICES={visibility} "
                f"PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True "
                f"python {args.entrypoint}"
            )
            topology = "single"
    else:
        command = None
        topology = "ddp" if n > 1 else "single"
    return {
        "cuda_visible_devices": visibility,
        "gpu_count": n,
        "topology": topology,
        "env": {"PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"},
        "suggested_command": command,
        "target_utilization_pct": args.target_util,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", help="gpu_status.py JSON snapshot; captured live if omitted")
    parser.add_argument("--devices", help="comma-separated GPU indices to use; default all visible")
    parser.add_argument("--reserve-mib", type=int, default=2048)
    parser.add_argument("--target-util", type=int, default=85)
    parser.add_argument("--neighbor-policy", choices=["auto", "co_reside", "full_if_yields"], default="auto")
    parser.add_argument("--assume-yield", action="store_true", help="treat all neighbors as yielding")
    parser.add_argument("--entrypoint", help="training/eval entrypoint to build a launch command for")
    parser.add_argument("--topology", choices=["auto", "ddp", "single"], default="auto")
    parser.add_argument("--output", help="write plan JSON here; stdout otherwise")
    args = parser.parse_args()

    try:
        snap = load_snapshot(args)
    except (subprocess.CalledProcessError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"cannot obtain GPU snapshot: {exc}", file=sys.stderr)
        return 2

    gpus = snap.get("gpus", [])
    procs = snap.get("compute_processes", [])
    if args.devices:
        wanted = {int(x) for x in args.devices.split(",") if x.strip() != ""}
        gpus = [g for g in gpus if g["index"] in wanted]
    if not gpus and not args.devices and snap.get("compute_mode") == "cpu_only":
        rendered = json.dumps({"compute_mode": "cpu_only", "devices": [], "launch": None}) + "\n"
        if args.output:
            Path(args.output).write_text(rendered, encoding="utf-8")
        else:
            print(rendered, end="")
        return 0
    if not gpus:
        print("no matching GPUs in snapshot", file=sys.stderr)
        return 2

    uuid_map = {g["uuid"]: g["index"] for g in gpus if g.get("uuid")}
    plans = [plan_device(g, procs, uuid_map, args) for g in gpus]
    launch = build_launch(plans, args)
    plan = {
        "compute_mode": "gpu",
        "captured_at": snap.get("captured_at"),
        "devices": plans,
        "launch": launch,
        "safety": [
            "never terminate or restart an external job",
            "for full_if_yields, verify via telemetry that the neighbor released before scaling up",
            "on OOM reduce only our allocation (fraction/batch/seq-len) and restart our process",
            "if a fixed neighbor leaves too little memory, shrink model/shard/offload before declaring GPU unavailable",
        ],
    }
    rendered = json.dumps(plan, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).expanduser().resolve().write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
