#!/usr/bin/env python3
"""Collect a portable snapshot of NVIDIA GPU and compute-process state."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone


GPU_FIELDS = [
    "index",
    "uuid",
    "name",
    "memory.total",
    "memory.used",
    "memory.free",
    "utilization.gpu",
    "utilization.memory",
]


def run(command: list[str]) -> str:
    completed = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    return completed.stdout.strip()


def parse_gpu_rows(raw: str) -> list[dict]:
    devices: list[dict] = []
    for line in raw.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != len(GPU_FIELDS):
            continue
        record = dict(zip(GPU_FIELDS, parts))
        devices.append(
            {
                "index": int(record["index"]),
                "uuid": record["uuid"],
                "name": record["name"],
                "memory_total_mib": int(record["memory.total"]),
                "memory_used_mib": int(record["memory.used"]),
                "memory_free_mib": int(record["memory.free"]),
                "utilization_gpu_pct": int(record["utilization.gpu"]),
                "utilization_memory_pct": int(record["utilization.memory"]),
            }
        )
    return devices


def parse_processes(raw: str) -> list[dict]:
    processes: list[dict] = []
    for line in raw.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) != 4:
            continue
        gpu_uuid, pid, process_name, used_memory = parts
        try:
            pid_value: int | None = int(pid)
            used_memory_value: int | None = int(used_memory)
        except ValueError:
            pid_value = None
            used_memory_value = None
        processes.append(
            {
                "gpu_uuid": gpu_uuid,
                "pid": pid_value,
                "process_name": process_name,
                "used_memory_mib": used_memory_value,
            }
        )
    return processes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["json", "text"], default="json")
    parser.add_argument("--output", help="Optional output path; stdout otherwise")
    args = parser.parse_args()

    if shutil.which("nvidia-smi") is None:
        snapshot = {"captured_at": datetime.now(timezone.utc).isoformat(),
                    "compute_mode": "cpu_only", "gpus": [], "compute_processes": [],
                    "reason": "nvidia-smi unavailable"}
        result = json.dumps(snapshot) if args.format == "json" else snapshot["reason"]
        if args.output:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(result + "\n")
        else:
            print(result)
        return 0

    query = ",".join(GPU_FIELDS)
    try:
        gpu_raw = run(
            [
                "nvidia-smi",
                f"--query-gpu={query}",
                "--format=csv,noheader,nounits",
            ]
        )
        process_raw = run(
            [
                "nvidia-smi",
                "--query-compute-apps=gpu_uuid,pid,process_name,used_memory",
                "--format=csv,noheader,nounits",
            ]
        )
    except subprocess.CalledProcessError as exc:
        print(exc.stderr or str(exc), file=sys.stderr)
        return 2

    snapshot = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "compute_mode": "gpu" if gpu_raw.strip() else "cpu_only",
        "gpus": parse_gpu_rows(gpu_raw),
        "compute_processes": parse_processes(process_raw),
    }

    if args.format == "json":
        rendered = json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"
    else:
        lines = []
        for gpu in snapshot["gpus"]:
            lines.append(
                "GPU {index} {name}: {used}/{total} MiB, free={free} MiB, "
                "SMs={gpu_util}%, memory={mem_util}%".format(
                    index=gpu["index"],
                    name=gpu["name"],
                    used=gpu["memory_used_mib"],
                    total=gpu["memory_total_mib"],
                    free=gpu["memory_free_mib"],
                    gpu_util=gpu["utilization_gpu_pct"],
                    mem_util=gpu["utilization_memory_pct"],
                )
            )
        for proc in snapshot["compute_processes"]:
            lines.append(
                "process pid={pid} name={name} used={used} MiB gpu={gpu}".format(
                    pid=proc["pid"],
                    name=proc["process_name"],
                    used=proc["used_memory_mib"],
                    gpu=proc["gpu_uuid"],
                )
            )
        rendered = "\n".join(lines) + "\n"

    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(rendered)
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
