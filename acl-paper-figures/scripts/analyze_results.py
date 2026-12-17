#!/usr/bin/env python3
"""Explicit, reproducible statistical aggregation with cluster-aware bootstrap & risk bounds."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import tempfile
from pathlib import Path
import numpy as np


def load(path: Path):
    raw = path.read_bytes()
    if path.suffix == ".json":
        rows = json.loads(raw.decode("utf-8"))
    elif path.suffix in {".csv", ".tsv"}:
        reader = csv.DictReader(
            io.StringIO(raw.decode("utf-8-sig")),
            delimiter="\t" if path.suffix == ".tsv" else ",",
        )
        if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
            raise ValueError("Duplicate column names")
        rows = list(reader)
    else:
        raise ValueError("Input must be CSV, TSV or a JSON record array")
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Expected non-empty records")
    return rows, raw


def field(row, key):
    v = row.get(key)
    if v is None or isinstance(v, (bool, list, dict)) or not str(v).strip():
        raise ValueError("Missing or invalid column: " + key)
    return v


def num(row, key):
    v = float(field(row, key))
    if not math.isfinite(v):
        raise ValueError("Non-finite numeric input: " + key)
    return v


def bootstrap(values, rng, repetitions, confidence):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        raise ValueError("Intervals need at least two independent units/clusters")
    estimates = [float(rng.choice(values, len(values), replace=True).mean()) for _ in range(repetitions)]
    tail = (1 - confidence) / 2
    return np.quantile(estimates, [tail, 1 - tail]).tolist()


def cluster_bootstrap_means(cluster_lists: list[list[float]], rng, repetitions: int) -> np.ndarray:
    if len(cluster_lists) < 2:
        raise ValueError("Cluster bootstrap requires at least two clusters")
    c_sums = np.array([sum(c) for c in cluster_lists], dtype=float)
    c_lens = np.array([len(c) for c in cluster_lists], dtype=float)
    n_c = len(cluster_lists)
    results = np.empty(repetitions)
    batch = max(1, 500_000 // n_c)
    for start in range(0, repetitions, batch):
        size = min(batch, repetitions - start)
        draws = rng.integers(0, n_c, size=(size, n_c))
        results[start:start + size] = c_sums[draws].sum(axis=1) / c_lens[draws].sum(axis=1)
    return results


def paired_differences(subset, a):
    arms = {a.baseline: {}, a.treatment: {}}
    unit_cluster = {}
    column = getattr(a, "cluster", None)
    for row in subset:
        method = str(field(row, a.method))
        if method not in arms:
            raise ValueError("Unexpected method in paired input; provide the declared two-arm comparison")
        unit = str(field(row, a.unit))
        if unit in arms[method]:
            raise ValueError("Duplicate paired unit")
        arms[method][unit] = num(row, a.value)
        cluster = str(field(row, column)) if column else unit
        if unit_cluster.setdefault(unit, cluster) != cluster:
            raise ValueError("Paired observations disagree on cluster for unit " + unit)
    if not arms[a.baseline] or set(arms[a.baseline]) != set(arms[a.treatment]):
        raise ValueError("Paired comparison requires identical nonempty unit sets")
    return {u: arms[a.treatment][u] - arms[a.baseline][u] for u in sorted(arms[a.baseline])}, unit_cluster


def interaction(subset, a, rng):
    """Bootstrap the contrast of effects directly, using the specified sampling relationship."""
    if a.focal == a.control:
        raise ValueError("Choose two distinct conditions")
    strata = {a.focal: [], a.control: []}
    for row in subset:
        condition = str(field(row, a.condition))
        if condition not in strata:
            raise ValueError("Unexpected condition in interaction comparison")
        strata[condition].append(row)
    sides = []
    for rows in strata.values():
        delta, unit_cluster = paired_differences(rows, a)
        groups = {}
        for u, effect in delta.items():
            groups.setdefault(unit_cluster[u], []).append(effect)
        if len(groups) < 2:
            raise ValueError("At least two independent clusters per condition are required")
        sides.append((float(np.mean(list(delta.values()))), len(delta), groups))
    (focal, nf, left), (control, nc, right) = sides
    overlap = set(left).intersection(right)
    if a.layout == "shared":
        if set(left) != set(right):
            raise ValueError("Shared design requires identical independent cluster sets")
        # Reuse each sampled cluster multiplicity across conditions, even for unequal sizes.
        keys = sorted(left)
        totals = np.array([[sum(left[k]), len(left[k]), sum(right[k]), len(right[k])] for k in keys])
        draws = np.empty(a.bootstrap)
        batch = max(1, 125_000 // len(keys))
        for i in range(0, a.bootstrap, batch):
            ix = rng.integers(0, len(keys), size=(min(batch, a.bootstrap-i), len(keys)))
            f, n, c, m = totals[ix].sum(axis=1).T
            draws[i:i+len(ix)] = f/n - c/m
    elif a.layout == "disjoint" and not overlap:
        first, second = [cluster_bootstrap_means([groups[k] for k in sorted(groups)], rng, a.bootstrap)
                         for groups in (left, right)]
        draws = first - second
    else:
        raise ValueError("For disjoint conditions cluster IDs must not overlap. Partially shared designs need a separate estimator.")
    tail = (1-a.confidence)/2
    low, high = np.quantile(draws, [tail, 1-tail]).tolist()
    return dict(treatment=a.treatment, baseline=a.baseline, focal=a.focal, control=a.control,
                focal_effect=focal, control_effect=control, estimate=focal-control,
                low=low, high=high, n_focal=nf, n_control=nc, n_units=nf+nc,
                n_clusters=len(set(left).union(right)), layout=a.layout,
                interval="cluster bootstrap of difference in effects", confidence=a.confidence)


def analyze(rows, a):
    rng = np.random.default_rng(a.seed)
    groups: dict[tuple[str, ...], list[dict]] = {}
    for row in rows:
        key = tuple(str(field(row, c)) for c in a.group)
        groups.setdefault(key, []).append(row)
    output = []

    for key, subset in groups.items():
        base = dict(zip(a.group, key))

        if a.mode == "cluster-interaction":
            output.append(dict(base, **interaction(subset, a, rng)))
        elif a.mode in {"mean", "paired", "cluster-paired"}:
            cluster_col = getattr(a, "cluster", None)
            if a.mode == "cluster-paired" and not cluster_col:
                raise ValueError("cluster-paired mode requires --cluster")

            if a.mode == "mean":
                units = {}
                clusters: dict[str, list[float]] = {}
                for row in subset:
                    u = str(field(row, a.unit))
                    if u in units:
                        raise ValueError("Duplicate independent unit; explicitly aggregate dependent observations first")
                    v = num(row, a.value)
                    units[u] = v
                    cid = str(field(row, cluster_col)) if cluster_col else u
                    clusters.setdefault(cid, []).append(v)
                if cluster_col:
                    c_lists = [clusters[k] for k in sorted(clusters)]
                    est = float(np.mean([v for vs in c_lists for v in vs]))
                    boot = cluster_bootstrap_means(c_lists, rng, a.bootstrap)
                    tail = (1 - a.confidence) / 2
                    lo, hi = [float(x) for x in np.quantile(boot, [tail, 1 - tail])]
                    output.append(dict(
                        base, estimate=est, low=lo, high=hi, n_units=len(units),
                        n_clusters=len(c_lists), interval="cluster block bootstrap", confidence=a.confidence,
                    ))
                else:
                    values = list(units.values())
                    lo, hi = bootstrap(values, rng, a.bootstrap, a.confidence)
                    output.append(dict(
                        base, estimate=float(np.mean(values)), low=lo, high=hi,
                        n_units=len(values), interval="percentile bootstrap", confidence=a.confidence,
                    ))
            else:
                diffs_by_u, unit_cluster = paired_differences(subset, a)
                wins = sum(1 for d in diffs_by_u.values() if d > 0)
                losses = sum(1 for d in diffs_by_u.values() if d < 0)
                ties = sum(1 for d in diffs_by_u.values() if d == 0)
                base.update(baseline=a.baseline, treatment=a.treatment)

                if cluster_col:
                    clusters = {}
                    for u, d in diffs_by_u.items():
                        clusters.setdefault(unit_cluster[u], []).append(d)
                    c_lists = [clusters[k] for k in sorted(clusters)]
                    est = float(np.mean(list(diffs_by_u.values())))
                    boot = cluster_bootstrap_means(c_lists, rng, a.bootstrap)
                    tail = (1 - a.confidence) / 2
                    lo, hi = [float(x) for x in np.quantile(boot, [tail, 1 - tail])]
                    output.append(dict(
                        base, estimate=est, low=lo, high=hi, n_units=len(diffs_by_u),
                        n_clusters=len(c_lists), wins=wins, losses=losses, ties=ties,
                        interval="cluster paired bootstrap", confidence=a.confidence,
                    ))
                else:
                    values = list(diffs_by_u.values())
                    lo, hi = bootstrap(values, rng, a.bootstrap, a.confidence)
                    output.append(dict(
                        base, estimate=float(np.mean(values)), low=lo, high=hi,
                        n_units=len(values), wins=wins, losses=losses, ties=ties,
                        interval="percentile bootstrap", confidence=a.confidence,
                    ))

        elif a.mode == "cluster-risk-bound":
            if not a.cluster:
                raise ValueError("cluster-risk-bound requires --cluster")
            seen = set()
            vals = []
            for row in subset:
                u = str(field(row, a.unit))
                if u in seen:
                    raise ValueError("Duplicate evaluation unit")
                seen.add(u)
                cid = str(field(row, a.cluster))
                score, correct = num(row, a.score), num(row, a.correct)
                if not 0 <= score <= 1 or correct not in {0, 1}:
                    raise ValueError("Scores must be in [0,1]; correctness must be 0 or 1")
                vals.append((u, cid, score, correct))

            # Threshold grid must be specified independently of this calibration set.
            thresholds = sorted(a.thresholds, reverse=True)
            family_size = len(thresholds) * len(groups)
            m = family_size if a.num_hypotheses is None else a.num_hypotheses
            if m < family_size:
                raise ValueError("num-hypotheses must cover every tested threshold and group")
            sizes = {}
            for _, cid, _, _ in vals:
                sizes[cid] = sizes.get(cid, 0) + 1
            if len(sizes) < 2:
                raise ValueError("Risk calibration needs at least two independent clusters")
            radius = math.sqrt(math.log(m / (1 - a.confidence)) / (2 * len(sizes)))
            best = None
            for t in thresholds:
                accepted = [item for item in vals if item[2] >= t]
                # Each cluster has total weight one, including clusters returning nothing.
                cov = sum(1 / sizes[cid] for _, cid, _, _ in accepted) / len(sizes)
                err = sum((1 - correct) / sizes[cid] for _, cid, _, correct in accepted) / len(sizes)
                # For true selective risk r, each independent cluster contributes
                # X = wrong_fraction - r * accepted_fraction in [-r, 1-r].
                # One-sided Hoeffding at r, then a union bound over prespecified tests.
                ucb = min(1.0, (err + radius) / cov) if cov else 1.0
                row_rec = dict(base, threshold=t, coverage=min(1.0, cov),
                               empirical_risk=err / cov if cov else None,
                               cluster_ucb_risk=ucb, confidence=a.confidence,
                               alpha=a.alpha, num_hypotheses=m, accepted=len(accepted),
                               n_units=len(vals), n_clusters=len(sizes), controls_risk=bool(cov and ucb <= a.alpha))
                output.append(row_rec)
                if row_rec["controls_risk"]:
                    best = row_rec
            if best is not None:
                best["selected_highest_coverage"] = True

        elif a.mode in {"reliability", "risk-coverage"}:
            seen = set()
            vals = []
            for row in subset:
                u = str(field(row, a.unit))
                if u in seen:
                    raise ValueError("Duplicate evaluation unit")
                seen.add(u)
                score, correct = num(row, a.score), num(row, a.correct)
                if not 0 <= score <= 1 or correct not in {0, 1}:
                    raise ValueError("Scores must be in [0,1]; correctness must be 0 or 1")
                vals.append((score, correct))
            if a.mode == "reliability":
                bins = [[] for _ in range(a.bins)]
                for s, c in vals:
                    bins[min(int(s * a.bins), a.bins - 1)].append((s, c))
                ece = sum(len(v) / len(vals) * abs(np.mean([s for s, c in v]) - np.mean([c for s, c in v])) for v in bins if v)
                for i, v in enumerate(bins):
                    output.append(dict(
                        base, bin=i, bin_low=i / a.bins, bin_high=(i + 1) / a.bins,
                        mean_confidence=float(np.mean([s for s, c in v])) if v else None,
                        accuracy=float(np.mean([c for s, c in v])) if v else None,
                        count=len(v), n_total=len(vals), ece=float(ece),
                    ))
            else:
                tie_groups = {}
                for s, c in vals:
                    tie_groups.setdefault(s, []).append(c)
                accepted = wrong = 0
                for threshold in sorted(tie_groups, reverse=True):
                    block = tie_groups[threshold]
                    accepted += len(block)
                    wrong += len(block) - sum(block)
                    output.append(dict(
                        base, threshold=threshold, coverage=accepted / len(vals),
                        risk=wrong / accepted, wrong_returned_rate=wrong / len(vals),
                        accepted=accepted, wrong=int(wrong), n_total=len(vals),
                    ))
        else:
            labels = a.labels
            if len(set(labels)) != len(labels):
                raise ValueError("Duplicate class labels")
            counts = {(x, y): 0 for x in labels for y in labels}
            seen = set()
            for row in subset:
                u = str(field(row, a.unit))
                if u in seen:
                    raise ValueError("Duplicate evaluation unit")
                seen.add(u)
                x, y = str(field(row, a.truth)), str(field(row, a.prediction))
                if (x, y) not in counts:
                    raise ValueError("Observed label missing from declared label set")
                counts[x, y] += 1
            for (x, y), count in counts.items():
                denominator = sum(counts[x, z] for z in labels)
                output.append(dict(
                    base, truth=x, prediction=y, count=count,
                    row_total=denominator, rate=count / denominator if denominator else None,
                ))
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["mean", "paired", "cluster-paired", "cluster-interaction",
                                    "cluster-risk-bound", "reliability", "risk-coverage", "confusion"])
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--group", nargs="*", default=[])
    p.add_argument("--unit", required=True)
    p.add_argument("--cluster", default=None, help="Cluster column for correlated prompts (e.g. question_id)")
    p.add_argument("--condition", help="Condition column for a direct comparison of paired effects")
    p.add_argument("--focal", help="Condition whose effect is the first term")
    p.add_argument("--control", help="Condition whose effect is subtracted")
    p.add_argument("--layout", choices=["shared", "disjoint"], help="Clusters across the two conditions")
    for k in ["value", "method", "baseline", "treatment", "score", "correct", "truth", "prediction"]:
        p.add_argument("--" + k)
    p.add_argument("--labels", nargs="+")
    p.add_argument("--bins", type=int, default=10)
    p.add_argument("--bootstrap", type=int, default=2000)
    p.add_argument("--confidence", type=float, default=0.95)
    p.add_argument("--alpha", type=float, default=0.10)
    p.add_argument("--num-hypotheses", type=int, help="Total prespecified comparisons across all calibration runs")
    p.add_argument("--thresholds", type=float, nargs="+", default=[i / 10 for i in range(11)],
                   help="Score thresholds fixed before inspecting calibration data (default 0, 0.1, ..., 1)")
    p.add_argument("--seed", type=int, default=2027)
    p.add_argument("--unit-description", required=True)
    a = p.parse_args()

    required = {
        "mean": ["value"],
        "paired": ["value", "method", "baseline", "treatment"],
        "cluster-paired": ["value", "method", "baseline", "treatment", "cluster"],
        "cluster-interaction": ["value", "method", "baseline", "treatment", "cluster", "condition",
                                "focal", "control", "layout"],
        "cluster-risk-bound": ["score", "correct", "cluster"],
        "reliability": ["score", "correct"],
        "risk-coverage": ["score", "correct"],
        "confusion": ["truth", "prediction", "labels"],
    }[a.mode]
    if any(not getattr(a, k) for k in required):
        p.error("Missing mode-specific options: " + ", ".join(required))
    if a.mode in {"paired", "cluster-paired", "cluster-interaction"} and a.baseline == a.treatment:
        p.error("Baseline and treatment must differ")
    if not 0 < a.confidence < 1 or a.bootstrap < 100 or a.bins < 2:
        p.error("Invalid confidence, repetitions or bin count")
    if not 0 < a.alpha < 1 or any(not 0 <= t <= 1 for t in a.thresholds):
        p.error("Expected risk target in (0,1) and thresholds in [0,1]")
    if len(set(a.thresholds)) != len(a.thresholds) or (a.num_hypotheses is not None and a.num_hypotheses < 1):
        p.error("Invalid threshold family")
    reserved = set("estimate low high n_units n_clusters interval confidence baseline treatment bin bin_low bin_high mean_confidence accuracy count n_total ece threshold coverage risk wrong_returned_rate accepted wrong truth prediction row_total rate wins losses ties empirical_risk cluster_ucb_risk alpha num_hypotheses controls_risk selected_highest_coverage".split())
    if a.mode == "cluster-interaction":
        reserved.update("focal control focal_effect control_effect n_focal n_control layout".split())
    if len(set(a.group)) != len(a.group) or reserved.intersection(a.group):
        p.error("Duplicate grouping field or collision with a result field")
    receipt = a.output.with_suffix(a.output.suffix + ".receipt.json")
    if a.output.exists() or receipt.exists() or a.output.suffix != ".json":
        p.error("Choose a fresh .json output")

    try:
        rows, raw = load(a.input)
        out = analyze(rows, a)
    except (TypeError, ValueError, OSError) as exc:
        p.error(str(exc))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(out, indent=2, allow_nan=False) + "\n").encode("utf-8")
    meta = {
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "source_rows": len(rows),
        "output_rows": len(out),
        "output_sha256": hashlib.sha256(payload).hexdigest(),
        "options": vars(a),
        "numpy": np.__version__,
        "estimand": ("focal minus control difference in paired item means, resampling independent clusters"
                     if a.mode == "cluster-interaction" else
                     "ratio of expected cluster-average wrong to accepted fractions; independent clusters, simultaneous Hoeffding bounds"
                     if a.mode == "cluster-risk-bound" else "equal-weight observation mean/difference; full clusters resampled when declared"
                     if a.mode in {"mean", "paired", "cluster-paired"} else "pooled descriptive diagnostic"),
    }
    with tempfile.TemporaryDirectory(dir=a.output.parent) as td:
        f = Path(td) / "data"
        f.write_bytes(payload)
        m = Path(td) / "receipt"
        m.write_text(json.dumps(meta, default=str, indent=2) + "\n", encoding="utf-8")
        os.link(f, a.output)
        try:
            os.link(m, receipt)
        except OSError:
            a.output.unlink()
            raise
    print(json.dumps({"status": "saved", "rows": len(out), "output": str(a.output)}))


if __name__ == "__main__":
    main()
