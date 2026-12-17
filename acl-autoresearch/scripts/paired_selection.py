#!/usr/bin/env python3
"""Check paired candidate selection on clustered development observations.

CLI: JSON Lines with arm, id, cluster and a finite additive value per item.
For fitted policies use select(rows, refit, ...) from Python. The callback sees
the full repeated sample, including every variant of each sampled parent.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
import json
import math
from numbers import Integral, Real
from pathlib import Path
import sys
from types import MappingProxyType


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _key(value, field):
    _check(type(value) in (int, str) and
           (not isinstance(value, str) or value and value == value.strip()),
           f"{field} must be an integer or nonblank, unpadded string")
    return value


def _number(value):
    if isinstance(value, Integral) and type(value) is not bool:
        return int(value)
    _check(type(value) is not bool and isinstance(value, Real) and math.isfinite(value),
           "expected a finite number, no booleans")
    return float(value)


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _digest(obj):
    return hashlib.sha256(_canonical(obj).encode("utf-8")).hexdigest()


def _unique(entries):
    d = {}
    for k, v in entries:
        _check(k not in d, "duplicate JSON field")
        d[k] = v
    return d


def _rows(path):
    with path.open(encoding="utf-8") as stream:
        for n, line in enumerate(stream, 1):
            try:
                row = json.loads(line, object_pairs_hook=_unique)
                _check(isinstance(row, dict), "expected one JSON object per line")
            except ValueError as exc:
                raise ValueError(f"invalid record on line {n}") from exc
            yield row


def _panel(rows, arm_order, roster=None):
    _check(not isinstance(arm_order, (str, bytes)), "arm_order must be a sequence of names")
    indexed = defaultdict(dict)
    types = {}
    for row in rows:
        _check(isinstance(row, dict), "each row must be a mapping")
        arm = _key(row.get("arm"), "arm")
        _check(type(arm) is str, "arm must be a string")
        uid = _key(row.get("id"), "id")
        _check(uid not in indexed[arm], "duplicate arm and item ID")
        for field in ("id", "cluster"):
            kind = type(_key(row.get(field), field))
            _check(types.setdefault(field, kind) is kind, f"inconsistent {field} types")
        indexed[arm][uid] = dict(row)
    arms = sorted(indexed) if arm_order is None else list(arm_order)
    _check(all(type(a) is str for a in arms), "candidate names must be strings")
    _check(len(indexed) >= 2 and len(arms) == len(indexed) and set(arms) == set(indexed),
           "at least two arms required, each declared once and fully observed")
    first = indexed[arms[0]]
    parents = defaultdict(list)
    for uid in sorted(first):
        parents[first[uid]["cluster"]].append(uid)
    _check(len(parents) >= 2, "need at least two independent clusters")
    for arm in arms[1:]:
        _check(indexed[arm].keys() == first.keys(), "different item sets across arms")
        _check(all(indexed[arm][k]["cluster"] == row["cluster"] for k, row in first.items()),
               "an item has different parents across arms")
    if roster is not None:
        expected = {}
        for r in roster:
            _check(isinstance(r, dict), "invalid reference item")
            key = _key(r.get("id"), "id")
            _check(type(key) is types["id"] and key not in expected, "duplicate or invalid reference ID")
            parent = _key(r.get("cluster"), "cluster")
            _check(type(parent) is types["cluster"], "wrong reference cluster type")
            expected[key] = parent
        _check(expected == {k: r["cluster"] for k, r in first.items()}, "disagreement with frozen roster")
    return arms, indexed, parents


def check_disjoint(**partitions):
    """Check disjoint parent sets for one split. Repeated item variants are fine."""
    _check(len(partitions) >= 2, "supply at least two partitions")
    seen, counts, kind = set(), {}, None
    for name, items in partitions.items():
        _check(not isinstance(items, (str, bytes)), "expected a sequence of parent IDs")
        current = set()
        for x in items:
            kind = kind or type(x)
            _check(type(_key(x, "cluster")) is kind, "inconsistent cluster types")
            current.add(x)
        _check(current, "empty partition")
        _check(not current.intersection(seen), "parent appears in more than one partition")
        seen.update(current)
        counts[name] = len(current)
    return counts


def select(rows, refit=None, *, draws, seed, arm_order=None, observe=None, roster=None):
    """Maximize an additive mean or a callback's score on each shared sample.

    refit(arm, sample) returns a finite scalar or a (primary, secondary) tuple.
    Both criteria are maximized. Remaining ties follow arm_order, lexicographic
    by default. Keep the callback deterministic and the observation rows immutable.
    observe(record) receives sampled parent IDs, score numerators, a common
    denominator, and a digest for each completed draw. Keep logs private.
    """
    import numpy as np

    _check(type(draws) is int and draws > 0, "draws must be a positive integer")
    _check(type(seed) is int and seed >= 0, "seed must be a nonnegative integer")
    _check(not isinstance(arm_order, (str, bytes)), "arm_order must be a list")
    arms, data, parents = _panel(rows, arm_order, roster)
    all_integral = True
    if refit is None:
        for records in data.values():
            for row in records.values():
                row["value"] = _number(row.get("value"))
                if type(row["value"]) is not int:
                    all_integral = False
        if not all_integral:
            _check(all(type(row["value"]) is not int or abs(row["value"]) <= 2**53
                       for records in data.values() for row in records.values()),
                   "unsafe mixed floating-point and large integer values")
    keys = sorted(parents)
    family = [parents[k] for k in keys]
    fingerprint = _digest([[k, parents[k]] for k in keys])
    rng = np.random.default_rng(seed)
    wins = Counter()
    leaders = Counter()
    ties = unresolved = 0
    dimension = None
    path = hashlib.sha256()
    multisets = hashlib.sha256()
    for d in range(draws):
        # Draw once, outside the candidate loop. Preserve order and repeats.
        take = rng.integers(0, len(keys), size=len(keys))
        ids = [uid for i in take for uid in family[i]]
        draw_sha = _digest([fingerprint, take.tolist()])
        path.update(bytes.fromhex(draw_sha))
        sampled = [keys[i] for i in take]
        multisets.update(bytes.fromhex(_digest(sorted(sampled))))
        scores = {}
        for arm in arms:
            if refit is None:
                values = (data[arm][uid]["value"] for uid in ids)
                # All candidates have the same denominator. Avoid rounding integer sums.
                raw = sum(values) if all_integral else math.fsum(values)
            else:
                # Keep accidental in-place preprocessing out of later draws and duplicates.
                sample = tuple(MappingProxyType(deepcopy(data[arm][uid])) for uid in ids)
                raw = refit(arm, sample)
            score = raw if isinstance(raw, tuple) else (raw,)
            dimension = dimension or len(score)
            _check(len(score) in (1, 2) and dimension == len(score), "inconsistent score dimensions")
            scores[arm] = tuple(_number(z) for z in score)
        best = max(scores, key=scores.get)
        first = [a for a in arms if scores[a][0] == scores[best][0]]
        tied = [a for a in first if scores[a] == scores[best]]
        wins[best] += 1
        leaders.update(first)
        ties += len(first) > 1
        unresolved += len(tied) > 1
        if observe is not None:
            observe(dict(draw=d, sample_sha256=draw_sha, n_items=len(ids), scores=scores,
                         sampled_parents=sampled, score_denominator=len(ids) if refit is None else 1,
                         primary_leaders=first, winner=best))
    return dict(estimand="selection frequency on resampled development data",
                mode="callback" if refit is not None else "mean per observation",
                seed=seed, draws=draws, numpy=np.__version__,
                n_items=len(data[arms[0]]), n_clusters=len(keys),
                membership_sha256=fingerprint, draw_sequence_sha256=path.hexdigest(),
                multiset_sequence_sha256=multisets.hexdigest(),
                arm_order=arms, criteria=dimension, primary_ties=ties, ties_after_criteria=unresolved,
                wins={a: wins[a] for a in arms}, led_primary_including_ties={a: leaders[a] for a in arms})


def verify_draws(panel, trace, *, draws, roster=None, arm_order=None):
    """Check a logged whole-cluster bootstrap with one parent list per arm and draw."""
    _check(type(draws) is int and draws > 0, "draws must be a positive integer")
    arms, _, groups = _panel(panel, arm_order, roster)
    kind = type(next(iter(groups)))
    seen, fingerprints = set(), {}
    for row in trace:
        _check(isinstance(row, dict), "invalid trace record")
        d, a = row.get("draw"), row.get("arm")
        _check(type(d) is int and 0 <= d < draws and a in arms, "unknown draw or arm")
        _check((d, a) not in seen, "duplicate arm within draw")
        seen.add((d, a))
        sample = row.get("parents")
        _check(isinstance(sample, list) and len(sample) == len(groups),
               "expected one parent draw per original cluster")
        _check(all(type(p) is kind and p in groups for p in sample), "invalid sampled parent")
        signature = _digest(sorted(sample))
        _check(fingerprints.setdefault(d, signature) == signature,
               f"unpaired parent multiplicities on draw {d}")
    _check(len(seen) == len(arms) * draws, "missing draw or arm")
    return dict(draws=draws, arms=arms, clusters=len(groups),
                paired_parent_multiplicities=True,
                multiset_sequence_sha256=hashlib.sha256(b"".join(
                    bytes.fromhex(fingerprints[d]) for d in range(draws))).hexdigest())


def transitions(rows):
    """Count sign transitions for paired, signed before/after contrasts."""
    table = {a: {b: 0 for b in ("loss", "tie", "win")} for a in ("loss", "tie", "win")}
    seen, kind = set(), None

    def sign(v):
        return "win" if _number(v) > 0 else "loss" if v < 0 else "tie"

    for row in rows:
        _check(isinstance(row, dict), "each row must be a mapping")
        uid = _key(row.get("id"), "id")
        kind = kind or type(uid)
        _check(type(uid) is kind and uid not in seen, "duplicate or inconsistently typed paired ID")
        seen.add(uid)
        n = row.get("count", 1)
        _check(type(n) is int and n > 0, "multiplicity must be a positive integer")
        table[sign(row.get("before"))][sign(row.get("after"))] += n
    _check(seen, "empty paired table")
    total = sum(sum(q.values()) for q in table.values())
    return dict(rows=len(seen), total=total, before_to_after=table,
                strict_reversals=table["loss"]["win"] + table["win"]["loss"],
                tie_broken=table["tie"]["loss"] + table["tie"]["win"],
                became_tied=table["loss"]["tie"] + table["win"]["tie"],
                strict_preserved=table["win"]["win"] + table["loss"]["loss"],
                tie_preserved=table["tie"]["tie"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    commands = ap.add_subparsers(dest="operation", required=True)
    fixed = commands.add_parser("means", help="selection by fixed per-item values")
    fixed.add_argument("input", type=Path)
    fixed.add_argument("--draws", type=int, required=True)
    fixed.add_argument("--seed", type=int, required=True)
    audit = commands.add_parser("check-trace", help="audit stored per-arm whole-cluster samples")
    audit.add_argument("input", type=Path)
    audit.add_argument("trace", type=Path)
    audit.add_argument("--draws", type=int, required=True)
    for sub in (fixed, audit):
        sub.add_argument("--arm-order", nargs="+", help="complete list of candidate names")
        sub.add_argument("--roster", type=Path, help="independent frozen id and cluster JSON Lines")
    change = commands.add_parser("transitions", help="paired signed comparisons on the same units")
    change.add_argument("input", type=Path)
    args = ap.parse_args(argv)
    try:
        rows = _rows(args.input)
        roster = _rows(args.roster) if getattr(args, "roster", None) else None
        if args.operation == "means":
            result = select(rows, draws=args.draws, seed=args.seed, arm_order=args.arm_order, roster=roster)
        elif args.operation == "check-trace":
            result = verify_draws(rows, _rows(args.trace), draws=args.draws, roster=roster,
                                  arm_order=args.arm_order)
        else:
            result = transitions(rows)
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, OSError, ImportError, OverflowError) as exc:
        ap.exit(2, f"paired comparison failed: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
