#!/usr/bin/env python3
"""Validate a mathematical derivation contract before it enters the paper."""

from __future__ import annotations

import argparse
import hashlib
import math
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
ASSUMPTION_SOURCES = {"paper", "data", "standard", "inferred", "empirical"}
CHECK_TYPES = {
    "symbolic", "numeric", "gradient", "boundary", "monotonicity",
    "dimensional", "complexity", "limit",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def resolve(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def check_derivation(spec: dict[str, Any], root: Path, strict: bool) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    for field in ("title", "problem"):
        if not str(spec.get(field, "")).strip():
            errors.append(f"missing {field}")

    symbols = spec.get("symbols")
    if not isinstance(symbols, list) or not symbols:
        errors.append("symbols must be non-empty")
        symbols = []
    symbol_names: set[str] = set()
    for index, symbol in enumerate(symbols, start=1):
        if not isinstance(symbol, dict):
            errors.append(f"symbols[{index}] must be an object")
            continue
        name = str(symbol.get("symbol", "")).strip()
        if not name:
            errors.append(f"symbols[{index}] missing symbol")
            continue
        if name in symbol_names:
            errors.append(f"duplicate symbol: {name}")
        symbol_names.add(name)
        for field in ("meaning", "type", "domain"):
            if not str(symbol.get(field, "")).strip():
                errors.append(f"symbol {name} missing {field}")

    assumptions = spec.get("assumptions")
    if not isinstance(assumptions, list) or not assumptions:
        errors.append("assumptions must be non-empty")
        assumptions = []
    assumption_ids: set[str] = set()
    for index, assumption in enumerate(assumptions, start=1):
        if not isinstance(assumption, dict):
            errors.append(f"assumptions[{index}] must be an object")
            continue
        aid = str(assumption.get("id", "")).strip()
        if not aid:
            errors.append(f"assumptions[{index}] missing id")
            continue
        if aid in assumption_ids:
            errors.append(f"duplicate assumption id: {aid}")
        assumption_ids.add(aid)
        if assumption.get("source") not in ASSUMPTION_SOURCES:
            errors.append(f"{aid}: invalid source")
        for field in ("statement", "why_needed", "if_false", "test"):
            if not str(assumption.get(field, "")).strip():
                errors.append(f"{aid}: missing {field}")

    derivations = spec.get("derivations")
    if not isinstance(derivations, list) or not derivations:
        errors.append("derivations must be non-empty")
        derivations = []
    derivation_ids: set[str] = set()
    for index, derivation in enumerate(derivations, start=1):
        if not isinstance(derivation, dict):
            errors.append(f"derivations[{index}] must be an object")
            continue
        did = str(derivation.get("id", "")).strip()
        if not did:
            errors.append(f"derivations[{index}] missing id")
            continue
        if did in derivation_ids:
            errors.append(f"duplicate derivation id: {did}")
        derivation_ids.add(did)
        for field in ("claim", "result", "scope", "falsification"):
            if not str(derivation.get(field, "")).strip():
                errors.append(f"{did}: missing {field}")
        steps = derivation.get("steps")
        if not isinstance(steps, list) or not steps:
            errors.append(f"{did}: steps must be non-empty")
            continue
        for step_index, step in enumerate(steps, start=1):
            if not isinstance(step, dict):
                errors.append(f"{did}: step[{step_index}] must be an object")
                continue
            for field in ("equation", "justification"):
                if not str(step.get(field, "")).strip():
                    errors.append(f"{did}: step[{step_index}] missing {field}")

    checks = spec.get("checks")
    if not isinstance(checks, list) or not checks:
        errors.append("checks must be non-empty")
        checks = []
    check_types: set[str] = set()
    check_ids: set[str] = set()
    for index, check in enumerate(checks, start=1):
        if not isinstance(check, dict):
            errors.append(f"checks[{index}] must be an object")
            continue
        cid = str(check.get("id", "")).strip()
        if not cid:
            errors.append(f"checks[{index}] missing id")
            continue
        if cid in check_ids:
            errors.append(f"duplicate check id: {cid}")
        check_ids.add(cid)
        kind = check.get("type")
        if kind not in CHECK_TYPES:
            errors.append(f"{cid}: invalid check type")
        else:
            check_types.add(kind)
        if not str(check.get("description", "")).strip():
            errors.append(f"{cid}: missing description")
        artifact = check.get("artifact")
        if isinstance(artifact, str) and artifact and not resolve(root, artifact).exists():
            errors.append(f"{cid}: artifact not found: {artifact}")
    if not check_types & {"symbolic", "numeric", "gradient", "boundary", "monotonicity"}:
        warnings.append("no symbolic/numeric/gradient/boundary/monotonicity check")
    if strict and len(check_types) < 2:
        errors.append("strict mode needs at least two check types")

    math_results_path = spec.get("math_results_path", "logs/derivation/checks.json")
    if strict:
        if not isinstance(math_results_path, str) or not math_results_path:
            errors.append("strict mode requires math_results_path")
        else:
            math_results_file = resolve(root, math_results_path)
            if not math_results_file.exists():
                errors.append(f"math results not found: {math_results_path}")
            else:
                try:
                    math_results = json.loads(math_results_file.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError) as exc:
                    errors.append(f"invalid math results: {exc}")
                    math_results = {}
                if math_results.get("verdict") != "PASS":
                    errors.append("executable math checks have not passed")
                result_ids = {
                    row.get("id") for row in math_results.get("checks", [])
                    if isinstance(row, dict) and row.get("passed") is True
                }
                if not set(check_ids) <= result_ids:
                    errors.append("not every declared math check has a passing saved result")

    sensitivity = spec.get("assumption_sensitivity")
    if not isinstance(sensitivity, dict):
        if strict:
            errors.append("strict mode requires assumption_sensitivity")
        else:
            warnings.append("assumption_sensitivity is not documented")
    else:
        for field in ("ambiguity", "quick_check", "chosen", "why_chosen", "marginal_effect"):
            if not str(sensitivity.get(field, "")).strip():
                errors.append(f"assumption_sensitivity missing {field}")
        interpretations = sensitivity.get("interpretations")
        if not isinstance(interpretations, list) or len(interpretations) < 2:
            errors.append("assumption_sensitivity needs at least two interpretations")

    formula_map = spec.get("formula_code_map")
    mapped_formulas: set[str] = set()
    if not isinstance(formula_map, list):
        if strict:
            errors.append("strict mode requires formula_code_map")
        else:
            warnings.append("formula_code_map is not documented")
        formula_map = []
    for index, mapping in enumerate(formula_map, start=1):
        if not isinstance(mapping, dict):
            errors.append(f"formula_code_map[{index}] must be an object")
            continue
        formula_id = str(mapping.get("formula_id", "")).strip()
        if formula_id not in derivation_ids:
            errors.append(f"formula_code_map[{index}] unknown formula_id: {formula_id}")
        else:
            mapped_formulas.add(formula_id)
        code_path = mapping.get("code_path")
        if not isinstance(code_path, str) or not code_path:
            errors.append(f"formula_code_map[{index}] missing code_path")
        elif not resolve(root, code_path).exists():
            errors.append(f"formula_code_map[{index}] code_path not found: {code_path}")
        if not str(mapping.get("function", "")).strip():
            errors.append(f"formula_code_map[{index}] missing function")
        linked_checks = mapping.get("checks", [])
        if linked_checks is not None:
            if not isinstance(linked_checks, list):
                errors.append(f"formula_code_map[{index}] checks must be a list")
            else:
                for check_id in linked_checks:
                    if check_id not in check_ids:
                        errors.append(f"formula_code_map[{index}] unknown check: {check_id}")
    if strict:
        missing_mappings = sorted(derivation_ids - mapped_formulas)
        if missing_mappings:
            errors.append(f"strict mode missing formula-code mappings: {missing_mappings}")

    verifications = spec.get("experiment_verifications")
    if strict:
        if not isinstance(verifications, list):
            errors.append("strict mode requires experiment_verifications")
            verifications = []
        verified: set[str] = set()
        for index, item in enumerate(verifications, start=1):
            if not isinstance(item, dict):
                errors.append(f"experiment_verifications[{index}] must be an object")
                continue
            did = item.get("derivation_id")
            if did not in derivation_ids:
                errors.append(f"experiment_verifications[{index}]: unknown derivation_id {did}")
            else:
                verified.add(did)
            for field in ("prediction", "artifact", "run_id", "result_path", "dataset", "paper_location"):
                if not str(item.get(field, "")).strip():
                    errors.append(f"experiment_verifications[{index}]: missing {field}")
            artifact = item.get("artifact")
            if isinstance(artifact, str) and artifact:
                artifact_path = resolve(root, artifact)
                if not artifact_path.exists():
                    errors.append(f"experiment verification artifact not found: {artifact}")
                elif artifact_path.stat().st_size == 0:
                    errors.append(f"experiment verification artifact is empty: {artifact}")
                elif artifact_path.suffix == ".json":
                    try:
                        evidence = json.loads(artifact_path.read_text(encoding="utf-8"))
                    except json.JSONDecodeError as exc:
                        errors.append(f"invalid experiment verification JSON: {artifact}: {exc}")
                        continue
                    target: Any = evidence
                    for component in str(item.get("result_path", "")).split("."):
                        if isinstance(target, dict) and component in target:
                            target = target[component]
                        else:
                            target = None
                            break
                    if target is None:
                        errors.append(f"{did}: result_path not found in {artifact}")
                    elif target is False:
                        errors.append(f"{did}: saved experiment verification failed")
                    elif target is True:
                        if not isinstance(target, bool) and not isinstance(target, (int, float)):
                            errors.append(f"{did}: result_path must identify a saved numeric observation, not only true")
                    elif not isinstance(target, (int, float)) or isinstance(target, bool):
                        errors.append(f"{did}: result_path must identify a finite numeric observation")
                    elif not math.isfinite(float(target)):
                        errors.append(f"{did}: saved experiment observation is not finite")
        missing = sorted(derivation_ids - verified)
        if missing:
            errors.append(f"derivations without experiment verification: {missing}")

    for field in ("report_path", "verification_report_path"):
        value = spec.get(field)
        if not isinstance(value, str) or not value:
            if strict:
                errors.append(f"strict mode requires {field}")
        elif not resolve(root, value).exists():
            errors.append(f"{field} not found: {value}")

    locations = spec.get("paper_locations")
    if not isinstance(locations, dict):
        errors.append("paper_locations must be an object")
    else:
        for field in ("body", "appendix"):
            if not isinstance(locations.get(field), list):
                errors.append(f"paper_locations.{field} must be a list")
        if not locations.get("body") and not locations.get("appendix"):
            errors.append("at least one paper location is required")
        if strict and not locations.get("body"):
            errors.append("strict mode requires a body location")
        if strict and not locations.get("experiments"):
            errors.append("strict mode requires an Experiments verification location")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "root": str(root),
        "verdict": verdict,
        "symbol_count": len(symbol_names),
        "assumption_count": len(assumption_ids),
        "derivation_count": len(derivation_ids),
        "check_count": len(check_ids),
        "check_types": sorted(check_types),
        "errors": errors,
        "warnings": warnings,
        "note": "PASS checks the derivation contract; it does not prove mathematical correctness.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a derivation specification")
    p_check.add_argument("--spec", required=True)
    p_check.add_argument("--root", default=".")
    p_check.add_argument("--strict", action="store_true")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    payload = check_derivation(
        load_structured(Path(args.spec).expanduser().resolve()), root, args.strict
    )
    payload["source_sha256"] = hashlib.sha256(Path(args.spec).expanduser().resolve().read_bytes()).hexdigest()
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
