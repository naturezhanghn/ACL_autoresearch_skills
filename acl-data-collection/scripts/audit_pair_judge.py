#!/usr/bin/env python3
"""Audit a model's paired preferences using order swaps, known comparisons and identical outputs.

Pass an already frozen plan and complete local logs. Only aggregates and file hashes are exported.
This tool never sends requests. It cannot verify that a judge saw the stated prompts.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON field")
    return data


def read(file):
    return [json.loads(line, object_pairs_hook=unique) for line in file.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def canonical(choice, swap):
    require(choice in ("A", "B", "tie", "invalid"), "use A, B, tie or invalid")
    if swap and choice in ("A", "B"):
        return "B" if choice == "A" else "A"
    return choice


def audit(plan, pairs, observations):
    rule = plan["rule"]
    definitions = {
        "preference": ("preference_n", "preference_min_both"),
        "identical": ("tie_n", "tie_min_both"),
        "test": ("test_n", "stable_min"),
    }
    for count, cutoff in definitions.values():
        require(type(rule[count]) is int and type(rule[cutoff]) is int and 0 < rule[cutoff] <= rule[count],
                "give nonzero integer counts and decision limits before eliciting judgments")
    by_id = {}
    for row in pairs:
        key = row["pair_id"]
        require(type(key) is str and key.strip() and key not in by_id, "missing or duplicate pair")
        kind = row["kind"]
        require(kind in definitions, "invalid sample category")
        if kind == "preference":
            require(row["expected"] in ("A", "B"), "preference controls need a known direction")
        else:
            require("expected" not in row, "hide outcome labels on study and identical pairs")
        both = [row[v] for v in ("first_sha256", "second_sha256")]
        require(all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v) for v in both),
                "record the SHA-256 of each answer")
        if kind != "test":
            require((both[0] == both[1]) == (kind == "identical"), "wrong type of known control")
        by_id[key] = row
    observed = {}
    judges = set()
    for row in observations:
        judge, key, swap = row["judge"], row["pair_id"], row["swapped"]
        require(type(judge) is str and judge.strip() and type(swap) is bool and key in by_id, "unknown judge or pair")
        judges.add(judge)
        pair = by_id[key]
        require((key, swap) not in observed, "duplicate order. Retain a single prespecified evaluation")
        before = (pair["first_sha256"], pair["second_sha256"])
        displayed = (row["first_sha256"], row["second_sha256"])
        require(displayed == (before[::-1] if swap else before), "recorded order or answer hash differs")
        observed[key, swap] = canonical(row["choice"], swap)
    require(len(judges) == 1 and len(observed) == 2 * len(pairs), "one judge and both orders per pair required")
    passed = Counter()
    choices = Counter()
    counts = Counter()
    invalid = Counter()
    for key, row in by_id.items():
        kind = row["kind"]
        counts[kind] += 1
        a, b = observed[key, False], observed[key, True]
        if "invalid" in (a, b):
            invalid[kind] += 1
            if kind == "test":
                choices["invalid"] += 1
            continue
        if kind == "test":
            choices[a if a == b else "unstable"] += 1
            passed[kind] += a == b
        else:
            passed[kind] += a == b == row.get("expected", "tie")
    report = {}
    for kind, (total, threshold) in definitions.items():
        require(counts[kind] == rule[total], f"{kind}: planned and observed sample sizes differ")
        report[kind] = dict(n=counts[kind], invalid=invalid[kind], satisfied=passed[kind],
                            required=rule[threshold], met=passed[kind] >= rule[threshold])
    usable = all(t["met"] for t in report.values())
    return dict(judge=next(iter(judges)), checks=report, eligible_for_exploratory_use=usable,
                observed_counts={k: choices[k] for k in ("A", "B", "tie", "unstable", "invalid")},
                note="Model-only measurement. Preserve unstable and invalid pairs. Check control difficulty, "
                     "prompt logs, answer length, dependence and independent human ratings separately.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("plan", "pairs", "observations", "out"):
        p.add_argument("--" + field, type=Path, required=True)
    args = p.parse_args()
    try:
        inputs = {k: sha(getattr(args, k)) for k in ("plan", "pairs", "observations")}
        plan = json.loads(args.plan.read_text(encoding="utf-8"), object_pairs_hook=unique)
        result = audit(plan, read(args.pairs), read(args.observations))
        require(all(sha(getattr(args, k)) == v for k, v in inputs.items()), "input changed during audit")
        result["sha256"] = inputs
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
        print(json.dumps(result))
        return 0 if result["eligible_for_exploratory_use"] else 3
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
