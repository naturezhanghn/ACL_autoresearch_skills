#!/usr/bin/env python3
"""Prospective design for paired binary correctness, one independent pair per item.

Evaluate a declared grid under the exact conditional two-sided McNemar test.
Power here counts only a rejection in the prespecified positive direction.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

try:
    import numpy as np
    from scipy.stats import binom
except ImportError:
    raise SystemExit("Install NumPy and SciPy in the analysis environment.")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "duplicate field")
    return obj


def valid_number(x):
    return type(x) in (int, float) and math.isfinite(x)


def probability(x):
    return valid_number(x) and 0 < x < 1


def resource(costs, fields):
    need(isinstance(costs, dict) and set(costs) == fields, "match the declared resource columns")
    for k, v in costs.items():
        need(valid_number(v) and v >= 0 and round(v, 6) == v, "use nonnegative costs with up to six decimals")
        if k in ("predictions", "annotations", "api_calls", "tokens"):
            need(type(v) is int, "count resources require integers")
    return costs


def critical_wins(m, tail):
    # The first integer k with Pr{Binomial(m, 1/2) >= k} <= tail.
    k = binom.isf(tail, m, .5).astype(np.int64) + 1
    k = np.where(binom.sf(k - 1, m, .5) > tail, k + 1, k)
    k = np.where(binom.sf(k - 2, m, .5) <= tail, k - 1, k)
    need(np.all((k > m / 2) & (k <= m + 1)) and
         np.all(binom.sf(k - 1, m, .5) <= tail) and
         np.all(binom.sf(k - 2, m, .5) > tail), "numerical error in exact critical values")
    return k


def positive_power(n, discordance, gain, critical):
    # M is the number of discordances. Conditional wins W|M follow a binomial
    # with probability (q + delta)/(2q). Integrate over M, including M=0.
    m = np.arange(n + 1)
    mass = binom.pmf(m, n, discordance)
    p = (1 + gain / discordance) / 2
    need(abs(np.sum(mass) - 1) < 1e-9, "unstable binomial probabilities")
    value = float(np.sum(mass * binom.sf(critical[:n+1] - 1, m, p)))
    need(math.isfinite(value) and 0 <= value <= 1 + 1e-9, "invalid power")
    return min(1.0, value)


def design(spec):
    fields = {"estimand", "unit", "alpha", "target_joint_power", "grid", "comparisons", "caps", "fixed", "per_item"}
    need(isinstance(spec, dict) and set(spec) == fields, "missing or unknown design fields")
    need(spec["estimand"] == "independent_paired_accuracy", "requires one independent binary pair per item")
    need(isinstance(spec["unit"], str) and spec["unit"].strip(), "state the independent unit")
    grid = spec["grid"]
    need(isinstance(grid, list) and grid and all(type(n) is int and n > 0 for n in grid)
         and grid == sorted(set(grid)), "grid must be increasing positive integers")
    comparisons = spec["comparisons"]
    need(isinstance(comparisons, list) and comparisons, "specify all primary comparisons")
    alpha, target = spec["alpha"], spec["target_joint_power"]
    need(probability(alpha) and probability(target) and alpha / len(comparisons) >= 1e-9, "invalid alpha or target")
    caps = spec["caps"]
    need(isinstance(caps, dict) and caps and set(caps) <= {
        "predictions", "annotations", "api_calls", "tokens", "gpu_seconds", "cpu_seconds",
        "expert_minutes", "cost_usd"}, "declare recognized resource limits")
    names = set(caps)
    resource(caps, names)
    fixed, variable = (resource(spec[k], names) for k in ("fixed", "per_item"))
    need(any(variable.values()), "include variable cost")
    seen = set()
    work = 0
    for c in comparisons:
        need(isinstance(c, dict) and set(c) == {"name", "gain_pp", "discordance"}, "invalid comparison")
        name, gain, qs = c["name"], c["gain_pp"], c["discordance"]
        need(isinstance(name, str) and name.strip() and name not in seen, "use unique comparison aliases")
        seen.add(name)
        need(valid_number(gain) and 0 < gain <= 100, "state a positive accuracy difference in percentage points")
        need(isinstance(qs, list) and qs and all(valid_number(q) and gain / 100 <= q <= 1 for q in qs)
             and len(qs) == len(set(qs)), "discordance is a probability at least as large as the absolute gain")
        work += sum(grid) * len(qs)
    need(work <= 10_000_000, "use a smaller grid for this exact calculation")
    part = alpha / len(comparisons)
    critical = critical_wins(np.arange(grid[-1] + 1), part / 2)
    rows, feasible = [], []
    for n in grid:
        cost = resource({k: round(fixed[k] + n * variable[k], 6) for k in sorted(names)}, names)
        over = [k for k in cost if cost[k] > caps[k]]
        details, failures = [], []
        for c in comparisons:
            powers = [positive_power(n, q, c["gain_pp"] / 100, critical) for q in c["discordance"]]
            details.append(dict(**c, directional_power=powers, worst=min(powers)))
            failures.append(1 - min(powers))
        bound = max(0., 1 - math.fsum(failures))
        ok = not over and bound >= target
        rows.append(dict(n=n, costs=cost, over=over, comparisons=details, joint_lower_bound=bound, eligible=ok))
        if ok:
            feasible.append(n)
    return dict(status="GRID_OPTION" if feasible else "NO_GRID_OPTION", unit=spec["unit"],
                smallest_feasible_grid_n=feasible[0] if feasible else None,
                alpha_per_two_sided_test=part, target_joint_power=target, grid=rows,
                scope="Prospective assumptions only. Requires one independent paired decision per item. "
                      "Conditional on fitted models. A grid option is not evidence or authorization.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plan", required=True, type=Path)
    args = cli.parse_args()
    try:
        raw = args.plan.read_bytes()
        report = design(json.loads(raw, object_pairs_hook=unique))
        report["plan_sha256"] = hashlib.sha256(raw).hexdigest()
    except (ValueError, OSError, TypeError, OverflowError, MemoryError) as exc:
        msg = str(exc) if type(exc) is ValueError else "invalid input"
        print(json.dumps(dict(status="INVALID", errors=[msg])))
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if report["status"] == "GRID_OPTION" else 3


if __name__ == "__main__":
    raise SystemExit(main())
