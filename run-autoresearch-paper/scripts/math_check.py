#!/usr/bin/env python3
"""Run symbolic, numeric, gradient, boundary, monotonicity, and limit checks."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured

try:
    import sympy as sp
except ImportError:  # pragma: no cover - optional dependency guard
    sp = None


SCHEMA_VERSION = "1.0"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def parse_expr(value: Any) -> Any:
    if sp is None:
        raise RuntimeError("SymPy is required for math_check.py")
    return sp.sympify(str(value), locals={})


def numeric_value(value: Any) -> float:
    number = float(sp.N(value))
    if not math.isfinite(number):
        raise ValueError("value is not finite")
    return number


def close(observed: float, expected: float, tolerance: float) -> bool:
    return abs(observed - expected) <= tolerance * max(1.0, abs(expected), abs(observed))


def substitution_map(raw: Any) -> dict[Any, Any]:
    if not isinstance(raw, dict) or not raw:
        raise ValueError("substitutions/point must be a non-empty object")
    return {sp.Symbol(str(key)): sp.sympify(value) for key, value in raw.items()}


def run_one(check: dict[str, Any]) -> dict[str, Any]:
    kind = check.get("type")
    tolerance = float(check.get("tolerance", 1e-8))
    if tolerance <= 0:
        raise ValueError("tolerance must be positive")
    result: dict[str, Any] = {"id": check.get("id"), "type": kind}
    if kind == "symbolic":
        lhs = parse_expr(check.get("lhs"))
        rhs = parse_expr(check.get("rhs"))
        difference = sp.simplify(lhs - rhs)
        result.update({"difference": str(difference), "passed": difference == 0})
        return result
    if kind == "numeric":
        expr = parse_expr(check.get("expression"))
        substitutions = substitution_map(check.get("variables"))
        observed = numeric_value(expr.subs(substitutions))
        expected = numeric_value(parse_expr(check.get("expected")))
        result.update({"observed": observed, "expected": expected,
                       "passed": close(observed, expected, tolerance)})
        return result
    if kind == "boundary":
        expr = parse_expr(check.get("expression"))
        substitutions = substitution_map(check.get("substitutions"))
        observed = numeric_value(expr.subs(substitutions))
        expected = numeric_value(parse_expr(check.get("expected")))
        result.update({"observed": observed, "expected": expected,
                       "passed": close(observed, expected, tolerance)})
        return result
    if kind == "gradient":
        expr = parse_expr(check.get("expression"))
        variables_raw = check.get("variables")
        if not isinstance(variables_raw, list) or not variables_raw:
            raise ValueError("gradient variables must be a non-empty list")
        variables = [sp.Symbol(str(v)) for v in variables_raw]
        point = substitution_map(check.get("point"))
        if set(point) != set(variables):
            raise ValueError("gradient point must define exactly the listed variables")
        analytic = [sp.diff(expr, var).subs(point) for var in variables]
        step = float(check.get("step", 1e-5))
        finite = []
        for var in variables:
            plus = dict(point)
            minus = dict(point)
            plus[var] = plus[var] + sp.Rational(str(step))
            minus[var] = minus[var] - sp.Rational(str(step))
            finite.append(
                (expr.subs(plus) - expr.subs(minus)) / (2 * sp.Rational(str(step)))
            )
        differences = [abs(numeric_value(a - f)) for a, f in zip(analytic, finite)]
        passed = all(
            diff <= tolerance * max(1.0, abs(numeric_value(a)))
            for diff, a in zip(differences, analytic)
        )
        result.update({
            "analytic": [str(sp.simplify(x)) for x in analytic],
            "finite_difference": [str(sp.simplify(x)) for x in finite],
            "differences": differences,
            "passed": passed,
        })
        return result
    if kind == "monotonicity":
        expr = parse_expr(check.get("expression"))
        variable = sp.Symbol(str(check.get("variable")))
        interval = check.get("interval")
        if not isinstance(interval, list) or len(interval) != 2:
            raise ValueError("monotonicity interval must be [low, high]")
        low, high = map(float, interval)
        direction = check.get("direction")
        if direction not in {"increasing", "decreasing"}:
            raise ValueError("monotonicity direction must be increasing or decreasing")
        derivative = sp.diff(expr, variable)
        samples = []
        for index in range(21):
            x = low + (high - low) * index / 20
            value = numeric_value(derivative.subs(variable, x))
            samples.append(value)
        passed = all(v >= -tolerance for v in samples) if direction == "increasing" else all(
            v <= tolerance for v in samples
        )
        result.update({"direction": direction, "sample_min": min(samples),
                       "sample_max": max(samples), "passed": passed})
        return result
    if kind in {"limit", "complexity"}:
        expr = parse_expr(check.get("expression"))
        variable = sp.Symbol(str(check.get("variable", "n")))
        point = sp.sympify(str(check.get("point", "oo")))
        observed = sp.limit(expr, variable, point)
        expected = parse_expr(check.get("expected"))
        difference = sp.simplify(observed - expected)
        result.update({"observed": str(observed), "expected": str(expected),
                       "passed": difference == 0})
        return result
    raise ValueError(f"unsupported check type: {kind}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="run a math check specification")
    p_check.add_argument("--spec", required=True)
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    spec = load_structured(Path(args.spec).expanduser().resolve())
    checks = spec.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("checks must be a non-empty list")
    rows = []
    for check in checks:
        try:
            rows.append(run_one(check))
        except Exception as exc:
            rows.append({"id": check.get("id") if isinstance(check, dict) else None,
                         "type": check.get("type") if isinstance(check, dict) else None,
                         "passed": False, "error": f"{type(exc).__name__}: {exc}"})
    passed = all(row.get("passed") is True for row in rows)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "verdict": "PASS" if passed else "FAIL",
        "checks": rows,
        "note": "A finite set of checks is necessary but not a proof of generality.",
    }
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
