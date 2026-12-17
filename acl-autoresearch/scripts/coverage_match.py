#!/usr/bin/env python3
"""Fit a release-count control on development data and audit held-out rankings.

Every prompt has one candidate answer, a score (higher means more confident)
and the reference policy's release decision. Evaluation uses correctness under
the same fixed rule on both answers. Test-ranked results are diagnostics only.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import sys


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(obj):
    return hashlib.sha256(dump(obj).encode("utf-8")).hexdigest()


def exact(value):
    """Read explicit fractions, decimal strings and JSON numbers without epsilon ties."""
    if type(value) is int:
        return Fraction(value)
    if type(value) is float:
        require(math.isfinite(value), "invalid score")
        return Fraction(str(value))
    require(type(value) is str and len(value) <= 256 and
            re.fullmatch(r"[+-]?(?:[0-9]+/[1-9][0-9]*|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]{1,3})?)", value),
            "score must be a finite number, decimal or fraction")
    return Fraction(value)


def key(value):
    require(type(value) is str and value and value == value.strip() and value.isprintable(),
            "id and cluster must be unpadded printable strings")
    return value


def bit(value):
    require(type(value) in (bool, int) and value in (0, 1), "expected a binary decision or correctness")
    return int(value)


def keyed(rows, fields):
    result = {}
    for r in rows:
        require(type(r) is dict and set(r) == set(fields), "expected exactly " + ", ".join(fields))
        i, c = key(r["id"]), key(r["cluster"])
        require(i not in result, "duplicate id")
        result[i] = (c, r)
    require(result, "empty input")
    return result


def panel(roster, rows, split):
    expected = keyed(roster, ["id", "cluster", "split"])
    require(all(r["split"] == split for _, r in expected.values()), "wrong roster split")
    fields = ["id", "cluster", "score", "release"]
    data = keyed(rows, fields if split == "dev" else fields + ["correct", "reference_correct"])
    require(expected.keys() == data.keys() and all(expected[i][0] == data[i][0] for i in data),
            "roster membership or parent mismatch")
    result = []
    for i, (c, r) in sorted(data.items()):
        point = [i, c, str(exact(r["score"])), bit(r["release"])]
        if split == "test":
            y = r["reference_correct"]
            require((y is None) == (not point[3]), "reference_correct must be null exactly on abstentions")
            point.extend([bit(r["correct"]), bit(y) if y is not None else None])
        result.append(point)
    return result


def _fit(dev):
    target = sum(r[3] for r in dev)
    levels = Counter(Fraction(r[2]) for r in dev)
    cutoff, released = None, 0
    if target:
        n = 0
        choices = []
        for t in sorted(levels, reverse=True):
            n += levels[t]
            choices.append((abs(n - target), -n, t))
        _, negative, cutoff = min(choices)
        released = -negative
    return dict(schema="coverage-match/1", population=len(dev), clusters=len({r[1] for r in dev}),
                dev_panel_sha256=digest(dev), target_dev=target,
                dev_selected=released, cutoff=None if cutoff is None else str(cutoff),
                rule="closest observed development count, favor larger on tie, zero target abstains")


def fit(dev_roster, dev_rows):
    """This interface intentionally accepts no test input or correctness fields."""
    return _fit(panel(dev_roster, dev_rows, "dev"))


def top_k(scores, labels, k):
    """Sharp hit bounds and expectation if a boundary tie is broken uniformly."""
    scores, labels = list(map(exact, scores)), list(map(bit, labels))
    require(type(k) is int and len(scores) == len(labels) and 0 <= k <= len(scores), "bad k or lengths")
    if not k:
        return dict(k=0, threshold=None, strict=0, ties=0, included=0,
                    exact_hit_range=[0, 0], expected_hits="0")
    t = sorted(scores, reverse=True)[k - 1]
    above = [y for x, y in zip(scores, labels) if x > t]
    tied = [y for x, y in zip(scores, labels) if x == t]
    h, good, need = sum(above), sum(tied), k - len(above)
    low = h + max(0, need - (len(tied) - good))
    high = h + min(need, good)
    return dict(k=k, threshold=str(t), strict=len(above), ties=len(tied), included=need,
                exact_hit_range=[low, high], expected_hits=str(h + Fraction(need * good, len(tied))))


def evaluate(receipt, dev_roster, dev_rows, test_roster, test_rows):
    dev = panel(dev_roster, dev_rows, "dev")
    expected = _fit(dev)
    require(dump(receipt) == dump(expected), "receipt differs from the development-only fit")
    test = panel(test_roster, test_rows, "test")
    for j, name in [(0, "item"), (1, "cluster")]:
        require({r[j] for r in test}.isdisjoint(r[j] for r in dev), "development/test " + name + " overlap")
    cutoff = expected["cutoff"]
    selected = set() if cutoff is None else {j for j, r in enumerate(test) if Fraction(r[2]) >= Fraction(cutoff)}
    ref = {j for j, r in enumerate(test) if r[3]}

    def count(mask, column):
        h = sum(test[j][column] for j in mask)
        n = len(mask)
        return dict(released=n, correct=h, errors=n - h, coverage=n / len(test),
                    accuracy=h / n if n else None)

    both = selected & ref
    entered, dropped = ref - selected, selected - ref
    fixes = sum(test[j][5] > test[j][4] for j in both)
    harms = sum(test[j][5] < test[j][4] for j in both)
    frozen = count(selected, 4)
    reference = count(ref, 5)
    added, removed = count(entered, 5), count(dropped, 4)
    delta = reference["correct"] - frozen["correct"]
    require(delta == fixes - harms + added["correct"] - removed["correct"], "inconsistent paired counts")
    return dict(fit_sha256=digest(expected), test_panel_sha256=digest(test),
                test_n=len(test), test_clusters=len({r[1] for r in test}),
                frozen_candidate=frozen, reference=reference, candidate_on_reference_mask=count(ref, 4),
                reference_minus_candidate=dict(both=len(both), fixes=fixes, harms=harms,
                                               reference_only=added, candidate_only=removed, net_correct=delta),
                test_rank_diagnostic=top_k([r[2] for r in test], [r[4] for r in test], len(ref)))


def pairs(seq):
    obj = {}
    for k, v in seq:
        require(k not in obj, "duplicate JSON field")
        obj[k] = v
    return obj


def read(p):
    with Path(p).open(encoding="utf-8") as f:
        for line in f:
            # Decimal tokens must retain their original spelling through parsing.
            yield json.loads(line, object_pairs_hook=pairs, parse_float=DecimalToken)


class DecimalToken(str):
    """A JSON float literal, distinct from a string identifier."""


def observations(p):
    for record in read(p):
        if type(record) is dict and type(record.get("score")) is DecimalToken:
            record["score"] = str(record["score"])
        yield record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for op in ("fit", "evaluate"):
        cmd = sub.add_parser(op)
        cmd.add_argument("--dev-roster", required=True)
        cmd.add_argument("--dev", required=True)
        if op == "evaluate":
            cmd.add_argument("--receipt", required=True)
            cmd.add_argument("--test-roster", required=True)
            cmd.add_argument("--test", required=True)
    args = parser.parse_args()
    dev = (read(args.dev_roster), observations(args.dev))
    if args.operation == "fit":
        out = fit(*dev)
    else:
        receipt = json.loads(Path(args.receipt).read_text(encoding="utf-8"), object_pairs_hook=pairs)
        out = evaluate(receipt, *dev, read(args.test_roster), observations(args.test))
    print(json.dumps(out, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, TypeError, OverflowError) as exc:
        sys.exit("coverage_match: " + str(exc))
