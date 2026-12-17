#!/usr/bin/env python3
"""Audit which signed comparisons can hold under the same finite assignment.

Each input row contains ALL panel margins under one feasible choice. The
separate roster gives the intended panel names and exact multiplicities.
This checks the supplied ledger. It cannot prove feasibility or completeness
of the procedure that generated it. See references/shared-outcomes.md.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


def require(ok, why):
    if not ok:
        raise ValueError(why)


def label(value):
    require(type(value) is str and value and value.strip() == value and value.isprintable(),
            "panel names and scenario IDs must be printable, nonempty, unpadded strings")
    return value


def fields(obj, expected):
    require(isinstance(obj, dict) and set(obj) == set(expected),
            "expected exactly these fields: " + ", ".join(expected))


def unique(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, f"duplicate JSON field {key!r}")
        result[key] = val
    return result


def validate(roster):
    fields(roster, ("mode", "panels", "counts", "total"))
    mode, names, counts, total = (roster[k] for k in ("mode", "panels", "counts", "total"))
    require(mode in ("assignments", "histogram"), "mode must be assignments or histogram")
    require(isinstance(names, list) and names, "supply a nonempty list of panel names")
    require(len({label(s) for s in names}) == len(names), "duplicate panel name")
    require(isinstance(counts, dict) and counts, "counts must map every scenario ID to its multiplicity")
    for key, value in counts.items():
        label(key)
        require(type(value) is int and value > 0, "multiplicities must be positive integers")
        require(mode == "histogram" or value == 1, "use count 1 per explicit assignment")
    require(type(total) is int and total == sum(counts.values()),
            "multiplicities must sum to the positive integer total")
    return names, counts


def summarize(roster, rows, pairs=()):
    """Return exact weighted counts. Never infer joint outcomes from marginal intervals."""
    names, counts = validate(roster)
    pairs = list(pairs)
    checked = set()
    for pair in pairs:
        require(isinstance(pair, (tuple, list)) and len(pair) == 2 and
                all(isinstance(s, str) and s in names for s in pair) and pair[0] != pair[1],
                "a pair needs two distinct declared panels")
        key = frozenset(pair)
        require(key not in checked, "duplicate pair")
        checked.add(key)
    requested = [dict(panels=list(p), both_positive=0, both_nonnegative=0) for p in pairs]
    marginal = {s: dict(negative=0, tie=0, positive=0) for s in names}
    joint = {criterion: dict(maximum=-1, attaining=0)
             for criterion in ("positive", "nonnegative")}
    used, profiles = set(), set()
    hist = Counter()

    for row in rows:
        fields(row, ("id", "margins"))
        key, margins = label(row["id"]), row["margins"]
        require(key in counts, f"undeclared scenario {key!r}")
        require(key not in used, f"duplicate scenario {key!r}")
        used.add(key)
        fields(margins, names)
        vector = tuple(margins[s] for s in names)
        require(all(type(x) is int for x in vector), "margins must be signed integers, no floats or booleans")
        if roster["mode"] == "histogram":
            require(vector not in profiles, "repeat profile in histogram, combine its counts first")
            profiles.add(vector)
        n = counts[key]
        for name, x in zip(names, vector):
            rec = marginal[name]
            rec["positive" if x > 0 else "negative" if x < 0 else "tie"] += n
            rec["minimum"] = min(x, rec.get("minimum", x))
            rec["maximum"] = max(x, rec.get("maximum", x))
        w, t = sum(x > 0 for x in vector), vector.count(0)
        hist[w, t] += n
        for criterion, value in (("positive", w), ("nonnegative", w + t)):
            rec = joint[criterion]
            if value > rec["maximum"]:
                rec.update(maximum=value, attaining=0, witness_id=key, margins=dict(margins))
            if value == rec["maximum"]:
                rec["attaining"] += n
                if key < rec["witness_id"]:
                    rec.update(witness_id=key, margins=dict(margins))
        for rec in requested:
            x, y = (margins[s] for s in rec["panels"])
            rec["both_positive"] += n * (min(x, y) > 0)
            rec["both_nonnegative"] += n * (min(x, y) >= 0)
            best = rec.get("maximum_sum")
            if best is None or x + y > best or (x + y == best and key < rec["witness_id"]):
                rec.update(maximum_sum=x + y, witness_id=key)
    require(len(used) == len(counts), f"missing {len(counts) - len(used)} declared scenarios")
    for criterion, lower in (("positive", 1), ("nonnegative", 0)):
        rec = joint[criterion]
        possible = [s for s in names if marginal[s]["maximum"] >= lower]
        rec.update(individually_possible=possible, gap=len(possible) - rec["maximum"],
                   minimum_failing=len(names) - rec["maximum"])
    return {
        "mode": roster["mode"], "rows": len(used), "total": sum(counts.values()),
        "by_panel": marginal, "simultaneous": joint, "pairs": requested,
        "joint_counts": [dict(positive=w, ties=t, negative=len(names)-w-t, count=n)
                         for (w, t), n in sorted(hist.items())],
        "scope": ("Counts on the supplied support. Verify its construction separately. "
                  "Counts need a sampling rule to support probability claims. "
                  "Histogram IDs identify profiles. Replay a concrete assignment for a policy witness.")
    }


def audit(roster, scores, pairs=()):
    raw = Path(roster).read_bytes()
    spec = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    digest = hashlib.sha256()

    def records():
        with Path(scores).open("rb") as f:
            for line, data in enumerate(f, 1):
                digest.update(data)
                try:
                    yield json.loads(data.decode("utf-8"), object_pairs_hook=unique)
                except ValueError as exc:
                    raise ValueError(f"invalid scores line {line}: {exc}") from exc
    result = summarize(spec, records(), pairs)
    result["sha256"] = {"roster": hashlib.sha256(raw).hexdigest(), "scores": digest.hexdigest()}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", required=True, type=Path)
    parser.add_argument("--scores", required=True, type=Path)
    parser.add_argument("--pair", action="append", nargs=2, metavar=("LEFT", "RIGHT"), default=[])
    parser.add_argument("--out", type=Path, help="new JSON file, defaults to stdout")
    a = parser.parse_args(argv)
    try:
        report = audit(a.roster, a.scores, a.pair)
        body = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if a.out is None:
            sys.stdout.write(body)
        else:
            with a.out.open("x", encoding="utf-8") as f:
                f.write(body)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
