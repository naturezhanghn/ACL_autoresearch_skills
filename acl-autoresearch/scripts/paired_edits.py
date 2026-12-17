#!/usr/bin/env python3
"""Check a one-slot intervention against the actual scoring rule.

Keeps the construction labels, realized coverage and response effects separate.
Use references/paired-edits.md for the required independent roster and scoring audit.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from shared_outcomes import fields, label, require, unique

STATES = ("00", "01", "10", "11")


def bit_vector(seq, n):
    require(type(seq) is list and len(seq) == n and all(type(x) is int and x in (0,1) for x in seq),
            f"expected {n} ordered integer bits")
    return seq


def names(seq):
    require(type(seq) is list and seq and len(set(label(x) for x in seq)) == len(seq),
            "expected unique nonempty names")
    return sorted(seq)


def summarize(count):
    n = sum(count[q] for q in STATES)
    gains, losses = count["01"], count["10"]
    return dict(n=n, both=count["11"], gains=gains, losses=losses, neither=count["00"],
                equal_gains=count["equal"], other_gains=gains-count["equal"],
                net_pp=100*(gains-losses)/n if n else None,
                equal_gain_pct=100*count["equal"]/gains if gains else None)


def compare(spec, rows):
    fields(spec, ("slots", "parents", "rules", "systems"))
    slots, parents = spec["slots"], spec["parents"]
    require(type(slots) is int and slots > 0, "slots must be a positive integer")
    require(type(parents) is dict and parents, "need an independent item to parent map")
    for item, parent in parents.items():
        label(item)
        label(parent)
    rules, systems = names(spec["rules"]), names(spec["systems"])
    coverage = {r: Counter() for r in rules}
    stats = {(r,m,g): Counter() for r in rules for m in systems for g in (*STATES, "all")}
    seen = set()
    for row in rows:
        fields(row, ("id", "parent", "before", "after", "built", "scores"))
        key = label(row["id"])
        require(key in parents and key not in seen, "unknown or duplicate item")
        require(label(row["parent"]) == parents[key], "parent differs from roster")
        seen.add(key)
        before, after = row["before"], row["after"]
        for seq in (before, after):
            require(type(seq) is list and len(seq) == slots and all(type(x) is str and x.strip() for x in seq),
                    "wrong list length or missing candidate")
        require(sum(x != y for x,y in zip(before,after)) == 1, "expected exactly one changed slot")
        require(bit_vector(row["built"], 2) == [0,1], "orient the construction from absent to present")
        fields(row["scores"], rules)
        for rule in rules:
            block = row["scores"][rule]
            fields(block, ("coverage", "outcomes"))
            a,b = bit_vector(block["coverage"], 2)
            state = str(a)+str(b)
            coverage[rule][state] += 1
            fields(block["outcomes"], systems)
            for model in systems:
                left, right, same = bit_vector(block["outcomes"][model], 3)
                for group in (state, "all"):
                    cells = stats[rule, model, group]
                    cells[str(left)+str(right)] += 1
                    cells["equal"] += (right-left == 1 and same == 1)
    require(seen == set(parents), "missing items")
    result = {}
    for rule in rules:
        freq = {key: int(coverage[rule][key]) for key in STATES}
        by_model = {m: {s: summarize(stats[rule,m,s]) for s in ("all", *STATES)} for m in systems}
        result[rule] = dict(coverage=freq, switches=freq["01"], other=len(seen)-freq["01"], outcomes=by_model)
    return dict(items=len(parents), parents=len(set(parents.values())), rules=result,
                scope="States are before then after. Check the supplied coverage and outcome bits against raw data separately. "
                      "String equality describes overlap. A change of mechanism cannot be inferred from these counts.")


def audit(roster, observations):
    spec = Path(roster).read_bytes()
    digest = hashlib.sha256()

    def rows():
        with Path(observations).open("rb") as f:
            for data in f:
                digest.update(data)
                yield json.loads(data.decode("utf-8"), object_pairs_hook=unique)

    result = compare(json.loads(spec.decode("utf-8"), object_pairs_hook=unique), rows())
    result["sha256"] = dict(roster=hashlib.sha256(spec).hexdigest(), observations=digest.hexdigest())
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="new result path or omit to print")
    args = parser.parse_args(argv)
    try:
        output = json.dumps(audit(args.roster, args.observations), indent=2, allow_nan=False) + "\n"
        if args.out:
            with args.out.open("x", encoding="utf-8") as f:
                f.write(output)
        else:
            sys.stdout.write(output)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
