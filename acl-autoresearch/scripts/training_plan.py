#!/usr/bin/env python3
"""Freeze and audit a fixed-update training comparison across paired seeds.

The project can use its own runner or the optional local training_run.py driver.
Audit compares reported measurements, pairing and trace hashes. Inspect the training code separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from budget_guard import check_budget, numeric, utc_now
from contract_lib import load_structured, SECRET_RE
from research_design import meaningful


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(block)
    return hasher.hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def hash_field(obj, key):
    value = obj.get(key)
    require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) and value != "0" * 64,
            f"give a SHA-256 for {key}")
    return value


def positive(obj, name):
    value = obj[name]
    require(type(value) is int and value > 0, f"{name} must be a positive integer")
    return value


def fields(obj, names):
    require(isinstance(obj, dict), "expected an object")
    for name in names.split():
        require(meaningful(obj.get(name)), f"specify {name}")


def within(budget, usage):
    report = check_budget(budget, usage)
    over = [row["metric"] for row in report["rows"] if row["status"] == "blocked"]
    require(not over, "insufficient or missing budget for " + ", ".join(over))
    return report


def validate(plan):
    """One fitted treatment and one or more matched, single-factor removals."""
    fields(plan, "question metric direction framework framework_revision base_revision split "
                 "independent_unit reference comparison decision_if_refuted stop_if")
    text = json.dumps(plan, sort_keys=True, allow_nan=False)
    require(not SECRET_RE.search(text) and "://" not in text, "keep endpoints and credentials outside the plan")
    require(plan["direction"] in ("higher_is_better", "lower_is_better"), "give the metric direction")
    for key in ("data_sha256", "evaluator_sha256"):
        hash_field(plan, key)
    seeds = plan["seeds"]
    require(isinstance(seeds, list) and seeds and all(type(s) is int and s >= 0 for s in seeds)
            and len(set(seeds)) == len(seeds), "supply distinct nonnegative integer seeds")
    recipe = plan["recipe"]
    steps, batch, length, devices, seconds = [
        positive(recipe, k) for k in ("updates", "effective_batch", "max_length", "gpus", "timeout_seconds")]
    fields(recipe, "optimizer precision")
    candidate = plan["candidate"]
    fields(candidate, "name")
    factors = candidate["factors"]
    require(isinstance(factors, dict) and factors, "declare removable factors on the candidate")
    altered = set()
    names = [candidate["name"]]
    require(isinstance(plan["ablations"], list) and plan["ablations"], "supply a matched ablation")
    for item in plan["ablations"]:
        fields(item, "name factor tests")
        require(set(item) == {"name", "factor", "value", "tests"}, "ablation may change only one registered factor")
        factor = item["factor"]
        require(factor in factors and item["value"] != factors[factor], "ablation must change a candidate factor")
        change = digest([factor, item["value"]])
        require(change not in altered, "duplicate ablation under a different name")
        altered.add(change)
        names.append(item["name"])
    require(len(set(names + [plan["reference"]])) == len(names) + 1, "give each arm a distinct name")
    count = len(seeds) * len(names)
    budget = plan["budget"]
    keys = {"gpu_hours", "wall_seconds", "optimizer_steps", "training_tokens", "peak_memory_mib", "api_calls"}
    require(all(budget.get("max_" + k) is not None for k in keys),
            "declare GPU, time, update, token, memory and API limits")
    require(budget["max_peak_memory_mib"] > 0, "set a per-device memory cap")
    # Reserve time for smoke tests, reload, the unmodified reference, evaluation and failed attempts.
    reserve = plan["overhead"]
    extra_gpu = numeric(reserve["gpu_hours"], "overhead.gpu_hours")
    extra_time = numeric(reserve["wall_seconds"], "overhead.wall_seconds")
    require(extra_time > 0 and extra_gpu > 0, "reserve time for the pilot and evaluation")
    # External ledgers can keep the pilot separate. Managed runs include it in the total limits.
    pilot = positive(reserve, "pilot_updates")
    usage = dict(optimizer_steps=count*steps, training_tokens=count*steps*batch*length,
                 wall_seconds=count*seconds + extra_time, gpu_hours=count*seconds*devices/3600 + extra_gpu,
                 peak_memory_mib=budget["max_peak_memory_mib"], api_calls=numeric(reserve["api_calls"], "api_calls"))
    require(extra_gpu >= extra_time * devices / 3600 or "execution" not in plan,
            "reserve the allocated GPU count throughout pilot and evaluation")
    if "execution" in plan:
        settings = plan["execution"]
        require(isinstance(settings, dict) and set(settings) == {
            "driver_sha256", "pilot_timeout_seconds", "evaluation_timeout_seconds"
        }, "execution requires a driver hash and two timeouts")
        hash_field(settings, "driver_sha256")
        timeouts = sum(positive(settings, name) for name in ("pilot_timeout_seconds", "evaluation_timeout_seconds"))
        require(timeouts <= extra_time, "pilot and evaluation timeouts exceed the overhead reserve")
        require(budget["max_api_calls"] == 0, "the local driver is for offline training only")
        usage["optimizer_steps"] += pilot
        usage["training_tokens"] += pilot * batch * length
    if "mapping_study" in plan:
        from mapping_report import validate_mapping
        validate_mapping(plan)
    within(budget, usage)
    return dict(arms=names, reference=plan["reference"], fits=count, pilot_updates=pilot, upper_bounds=usage,
                plan_sha256=digest(plan), seed_note="One fixed seed only" if len(seeds) == 1 else "Report every seed")


def snapshot(plan, path):
    summary = validate(plan)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(dict(frozen_at=utc_now(), plan=plan, summary=summary), handle, indent=2, allow_nan=False)
        handle.write("\n")
    return summary


def bind_inputs(plan, inspection):
    """Fill only explicit placeholders. A new inspection may never silently change a prior pin."""
    execution = plan["execution"]
    for field in ("data_sha256", "base_revision", "evaluator_sha256", "driver_sha256"):
        target = execution if field == "driver_sha256" else plan
        value = hash_field(inspection, field)
        require(target[field] in ("0" * 64, value), f"inspection differs from {field}")
        target[field] = value
    versions = inspection["versions"]
    require(isinstance(versions, dict) and versions and all(meaningful(v) for v in versions.values())
            and plan.get("versions", {}) in ({}, versions), "check installed framework versions")
    plan["versions"] = versions
    if plan.get("framework_revision") == "inspect":
        plan["framework_revision"] = versions["trl"]
    return plan


def check_trace(root, record):
    value = record.get("trace")
    require(meaningful(value) and not Path(value).is_absolute(), "trace must be project-relative")
    path = (root / value).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file() and path.stat().st_size > 0 and
            sha(path) == hash_field(record, "trace_sha256"), "missing or changed trace")
    return path


def check_snapshot(frozen):
    plan = frozen["plan"]
    summary = validate(plan)
    require(frozen.get("summary") == summary, "plan changed after registration")
    return summary


def audit(frozen, ledger, root):
    plan = frozen["plan"]
    summary = check_snapshot(frozen)
    if "execution" in plan:
        from training_run import recorded_ledger
        require(ledger == recorded_ledger(root, frozen), "ledger differs from the recorded jobs")
    require(ledger.get("plan_sha256") == summary["plan_sha256"], "ledger belongs to a different plan")
    for key in ("data_sha256", "evaluator_sha256"):
        require(hash_field(ledger, key) == plan[key], "input or evaluator differs from the plan")
    recipe = plan["recipe"]
    pilot = ledger["pilot"]
    require(pilot.get("healthy") is True and pilot.get("reload_verified") is True, "rerun the pilot and verify reload")
    require(positive(pilot, "updates") <= summary["pilot_updates"], "pilot exceeded update limit")
    pilot_trace = check_trace(root, pilot)
    require(ledger.get("reference") == plan["reference"], "the named reference must be evaluated")
    evaluation = ledger["evaluation"]
    evaluated = check_trace(root, evaluation)
    require(evaluated != pilot_trace, "provide separate pilot and evaluation traces")
    require(evaluation.get("arms") == [plan["reference"], *summary["arms"]]
            and evaluation.get("seeds") == plan["seeds"], "evaluate the reference and every planned fit")
    hash_field(evaluation, "predictions_sha256")
    expected = {(arm, seed) for arm in summary["arms"] for seed in plan["seeds"]}
    require(isinstance(ledger["fits"], list), "fits must be a list")
    seen, traces, controls = set(), {pilot_trace, evaluated}, {}
    variant = {a["name"]: a for a in plan["ablations"]}
    usage = {k: 0 for k in summary["upper_bounds"]}
    if "execution" in plan:
        usage["optimizer_steps"] = pilot["updates"]
        usage["training_tokens"] = positive(pilot, "training_tokens")
        require(usage["training_tokens"] <= pilot["updates"] * recipe["effective_batch"] * recipe["max_length"],
                "pilot input budget exceeded")
    for trial in ledger["fits"]:
        arm, seed = trial["arm"], trial["seed"]
        key = (arm, seed)
        require(type(seed) is int and key in expected and key not in seen, "unexpected or repeated arm/seed")
        seen.add(key)
        trace = check_trace(root, trial)
        require(trace not in traces, "each fit needs its own measured trace")
        traces.add(trace)
        require(trial.get("recipe") == recipe, "the fixed training recipe changed")
        settings = dict(plan["candidate"]["factors"])
        if arm in variant:
            change = variant[arm]
            settings[change["factor"]] = change["value"]
        require(trial.get("factors") == settings, "ablation differs from the planned intervention")
        pairing = tuple(hash_field(trial, k) for k in ("input_order_sha256", "initial_state_sha256"))
        require(controls.setdefault(seed, pairing) == pairing, "initialization or example order differs within seed")
        hash_field(trial, "checkpoint_sha256")
        updates = positive(trial, "updates")
        require(updates == recipe["updates"], "update count differs from plan")
        tokens = positive(trial, "training_tokens")
        require(tokens <= updates * recipe["effective_batch"] * recipe["max_length"], "input budget exceeded")
        sec = numeric(trial["wall_seconds"], "wall_seconds")
        require(0 < sec <= recipe["timeout_seconds"], "fit duration exceeds time limit or is zero")
        memory = numeric(trial["peak_memory_mib"], "peak_memory_mib")
        require(memory > 0, "missing peak memory measurement")
        usage["optimizer_steps"] += updates
        usage["training_tokens"] += tokens
        usage["wall_seconds"] += sec
        usage["gpu_hours"] += recipe["gpus"] * sec / 3600
        usage["peak_memory_mib"] = max(usage["peak_memory_mib"], memory)
    require(seen == expected, "incomplete seed or missing comparison")
    # Charge all ancillary work, including failures, to the same overall caps.
    extra = ledger["overhead"]
    for name in ("wall_seconds", "gpu_hours", "api_calls", "peak_memory_mib"):
        measured = numeric(extra[name], name)
        require(measured > 0 or name == "api_calls", "include pilot and evaluation resource usage")
        usage[name] = max(usage[name], measured) if name == "peak_memory_mib" else usage[name] + measured
    require(usage["api_calls"] <= plan["overhead"]["api_calls"], "unplanned API usage")
    report = within(plan["budget"], usage)
    return dict(verdict="PASS", summary=summary, usage=usage, budget_status=report["verdict"],
                ledger_sha256=digest(ledger), note="Review the traces, comparator quality and measured effects separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="command", required=True)
    freeze = cmd.add_parser("freeze", help="check planned upper bounds and create a new snapshot")
    freeze.add_argument("--spec", required=True, type=Path)
    freeze.add_argument("--out", required=True, type=Path)
    freeze.add_argument("--inputs", type=Path, help="bind placeholders using trl_binary.py --inspect output")
    check = cmd.add_parser("audit", help="compare measured runs and trace hashes against a snapshot")
    check.add_argument("--frozen", type=Path, required=True)
    check.add_argument("--ledger", type=Path, required=True)
    check.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            plan = load_structured(args.spec)
            if args.inputs:
                plan = bind_inputs(plan, load_structured(args.inputs))
            result = dict(verdict="PLANNED", **snapshot(plan, args.out))
        else:
            result = audit(load_structured(args.frozen), load_structured(args.ledger), args.root)
    except (KeyError, ValueError, AttributeError, OSError, RuntimeError, TypeError, ArithmeticError) as exc:
        message = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps({"verdict": "BLOCKED", "reason": message}), file=sys.stderr)
        return 3
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
