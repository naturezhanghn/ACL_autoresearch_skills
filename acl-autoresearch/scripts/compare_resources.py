#!/usr/bin/env python3
"""Compare declared information and work by intervention, with study-wide caps."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from budget_guard import numeric


def unique(pairs):
    data = {}
    for k, v in pairs:
        if not isinstance(k, str) or k in data:
            raise ValueError("duplicate or non-string key")
        data[k] = v
    return data


def load(path, raw):
    if path.suffix.lower() == ".json":
        return json.loads(raw, object_pairs_hook=unique)
    if path.suffix.lower() not in {".yml", ".yaml"}:
        raise ValueError("use JSON or YAML")
    try:
        import yaml
    except ImportError as e:
        raise ValueError("use JSON or install PyYAML") from e

    class Strict(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            return unique(self.construct_pairs(node, deep=deep))

    try:
        return yaml.load(raw, Loader=Strict)
    except yaml.YAMLError as e:
        raise ValueError("invalid YAML") from e


# Counts are totals over all jobs and seeds in an arm. A pool denotes a disjoint
# set of labeled units, named once even if it is reused in several roles.
ROLES = ("train", "validation", "screening")
BASE = {"tuning_trials", "manual_examples", "expert_minutes", "updates", "training_slots",
        "rollouts", "evaluation_cases", "prep_gpu_seconds", "fit_gpu_seconds", "eval_gpu_seconds"}
EXTRA = {"api_calls", "input_tokens", "output_tokens", "cost_usd", "cpu_seconds",
         "supervised_tokens", "nonpad_tokens", "weak_examples", "unlabeled_examples"}
GPU = ("prep_gpu_seconds", "fit_gpu_seconds", "eval_gpu_seconds")
TOTAL = "gpu_seconds"
INFO = {"pools", "unique_labels", *ROLES}
REQUIRED = {"candidate", "label_pools", "arms", "comparisons", "limits", "common", "shared"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def mapping(data, where, keys=None):
    require(isinstance(data, dict) and all(isinstance(k, str) for k in data), f"invalid {where}")
    if keys is not None:
        require(set(data) == set(keys), f"missing or unexpected fields in {where}")
    return data


def count(value, key):
    v = numeric(value, key)
    if not key.endswith(("_seconds", "_minutes")) and key != "cost_usd":
        require(type(value) is int, f"expected integer {key}")
        return value
    require(round(v, 6) == v, f"round {key} to at most six decimals")
    return v


def alias(name):
    require(isinstance(name, str) and re.fullmatch("[a-zA-Z][a-zA-Z0-9_.-]{0,79}", name), "use public aliases")
    return name


def resources(cost, keys):
    mapping(cost, "resource totals", keys)
    result = {k: count(cost[k], k) for k in sorted(keys)}
    result[TOTAL] = numeric(round(sum(result[k] for k in GPU), 6), TOTAL)
    return result


def analyze(spec):
    mapping(spec, "top level", REQUIRED)
    pools = {alias(k): count(v, "pool size") for k, v in mapping(spec["label_pools"], "label pools").items()}
    require(all(pools.values()), "pool sizes must be positive")
    common = mapping(spec["common"], "common costs")
    keys = set(common)
    require(BASE <= keys <= BASE | EXTRA, "declare all base costs and only supported extras")
    resources(common, keys)
    shared = mapping(spec["shared"], "shared costs")
    require(set(shared) <= keys, "undeclared shared cost")
    shared = resources({k: shared.get(k, 0) for k in keys}, keys)
    arms = {}
    used = set()
    for name, arm in mapping(spec["arms"], "arms").items():
        alias(name)
        mapping(arm, "arm", {*ROLES, "costs"})
        row = resources({**common, **mapping(arm["costs"], "arm costs")}, keys)
        access = set()
        for role in ROLES:
            refs = arm[role]
            require(isinstance(refs, list) and all(isinstance(k, str) and k in pools for k in refs)
                    and len(set(refs)) == len(refs), f"{name} has an unknown or repeated {role} pool")
            row[role] = sorted(refs)
            access.update(refs)
        row["pools"] = sorted(access)
        row["unique_labels"] = sum(pools[k] for k in access)
        used.update(access)
        arms[name] = row
    candidate = alias(spec["candidate"])
    require(candidate in arms and len(arms) >= 2, "candidate and comparator required")
    require(used == set(pools), "unallocated label pool")
    right = set(arms) - {candidate}
    errors, contrasts = [], {}
    mapping(spec["comparisons"], "comparisons", right)
    for name in sorted(right):
        comp = mapping(spec["comparisons"][name], "comparison", {"purpose", "match"})
        require(isinstance(comp["purpose"], str) and comp["purpose"].strip(), "describe the alternative explanation")
        match = comp["match"]
        fields = keys | INFO | {TOTAL}
        require(isinstance(match, list) and all(isinstance(k, str) and k in fields for k in match)
                and len(set(match)) == len(match), "unknown or repeated matching dimension")
        a, b = arms[candidate], arms[name]
        changes = {k: [a[k], b[k]] for k in sorted(fields) if a[k] != b[k]}
        conflicts = sorted(set(match) & set(changes))
        for key in conflicts:
            errors.append(f"{candidate} vs {name} differ on required field {key}")
        contrasts[name] = dict(match=match, differences=changes, violations=conflicts)
    totals = {k: count(round(shared[k] + sum(r[k] for r in arms.values()), 6), k) for k in sorted(shared)}
    totals["unique_labels"] = sum(pools.values())
    limits = mapping(spec["limits"], "limits")
    require(limits and set(limits) <= set(totals), "declare supported study limits")
    for k, value in limits.items():
        if totals[k] > count(value, k):
            errors.append(f"study exceeds {k} limit")
    return dict(verdict="BLOCKED" if errors else "PASS", candidate=candidate, arms=arms,
                contrasts=contrasts, shared=shared, totals=totals, limits=limits, errors=errors)


def check(plan, observed=None):
    result = analyze(plan)
    if observed is None:
        return result
    require(not result["errors"], "repair the plan before auditing it")
    # Observations are explicit totals. Never fill a missing charge from the plan.
    keys = set(plan["common"])
    mapping(observed, "observations", {"arms", "shared"})
    mapping(observed["arms"], "observed arms", plan["arms"])
    current = dict(plan, shared=mapping(observed["shared"], "observed shared", keys), arms={})
    for name, costs in observed["arms"].items():
        current["arms"][name] = dict(plan["arms"][name], costs=mapping(costs, "observed costs", keys))
    measured = analyze(current)
    for name, before, after in [("shared", result["shared"], measured["shared"])] + [
            (n, result["arms"][n], measured["arms"][n]) for n in sorted(result["arms"])]:
        for k in sorted(keys):
            if after[k] > before[k]:
                measured["errors"].append(f"{name} exceeds reserved {k}")
    if measured["errors"]:
        measured["verdict"] = "BLOCKED"
    return measured


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--observed", type=Path)
    p.add_argument("--expected-sha256", help="pin the exact plan file, required with --observed")
    args = p.parse_args()
    try:
        raw = args.plan.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        require(not args.observed or args.expected_sha256, "pin the registered plan when auditing")
        if args.expected_sha256 is not None:
            require(args.expected_sha256 == digest, "plan hash changed")
        spec = load(args.plan, raw)
        actual = None
        if args.observed:
            observed = args.observed.read_bytes()
            actual = mapping(load(args.observed, observed), "observations")
        report = check(spec, actual)
        if args.observed:
            report["observed_sha256"] = hashlib.sha256(observed).hexdigest()
        report.update(plan_sha256=digest, phase="reported_costs" if args.observed else "plan")
    except (OSError, ValueError, RuntimeError, TypeError, OverflowError) as exc:
        # Parser exceptions can contain source data, file names or paths.
        reason = str(exc) if type(exc) is ValueError and not isinstance(exc, UnicodeError) else "invalid input"
        report = {"verdict": "BLOCKED", "errors": [reason]}
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    return 0 if report["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
