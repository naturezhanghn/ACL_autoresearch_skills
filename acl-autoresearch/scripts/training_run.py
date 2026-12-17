#!/usr/bin/env python3
"""Run the registered local training schedule through a user-selected Python driver.

Only an explicit --driver passed on the command line is executed. The plan contains
data, never shell commands. The driver owns offline mode, update and memory limits
and the scientific validity of the experiment. This wrapper enforces order and
process timeouts and stops before another launch on any discrepancy.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from budget_guard import numeric, utc_now
from contract_lib import load_structured
import training_plan as tp

JOBS = Path("logs/training_jobs")
FROZEN = Path("logs/training_plan.json")
LEDGER = Path("logs/training_ledger.json")


def write_once(path, data):
    text = json.dumps(data, indent=2, allow_nan=False, sort_keys=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(text + "\n")


def schedule(frozen):
    plan, summary = frozen["plan"], tp.check_snapshot(frozen)
    settings = plan.get("execution")
    tp.require(settings is not None, "freeze a plan with execution settings for this runner")
    common = dict(plan_sha256=summary["plan_sha256"], driver_sha256=settings["driver_sha256"],
                  data_sha256=plan["data_sha256"], evaluator_sha256=plan["evaluator_sha256"])
    tasks = [dict(common, stage="pilot", timeout=settings["pilot_timeout_seconds"])]
    variants = {row["name"]: row for row in plan["ablations"]}
    for i, seed in enumerate(plan["seeds"]):
        arms = summary["arms"]
        j = i % len(arms)
        for arm in arms[j:] + arms[:j]:
            factors = dict(plan["candidate"]["factors"])
            if arm in variants:
                edit = variants[arm]
                factors[edit["factor"]] = edit["value"]
            tasks.append(dict(common, stage="fit", seed=seed, arm=arm, factors=factors,
                              recipe=plan["recipe"], timeout=plan["recipe"]["timeout_seconds"]))
    tasks.append(dict(common, stage="evaluation", timeout=settings["evaluation_timeout_seconds"],
                      arms=[plan["reference"], *summary["arms"]], seeds=plan["seeds"]))
    return [dict(row, job_id=f"job-{i:03d}") for i, row in enumerate(tasks)]


def job_dir(root, job):
    folder = root / JOBS / job["job_id"]
    tp.require(folder.resolve() == folder, "keep training jobs inside the resolved project root")
    return folder


def check_job(root, plan, job):
    folder = job_dir(root, job)
    tp.require((folder / "receipt.json").is_file(),
               f"{job['job_id']} lacks a completed receipt. Preserve partial work and reconcile before a new plan.")
    receipt = load_structured(folder / "receipt.json")
    tp.require(receipt["exit_code"] == 0 and receipt["job"] == job,
               f"failed or changed job {job['job_id']}. Include its costs before replanning.")
    seconds = numeric(receipt["seconds"], "seconds")
    tp.require(0 < seconds <= job["timeout"], "job exceeded timeout")
    path = folder / "trace.json"
    tp.require(path.is_file() and path.resolve() == path and tp.sha(path) == receipt["trace_sha256"],
               "changed or missing job trace")
    measured = load_structured(path)
    for key in job:
        if key != "timeout":
            tp.require(measured.get(key) == job[key], f"trace disagrees on {key}")
    peak = numeric(measured["peak_memory_mib"], "peak_memory_mib")
    tp.require(0 < peak <= plan["budget"]["max_peak_memory_mib"], "missing or excessive memory measurement")
    tp.require(type(measured["api_calls"]) is int and measured["api_calls"] == 0, "unexpected API usage")
    item = dict(trace=str(path.relative_to(root)), trace_sha256=receipt["trace_sha256"],
                wall_seconds=seconds, peak_memory_mib=peak)
    phase = job["stage"]
    if phase == "evaluation":
        outputs = ["predictions"]
        if "labels" in measured or "labels_sha256" in measured:
            outputs.append("labels")
        for key in outputs:
            name = measured[key]
            tp.require(isinstance(name, str) and not Path(name).is_absolute(), "expected a relative result path")
            source = (root / name).resolve()
            tp.require(source.is_relative_to(root) and source.is_file() and source.stat().st_size and
                       tp.sha(source) == tp.hash_field(measured, key + "_sha256"), f"{key} changed")
            item[key + "_sha256"] = measured[key + "_sha256"]
        if "output_fields" in measured:
            columns = measured["output_fields"]
            tp.require(set(columns) == set(job["arms"]) and all(isinstance(s, str) and s for s in columns.values())
                       and len(set(columns.values())) == len(columns), "give each arm a distinct prediction column")
            item["output_fields"] = columns
        return dict(item, arms=job["arms"], seeds=job["seeds"])
    settings = plan["recipe"]
    steps, tokens = (tp.positive(measured, key) for key in ("updates", "training_tokens"))
    tp.require(tokens <= steps * settings["effective_batch"] * settings["max_length"], "job token limit exceeded")
    item.update(updates=steps, training_tokens=tokens)
    if phase == "pilot":
        tp.require(steps <= plan["overhead"]["pilot_updates"], "pilot update limit exceeded")
        tp.require(measured["healthy"] is True and measured["reload_verified"] is True,
                   "failures in pilot or reload check")
        return dict(item, healthy=True, reload_verified=True)
    tp.require(steps == settings["updates"], "fit update count differs from plan")
    for key in ("input_order_sha256", "initial_state_sha256", "checkpoint_sha256"):
        item[key] = tp.hash_field(measured, key)
    return dict(item, seed=job["seed"], arm=job["arm"], factors=job["factors"], recipe=settings)


def verify_pairing(fits):
    paired = {}
    for fit in fits:
        signature = fit["input_order_sha256"], fit["initial_state_sha256"]
        tp.require(paired.setdefault(fit["seed"], signature) == signature,
                   "paired fits started from different states or used different input orders")


def recorded_ledger(root, frozen):
    root = root.resolve()
    tasks = schedule(frozen)
    plan = frozen["plan"]
    pilot, *fits, evaluation = [check_job(root, plan, task) for task in tasks]
    verify_pairing(fits)
    ancillary = pilot["wall_seconds"] + evaluation["wall_seconds"]
    return dict(plan_sha256=tasks[0]["plan_sha256"], data_sha256=plan["data_sha256"],
                evaluator_sha256=plan["evaluator_sha256"], reference=plan["reference"],
                pilot=pilot, fits=fits, evaluation=evaluation,
                overhead=dict(wall_seconds=ancillary, gpu_hours=ancillary * plan["recipe"]["gpus"] / 3600,
                              api_calls=0, peak_memory_mib=max(pilot["peak_memory_mib"], evaluation["peak_memory_mib"])))


def launch(root, driver, job):
    tp.require(tp.sha(driver) == job["driver_sha256"], "driver differs from the frozen SHA-256")
    folder = job_dir(root, job)
    # Exclusive creation serializes concurrent invocations and prevents silent retries.
    folder.mkdir(parents=True, exist_ok=False)
    request = folder / "request.json"
    trace = folder / "trace.json"
    write_once(request, job)
    start = time.monotonic()
    record = dict(started=utc_now(), job=job, exit_code=None)
    proc = None
    try:
        proc = subprocess.Popen([sys.executable, "-B", str(driver), "--request", str(request),
                                 "--trace", str(trace)], cwd=root, start_new_session=True)
        record["exit_code"] = proc.wait(timeout=job["timeout"])
    except subprocess.TimeoutExpired:
        record["exit_code"] = 124
    finally:
        if proc is not None and proc.poll() is None:
            if os.name == "posix":
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                proc.kill()
            proc.wait()
        record.update(seconds=time.monotonic() - start, finished=utc_now(),
                      trace_sha256=tp.sha(trace) if trace.is_file() and not trace.is_symlink() else None)
        write_once(folder / "receipt.json", record)


def run(root, stage, driver):
    root = root.resolve(strict=True)
    frozen = load_structured(root / FROZEN)
    tasks = schedule(frozen)
    plan = frozen["plan"]
    if stage == "schedule":
        return dict(verdict="PLANNED", summary=frozen["summary"], tasks=tasks)
    from verify_population import verify_if_registered
    population = verify_if_registered(root)
    tp.require(driver is not None, "supply the reviewed Python driver explicitly")
    driver = driver.resolve(strict=True)
    tp.require(driver.is_file() and driver.suffix == ".py", "expected a Python driver")
    devices = [x.strip() for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",")]
    tp.require(len(set(devices)) == len(devices) == plan["recipe"]["gpus"] and all(devices)
               and "-1" not in devices, "select exactly the registered number of GPUs in CUDA_VISIBLE_DEVICES")
    fits = []
    for task in tasks:
        if load_structured(root / FROZEN) != frozen:
            raise ValueError("training plan changed during execution")
        phase = task["stage"]
        if (stage == "pilot" and phase != stage) or (stage == "fit" and phase == "evaluation"):
            break
        if not job_dir(root, task).exists():
            tp.require(verify_if_registered(root) == population, "population changed during execution")
            tp.require(stage in (phase, "all"), f"first complete {phase}")
            launch(root, driver, task)
            tp.require(verify_if_registered(root) == population, "population changed during execution")
        item = check_job(root, plan, task)
        if phase == "fit":
            fits.append(item)
            verify_pairing(fits)
    if stage in ("all", "evaluation"):
        ledger = recorded_ledger(root, frozen)
        report = tp.audit(frozen, ledger, root)
        if (root / LEDGER).exists():
            tp.require(load_structured(root / LEDGER) == ledger, "do not overwrite a different ledger")
        else:
            write_once(root / LEDGER, ledger)
        return report
    return dict(verdict="COMPLETED", through=stage, fits=len(fits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--stage", choices=["schedule", "pilot", "fit", "evaluation", "all"], default="schedule")
    parser.add_argument("--driver", type=Path, help="explicit trusted Python file, run with the current interpreter")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.root, args.stage, args.driver), indent=2, allow_nan=False))
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError, KeyError, ArithmeticError) as exc:
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps(dict(verdict="BLOCKED", reason=reason)), file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
