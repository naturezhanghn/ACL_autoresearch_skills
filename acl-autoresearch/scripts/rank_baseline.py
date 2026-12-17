#!/usr/bin/env python3
"""Audit order information in a menu with reference counts, without fitting on test items.

Use a separate roster to validate membership and parent separation. Preserve actual
display order. A second calculation uses the reference order as an oracle control.
The optional exact minimax calculation is cubic in the maximum list length.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from functools import lru_cache
import hashlib
import itertools
import json
from pathlib import Path
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(value):
    require(type(value) is str and value and value.isprintable() and value.strip() == value,
            "IDs and clusters must be nonempty unpadded printable strings")
    return value


def shares(counts):
    require(type(counts) is list and counts and all(type(x) is int and x >= 0 for x in counts),
            "counts must be a nonempty list of nonnegative integers")
    total = sum(counts)
    require(total > 0, "zero reference mass")
    return tuple(Q(x, total) for x in counts)


def tv(p, q):
    require(len(p) == len(q) and len(p), "incompatible support")
    return sum(abs(x - y) for x, y in zip(p, q)) / 2


def random_order_tv(p, q):
    """Mean TV over every assignment of the profile q to the positions of p."""
    require(len(p) == len(q) and len(p), "incompatible support")
    a = sorted(q)
    prefix = [Q(0)] + list(itertools.accumulate(a))
    j = 0
    total = Q(0)
    for value in sorted(p):
        while j < len(a) and a[j] <= value:
            j += 1
        total += j * value - prefix[j] + prefix[-1] - prefix[j] - (len(a) - j) * value
    return total / (2 * len(p))


def fit_ranked(vectors):
    """A training mean and an exact empirical TV minimizer at one length."""
    require(len(vectors) > 0, "need training menus for this length")
    n = len(vectors)
    k = len(vectors[0])
    for p in vectors:
        require(len(p) == k and k and all(x >= 0 for x in p) and sum(p) == 1,
                "inconsistent training profiles")
        require(all(x >= y for x, y in zip(p, p[1:])), "fit_ranked expects decreasing shares")
    columns = [sorted(column) for column in zip(*vectors)]
    mean = tuple(Q(sum(col), n) for col in columns)
    previous = (Q(0),) * k
    for upper in zip(*columns):
        if sum(upper) >= 1:
            weight = Q(1 - sum(previous), sum(upper) - sum(previous))
            optimum = tuple(a + weight * (b - a) for a, b in zip(previous, upper))
            require(sum(optimum) == 1, "unit-sum invariant failed")
            return mean, optimum
        previous = upper
    raise ValueError("training profiles did not reach unit mass")


@lru_cache(maxsize=32)
def minimax(k):
    """Return a rational minimax center and TV radius over decreasing histograms."""
    require(type(k) is int and k >= 1, "length must be a positive integer")
    # Sum the prefix constraints along each partition. Track the best bound
    # for each number of segments with two layers of dynamic programming.
    previous = {0: Q(0)}
    radius = Q(0)
    for steps in range(1, k + 1):
        current = {}
        for m in range(steps, k + 1):
            current[m] = max(previous[j] + Q(m - j, m) for j in previous if j < m)
        radius = max(radius, (current[k] - 1) / steps)
        previous = current

    lower = [Q(0)]
    for m in range(1, k + 1):
        lower.append(max(lower[j] + Q(m - j, m) - radius for j in range(m)))
    require(lower[k] == 1, "prefix recursion failed to reach the target")
    # Merge adjacent slopes until the prefix majorant is concave.
    runs = []
    for m in range(1, k + 1):
        runs.append((lower[m] - lower[m - 1], 1))
        while len(runs) >= 2 and runs[-2][0] < runs[-1][0]:
            b, n = runs.pop()
            a, m0 = runs.pop()
            runs.append(((a * m0 + b * n) / (m0 + n), m0 + n))
    q = tuple(v for v, length in runs for _ in range(length))
    require(len(q) == k and min(q) >= 0 and sum(q) == 1, "invalid minimax profile")
    check = max(tv(q, tuple(Q(int(i < m), m) for i in range(k))) for m in range(1, k + 1))
    require(check == radius, "vertex certificate failed")
    return q, radius


def audit(roster, menus, *, require_ranked=False, include_minimax=False):
    """Compare original and sorted positions. Never discard, fill or split a parent."""
    intended, parents, values = {}, {}, {}
    for row in roster:
        require(type(row) is dict and set(row) == {"id", "cluster", "split"}, "roster fields")
        i, parent, split = identifier(row["id"]), identifier(row["cluster"]), row["split"]
        require(split in ("train", "test"), "expected train or test")
        require(i not in intended, "duplicate roster ID")
        require(parents.setdefault(parent, split) == split, "cluster spans train and test")
        intended[i] = split
    require(set(parents.values()) == {"train", "test"}, "need both training and test clusters")
    for row in menus:
        require(type(row) is dict and set(row) == {"id", "counts"}, "menu fields")
        i = identifier(row["id"])
        require(i in intended, "unexpected menu ID")
        require(i not in values, "duplicate menu ID")
        v = shares(row["counts"])
        require(not require_ranked or v == tuple(sorted(v, reverse=True)),
                "input order is not descending by count")
        values[i] = v
    require(intended.keys() == values.keys(), "missing roster items")
    train = defaultdict(list)
    stats = {"train": Counter(), "test": Counter()}
    for i, v in values.items():
        part = intended[i]
        target = tuple(sorted(v, reverse=True))
        stats[part].update(items=1, ranked=int(target == v), first_maximum=int(v[0] == target[0]),
                           with_ties=int(len(set(v)) < len(v)))
        if part == "train":
            train[len(v)].append(target)
    for part in stats:
        stats[part]["clusters"] = sum(split == part for split in parents.values())

    lengths = sorted({len(v) for i, v in values.items() if intended[i] == "test"})
    require(all(k in train for k in lengths), "test length missing in training")
    profiles, receipt = {}, {}
    for k in lengths:
        mean, fitted = fit_ranked(train[k])
        profiles[k] = {"mean": mean, "tv_fit": fitted}
        if include_minimax:
            q, radius = minimax(k)
            profiles[k]["minimax"] = q
        info = dict(train=len(train[k]), weights={a: [str(t) for t in y] for a, y in profiles[k].items()})
        if include_minimax:
            info["worst_case_tv"] = str(radius)
        receipt[str(k)] = info

    total, by_k = Counter(), defaultdict(Counter)
    for i, p in values.items():
        if intended[i] != "test":
            continue
        k = len(p)
        ranked = tuple(sorted(p, reverse=True))
        results = {"uniform": tv(p, (Q(1, k),) * k)}
        for name, q in profiles[k].items():
            results[name + "_shown"] = tv(p, q)
            results[name + "_oracle_rank"] = tv(ranked, q)
            results[name + "_shuffled"] = random_order_tv(p, q)
            require(results[name + "_shuffled"] >= results["uniform"],
                    "unexpected random-order gain")
        total.update(results)
        by_k[k].update(results)
        by_k[k]["n"] += 1
    for k, row in by_k.items():
        count = row.pop("n")
        receipt[str(k)].update(test=count, tv={key: float(v / count) for key, v in row.items()})
    return dict(population=stats, lengths=receipt, tv={key: float(x / stats["test"]["items"])
                                                      for key, x in total.items()},
                scope="Mean per menu on test. Oracle uses reference ranks. Shuffled is an exact "
                      "expectation under uniform order. No population intervals or model claims.")


def unique_fields(pairs):
    x = dict(pairs)
    require(len(x) == len(pairs), "duplicate JSON field")
    return x


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--roster", type=Path, required=True)
    p.add_argument("--menus", type=Path, required=True)
    p.add_argument("--require-ranked", action="store_true")
    p.add_argument("--minimax", action="store_true", help="derive the worst-case profile for each test length")
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    try:
        payload = {name: file.read_bytes() for name, file in (("roster", args.roster), ("menus", args.menus))}
        def parse(name):
            for line in payload[name].decode("utf-8").splitlines():
                require(bool(line.strip()), "empty line in " + name)
                yield json.loads(line, object_pairs_hook=unique_fields)
        report = audit(parse("roster"), parse("menus"), require_ranked=args.require_ranked,
                       include_minimax=args.minimax)
        report["sha256"] = {key: hashlib.sha256(blob).hexdigest() for key, blob in payload.items()}
        encoded = json.dumps(report, indent=2, allow_nan=False)
        if args.out is not None:
            with args.out.open("x", encoding="utf-8") as f:
                print(encoded, file=f)
        else:
            print(encoded)
    except (OSError, ValueError, TypeError, ArithmeticError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
