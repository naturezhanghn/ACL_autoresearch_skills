#!/usr/bin/env python3
"""Report a descriptive local evidence rubric for projects passing the scientific profile."""
import argparse
import json
from pathlib import Path

from check_scientific_scale import evaluate_matrix, infer_matrix_from_idea_dir, load_structured
from pdf_layout import gate_value


def score_spec(spec, verify_dir=None):
    gate = evaluate_matrix(spec, verify_dir=verify_dir)
    report = {"scale_gate_verdict": gate["verdict"], "scale_gate_errors": gate["errors"],
              "scale_gate_warnings": gate["warnings"], "scores": None}
    if gate["verdict"] != "PASS":
        return report
    if "diagnostic_design" in spec:
        report["interpretation"] = "A bounded diagnostic is judged by its controlled contrasts and stated scope."
        report["diagnostic_scope"] = gate["summary"]["claim_scope"]
        return report
    if gate["contribution_track"] in {"formal", "qualitative"}:
        report["interpretation"] = "This empirical rubric does not score formal or qualitative studies."
        return report
    summary = gate["summary"]
    datasets, models = spec["datasets"], spec["models"]
    audit = spec.get("human_or_witness_audit", {})
    method = spec.get("proposed_method", {})
    settings = {d.get("setting") for d in datasets}
    diverse = len({d.get("benchmark_id", d["name"]) for d in datasets}) >= 2 or len(settings - {None}) >= 2
    modern = bool(summary["modern_pretrained_count"])
    gain = summary["relative_gain_pct"]
    simple_win = gain is not None and gain > 0
    published_win = method.get("beats_closest_published") is True and simple_win
    motivation = 7.5 + .5 * diverse + .5 * (modern and published_win) + .5 * bool({"ood_holdout", "open_domain"} & settings)
    data = 6 + 1.5 * diverse + .5 * (len(datasets) >= 3) + .5 * diverse
    minimum_audit = int(gate_value("scientific_scale", "min_human_audit_items", 100))
    if audit.get("executed") is True:
        data += 1 if audit["sample_size"] >= minimum_audit else .5
    else:
        data = min(data, 8 if any(d.get("data_realism") in {"natural", "mixed"} for d in datasets) else 7.5)
    methods = 7 + simple_win + (modern and published_win)
    readers = {m["family"] for m in models if m.get("role") in {"reader", "evaluated"}}
    full = all(
        d["evaluated_n"] >= float(gate_value("scientific_scale", "full_split_fraction", .9)) * d["split_total"]
        or d["evaluated_n"] >= int(gate_value("scientific_scale", "full_split_min_items", 2000))
        for d in datasets
    )
    experiments = 7 + (len(readers) >= 2 and not spec["upstream_only"]) + .5 * (len(summary["distinct_families"]) >= 3) + .5 * full
    if not modern or (
        gain is not None
        and gain < float(gate_value("scientific_scale", "long_method_min_relative_gain_pct", 2))
    ):
        experiments = min(experiments, 7.5)
    dims = {"motivation": min(9, motivation), "data": min(9, data), "method": min(9, methods),
            "experiments": min(9, experiments)}
    report["scores"] = dict(dims, total=sum(dims.values()), out_of=40, local_ceiling=36)
    report["interpretation"] = "Local planning heuristic; scientific merit and venue decisions require independent review."
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--spec", type=Path)
    source.add_argument("--auto-audit", type=Path)
    parser.add_argument("--verify-dir", type=Path)
    args = parser.parse_args()
    try:
        spec = load_structured(args.spec) if args.spec else infer_matrix_from_idea_dir(args.auto_audit)
        report = score_spec(spec, args.verify_dir or args.auto_audit)
    except (ValueError, OSError, RuntimeError) as exc:
        report = {"scale_gate_verdict": "BLOCKED", "scale_gate_errors": [str(exc)], "scores": None}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["scale_gate_verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
