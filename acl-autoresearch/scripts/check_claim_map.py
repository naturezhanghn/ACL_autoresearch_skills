#!/usr/bin/env python3
"""Validate a paper claim map against saved evidence."""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured
import result_sentence


SCHEMA_VERSION = "1.0"
CLAIM_TYPES = {"headline", "supporting", "table_only"}
WORDING_STRENGTHS = {
    "proof", "consistent_results", "controlled_experiment",
    "single_setting", "explanation",
}
CLAIM_STATUSES = {"supported", "partial", "unsupported", "todo"}
EVIDENCE_KINDS = {"experiment", "table", "figure", "derivation", "proof", "analysis"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def resolve_path(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


# Bare integers can be years, sample counts, model sizes or section numbers. Bind
# displayed rates, point differences and decimals, leaving context to the reviewer.
DISPLAY_NUMBER = re.compile(
    r"(?<![a-z0-9_.+-])([+-]?(?:\d+(?:\.\d+)?|\.\d+))"
    r"(?:\s*(%|percentage points?\b|pp\b|个百分点|percent\b))?(?![a-z0-9_]|\.\d)", re.I
)


def reported_numbers(text):
    """Preserve order: exchanging the candidate and comparator is a consequential edit."""
    values = []
    text = text.replace(r"\%", "%").replace("−", "-").replace("％", "%")
    num = r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)"
    # A suffix can scope both endpoints of a printed interval.
    text = re.sub(rf"\[({num})\s*,\s*({num})\]\s*(percentage points?\b|pp\b|%|个百分点)",
                  r"[\1 \3, \2 \3]", text, flags=re.I)
    text = re.sub(rf"({num})\s+to\s+({num})\s*(percentage points?\b|pp\b|%)",
                  r"\1 \3 to \2 \3", text, flags=re.I)
    for match in DISPLAY_NUMBER.finditer(text):
        raw, unit = match.groups()
        kind = ("decimal" if not unit else "percent" if unit.lower() in {"%", "percent"}
                else "percentage_points")
        if kind != "decimal" or "." in raw:
            values.append((Decimal(raw), kind, len(raw.partition(".")[2])))
    return values


def display_value(path, item):
    """Return the exact rounded value and display unit for a typed result field."""
    source = load_structured(path)
    fmt = item["display"]
    places, unit = fmt["decimals"], fmt["unit"]
    if type(places) is not int or not 0 <= places <= 9 or unit not in {"decimal", "percent", "percentage_points"}:
        raise ValueError("invalid display unit or decimal precision")
    for field in ("run_id", "split", "metric", "method"):
        if not isinstance(item.get(field), str) or not item[field].strip() or item[field] != source.get(field):
            raise ValueError(f"evidence {field} mismatch")
    loc = item["json_path"]
    other = item.get("comparator")
    row = source
    scoped = "condition" in item or "dataset" in item
    if scoped:
        if not all(isinstance(item.get(k), str) and item[k].strip() for k in ("dataset", "condition")):
            raise ValueError("identify both the dataset and the condition")
        row = source["conditions"][item["dataset"]][item["condition"]]
    if other is not None and (not isinstance(other, str) or not other or other == item["method"] or
                              (other not in row["paired"] if scoped else other != source.get("comparator"))):
        raise ValueError("wrong comparator")
    if loc == "scores." + item["method"] or (other and loc == "scores." + other):
        if unit == "percentage_points":
            raise ValueError("an absolute score cannot be a point gain")
        value = row["scores"][loc.removeprefix("scores.")]
    elif loc.startswith("deltas."):
        other = item["comparator"]
        if not other or loc != "deltas." + other or unit == "percent":
            raise ValueError("wrong comparator or unit for a paired difference")
        value = row["deltas"][other]
        expected = Decimal(str(row["scores"][item["method"]])) - Decimal(str(row["scores"][other]))
        if abs(Decimal(str(value)) - expected) > Decimal("1e-9"):
            raise ValueError("difference disagrees with method and comparator")
    elif scoped and other and loc in ("paired.low", "paired.high") and unit != "percent":
        value = row["paired"][other][loc.split(".")[1]]
    elif not scoped and loc.startswith("intervals.") and other and unit != "percent":
        dataset, endpoint = loc.removeprefix("intervals.").rsplit(".", 1)
        value = source["intervals"][dataset][{"low": 0, "high": 1}[endpoint]]
    elif loc == "confidence" and unit == "percent":
        value = row["paired"][item["comparator"]]["confidence"] if scoped else source["confidence"]
        if not 0 < value < 1:
            raise ValueError("confidence must be a fraction")
    elif not scoped and loc == "value" and unit != "percentage_points":
        value = source["value"]
    else:
        raise ValueError("select a named score, paired difference, interval endpoint, confidence or scalar value")
    if type(value) not in (float, int) or not Decimal(str(value)).is_finite():
        raise ValueError("result is not a finite number")
    base = "fraction" if loc == "confidence" else source["unit"]
    if base not in {"fraction", "percent", "decimal"} or (base == "decimal" and unit != "decimal"):
        raise ValueError("incompatible source and display units")
    if base == "percent" and unit == "decimal":
        raise ValueError("use percent or percentage_points for a source already on a 0–100 scale")
    factor = 100 if base == "fraction" and unit != "decimal" else 1
    shown = (Decimal(str(value)) * factor).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    if unit == "decimal" and places == 0:
        raise ValueError("use at least one decimal place to distinguish scores from counts")
    return shown, unit, places


def check_claim_map(spec: dict[str, Any], root: Path, strict: bool) -> dict[str, Any]:
    claims = spec.get("claims")
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(claims, list) or not claims:
        errors.append("claims must be a non-empty list")
        claims = []
    seen: set[str] = set()
    checked = []
    generated, manual = [], []
    if "brief_format" in spec and spec["brief_format"] != result_sentence.FORMAT:
        errors.append("unrecognized result brief format")
    for index, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            errors.append(f"claim[{index}] must be an object")
            continue
        cid = str(claim.get("id", "")).strip()
        if not cid:
            errors.append(f"claim[{index}] missing id")
            continue
        if cid in seen:
            errors.append(f"duplicate claim id: {cid}")
        seen.add(cid)
        text = claim.get("text")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{cid}: missing text")
            text = ""
        if "[TODO" in text.upper() and strict:
            errors.append(f"{cid}: TODO remains in strict mode")
        elif "[TODO" in text.upper():
            warnings.append(f"{cid}: TODO remains")
        if claim.get("type") not in CLAIM_TYPES:
            errors.append(f"{cid}: invalid type")
        if claim.get("wording_strength") not in WORDING_STRENGTHS:
            errors.append(f"{cid}: invalid wording_strength")
        if claim.get("status") not in CLAIM_STATUSES:
            errors.append(f"{cid}: invalid status")
        if claim.get("status") == "unsupported":
            errors.append(f"{cid}: unsupported claim")
        if claim.get("status") == "todo" and strict:
            errors.append(f"{cid}: todo claim in strict mode")
        elif claim.get("status") == "todo":
            warnings.append(f"{cid}: todo claim")
        if claim.get("wording_strength") == "single_setting" and not str(claim.get("scope", "")).strip():
            warnings.append(f"{cid}: single_setting claim has no scope")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{cid}: evidence must be non-empty")
            continue
        typed = "result_sentence" in claim
        if spec.get("brief_format") == result_sentence.FORMAT and not typed:
            errors.append(f"{cid}: missing result_sentence in generated brief")
        # A typed sentence is checked in full, including model names which may contain decimals.
        remaining = [] if typed else reported_numbers(text)
        bound = []
        measured = False
        for ev_index, item in enumerate(evidence, start=1):
            if not isinstance(item, dict):
                errors.append(f"{cid}: evidence[{ev_index}] must be an object")
                continue
            path_value = item.get("path")
            if not isinstance(path_value, str) or not path_value:
                errors.append(f"{cid}: evidence[{ev_index}] missing path")
                continue
            path = resolve_path(root, path_value)
            if not path.is_file() or (strict and not path.resolve().is_relative_to(root.resolve())):
                errors.append(f"{cid}: evidence not found: {path_value}")
                continue
            if item.get("kind") is not None and item.get("kind") not in EVIDENCE_KINDS:
                errors.append(f"{cid}: invalid evidence kind {item.get('kind')!r}")
            if item.get("metric") and not str(item.get("run_id", "")).strip():
                warnings.append(f"{cid}: metric evidence has no run_id")
            measured |= bool(item.get("metric") or item.get("kind") not in ("proof", "derivation"))
            if "display" in item:
                try:
                    key = display_value(path, item)
                    if not typed and (not remaining or remaining[0] != key):
                        raise ValueError(f"expected {key[0]} ({key[1]}) from {item['json_path']} next in the claim")
                    if not typed:
                        remaining.pop(0)
                    bound.append(key)
                    checked.append({"id": cid, "path": path_value, "json_path": item["json_path"],
                                    "value": str(key[0]), "unit": key[1],
                                    **{k: item[k] for k in ("dataset", "condition", "comparator") if k in item},
                                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
                except (OSError, RuntimeError, TypeError, ValueError, AttributeError, KeyError, ArithmeticError) as exc:
                    errors.append(f"{cid}: cannot bind displayed result: {exc}")
        if typed:
            try:
                expected = result_sentence.render(claim["result_sentence"], evidence, bound)
                if text != expected:
                    raise ValueError("text differs from the linked result. Regenerate and check labels, order and units")
                generated.append(cid)
            except (TypeError, ValueError, KeyError, AttributeError, ArithmeticError) as exc:
                errors.append(f"{cid}: cannot verify result sentence: {exc}")
        elif bound:
            manual.append(cid)
        if measured and remaining and claim.get("status") in ("supported", "partial"):
            (errors if strict else warnings).append(f"{cid}: bind each displayed rate or decimal to a result field")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "root": str(root),
        "verdict": verdict,
        "claim_count": len(seen),
        "checked_numbers": checked,
        "verified_result_sentences": generated,
        "manual_semantic_review": manual,
        "errors": errors,
        "warnings": warnings,
        "note": "Inspect the interpretation in context. Free prose with linked numbers still needs semantic review.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check a claim map")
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
    payload = check_claim_map(
        load_structured(Path(args.spec).expanduser().resolve()), root, args.strict
    )
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
