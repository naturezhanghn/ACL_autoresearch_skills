#!/usr/bin/env python3
"""Report experiment-scale readiness as advisory warnings unless --strict is set."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from contract_lib import load_structured
from pdf_layout import gate_value
from research_design import diagnostic_design


def inspect_spec(spec: dict, strict: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(spec, dict):
        raise ValueError("experiment matrix must be an object")
    paper_type = spec.get("paper_type")
    if paper_type not in {"long", "short"}:
        errors.append("paper_type must be long or short")
        paper_type = "long"
    try:
        design = diagnostic_design(spec)
    except (ValueError, TypeError) as exc:
        return {"verdict": "BLOCKED", "errors": [str(exc)], "warnings": [], "summary": {}}
    if spec.get("contribution_track") in {"formal", "qualitative"}:
        from check_scientific_scale import scoped_study
        return scoped_study(spec, spec.get("paper_type"), root=None)
    datasets = spec.get("datasets") if isinstance(spec.get("datasets"), list) else []
    models = spec.get("models") if isinstance(spec.get("models"), list) else []
    baselines = spec.get("baselines") if isinstance(spec.get("baselines"), list) else []
    if not datasets:
        errors.append("datasets must be a non-empty list")
    if not models:
        errors.append("models must be a non-empty list")
    if not baselines:
        warnings.append("no measured baseline is declared")
    if paper_type == "long" and not design:
        minimum = int(gate_value("scientific_scale", "long_min_benchmarks", 2))
        ids = {d.get("benchmark_id", d.get("name")) for d in datasets if isinstance(d, dict)}
        if len(ids) < minimum:
            warnings.append(f"long paper has {len(ids)} benchmark(s); target is at least {minimum}")
        if not any(d.get("data_realism") in {"natural", "mixed"} for d in datasets if isinstance(d, dict)):
            warnings.append("long paper lacks a declared natural or mixed evaluation split")
    for dataset in datasets:
        if not isinstance(dataset, dict):
            errors.append("each dataset must be an object")
            continue
        n = dataset.get("evaluated_n")
        total = dataset.get("split_total")
        if isinstance(n, int) and isinstance(total, int) and total > 0:
            fraction = float(gate_value("scientific_scale", "full_split_fraction", .9))
            floor = int(gate_value("scientific_scale", "full_split_min_items", 2000))
            if n < fraction * total and n < floor and not dataset.get("compute_cap_justification"):
                warnings.append(f"{dataset.get('name', 'dataset')}: justify the evaluated subset")
    modern_tiers = {"modern_pretrained_llm", "pretrained_transformer"}
    if not design and not any(isinstance(m, dict) and m.get("model_tier") in modern_tiers for m in models):
        warnings.append("no modern pretrained Transformer/LLM is declared")
    readers = {
        str(m.get("family")) for m in models
        if isinstance(m, dict) and m.get("role") in {"reader", "evaluated"} and m.get("family")
    }
    if not design and (spec.get("upstream_only") is True or (
        any(isinstance(m, dict) and m.get("role") == "ranker" for m in models) and len(readers) < 2
    )):
        warnings.append("downstream task closure needs two reader families")
    if paper_type == "long" and spec.get("contribution_track") == "method":
        if not any(isinstance(b, dict) and b.get("kind") in {"closest_published", "strong_non_trivial"} for b in baselines):
            warnings.append("long method paper lacks a measured nontrivial or closest comparator")
    if strict:
        errors.extend(warnings)
        warnings = []
    return {
        "verdict": "BLOCKED" if errors else ("WARN" if warnings else "PASS"),
        "paper_type": paper_type,
        "errors": errors,
        "warnings": warnings,
        "summary": {"datasets": len(datasets), "models": len(models), "reader_families": len(readers)},
        "note": "Advisory scale report; final evidence still requires check_scientific_scale.py with --verify-dir.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--strict", action="store_true", help="Promote scale warnings to blocking errors")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_spec(load_structured(args.spec), args.strict)
    except (OSError, ValueError, RuntimeError) as exc:
        result = {"verdict": "BLOCKED", "errors": [str(exc)], "warnings": [], "summary": {}}
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 3 if result["verdict"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
