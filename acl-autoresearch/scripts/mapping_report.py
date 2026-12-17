#!/usr/bin/env python3
"""Export and recheck a registered two-mapping comparison made with trl_binary.py.

Freezes the direction of comparison, protected condition, populations and margins.
A completed run can fail its scientific criterion. Retain both results.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import stdev

from check_scientific_scale import evidence_file, evaluate_matrix, load_structured
from replay_results import raw_scores, records
from research_design import diagnostic_design
from training_plan import audit, digest, fields, positive, require, sha
from training_run import FROZEN, LEDGER, write_once

MATRIX = Path("logs/experiment_matrix.json")
OUT = Path("results/mapping")
CONDITIONS = ("direct", "reversed")


def mapping_arms(plan):
    factors = plan["candidate"]["factors"]
    require(factors == {"mapping": "balanced", "pairing": "original"}, "expected counterbalanced training")
    variants = {(x["factor"], x["value"]): x["name"] for x in plan["ablations"]}
    require(set(variants) == {("mapping", "direct"), ("pairing", "permuted")},
            "compare fixed order and matched label permutation separately")
    return (plan["candidate"]["name"], variants["mapping", "direct"],
            variants["pairing", "permuted"], plan["reference"])


def validate_population(study, counts):
    known = {x["name"]: x for x in study["populations"]}
    require(set(known) == set(counts), "evaluation datasets differ from registration")
    for name, n in counts.items():
        require(2 <= n <= known[name]["original_total"], "check count of original items in " + name)


def validate_mapping(plan):
    require("execution" in plan and plan["metric"] == "accuracy" and plan["direction"] == "higher_is_better",
            "the mapping study requires a managed accuracy comparison")
    study = plan["mapping_study"]
    fields(study, "family primary_dataset margin_reason")
    require(study["paper_type"] in ("long", "short"), "select a paper type")
    require(isinstance(study["populations"], list) and study["populations"], "register each population")
    for entry in study["populations"]:
        fields(entry, "name")
        require(positive(entry, "original_total") >= 2, "register the original population size")
        require(entry["data_realism"] in ("natural", "mixed", "synthetic"), "check data origin")
    names = {x["name"] for x in study["populations"]}
    require(len(names) == len(study["populations"]) and study["primary_dataset"] in names,
            "give each population a unique name and select the primary dataset")
    for k in ("min_primary_gain_pp", "max_control_loss_pp"):
        require(type(study[k]) in (float, int) and 0 <= study[k] < 100, "check the margin in percentage points")
    cand, fixed, shuffled, ref = mapping_arms(plan)
    reserved = {"id", "model", "dataset", "run_id", "split", "seed", "output", "truncated", "parse_failed",
                "http_filtered", "input_sha256", "input_clipped", "logits", "gold"}
    require(not {fixed, shuffled, ref} & reserved, "reserved prediction field")
    require(study["comparator"] == fixed, "keep the fixed-mapping comparator")
    design = diagnostic_design(dict(contribution_track="diagnostic_analysis", paper_type=study["paper_type"],
        diagnostic_design=study["design"], baselines=[dict(name=k, score=0) for k in (fixed, ref, shuffled)],
        result_replay=dict(kind="exact_label", comparator=fixed, cluster_field="cluster")))
    require(design["sensitivity_comparator"] == ref and design["condition_field"] == "condition"
            and {design["primary_condition"], design["control_condition"]} == set(CONDITIONS),
            "include both mapping conditions and the frozen reference")


def skeleton(root, plan, ledger):
    study = plan["mapping_study"]
    cand, fixed, shuffled, ref = mapping_arms(plan)
    evaluation = ledger["evaluation"]
    trace = load_structured(evidence_file(root, evaluation["trace"]))
    require(evaluation["output_fields"] == {cand: "output", fixed: fixed, shuffled: shuffled, ref: ref},
            "mapping replay needs the original output fields")
    require(trace["run_id"] == ledger["plan_sha256"][:16], "run ID differs from plan")
    # Verify the untouched population against the data seen at inspection.
    paths = {role: evidence_file(root, "data/" + role + ".jsonl") for role in ("train", "dev", "evaluation")}
    require(digest({s: sha(p) for s, p in paths.items()}) == plan["data_sha256"],
            "input snapshot differs from training plan")
    inputs = list(records(paths["evaluation"]))
    totals = Counter(q["dataset"] for q in inputs)
    validate_population(study, totals)
    expected = [dict(dataset=x["dataset"], id=x["id"] + "/" + str(o), split=plan["split"], gold=x["gold"],
                     condition=cond, cluster=x["group"]) for o, cond in enumerate(CONDITIONS) for x in inputs]
    require(expected == list(records(evidence_file(root, trace["labels"]))),
            "evaluation labels, conditions or groups changed")
    datasets = []
    for item in study["populations"]:
        dataset = dict(name=item["name"], data_realism=item["data_realism"], split_total=2*item["original_total"],
                       evaluated_n=2*totals[item["name"]], split_unit="example and mapping", has_leakage_check=True,
                       leakage_scope="Group and normalized prompt checks by the pilot. Pretraining exposure unknown.",
                       evidence_path=trace["labels"], evidence_sha256=evaluation["labels_sha256"])
        if item.get("compute_cap_justification"):
            dataset["compute_cap_justification"] = item["compute_cap_justification"]
        datasets.append(dataset)
    models = [dict(name=f"seed-{s}", seed=s, family=study["family"], role="evaluated",
                   model_tier=study.get("model_tier", "unspecified"), health_evidence_path=trace["predictions"],
                   truncation_rate_pct=0, parse_fail_rate_pct=0, api_filter_rate_pct=0) for s in plan["seeds"]]
    cfg = dict(kind="exact_label", unit="fraction", comparator=fixed, cluster_field="cluster", split=plan["split"],
               run_id=trace["run_id"], predictions={k: dict(field=v) for k, v in evaluation["output_fields"].items()})
    return dict(paper_type=study["paper_type"], contribution_track="diagnostic_analysis", upstream_only=True,
                diagnostic_design=study["design"], result_replay=cfg, datasets=datasets, models=models,
                training_evidence=dict(frozen=str(FROZEN), ledger=str(LEDGER)),
                proposed_method=dict(name=cand, metric="accuracy", higher_is_better=True, primary_score=0,
                                     score_evidence_path=str(OUT / "scores.json")),
                baselines=[dict(name=name, kind=kind, score=0) for name, kind in (
                    (fixed, "strong_non_trivial"), (ref, "strong_non_trivial"), (shuffled, "simple_sanity"))],
                statistics=dict(cluster_unit=plan["independent_unit"], uses_iid_on_clustered_prompts=False,
                    total_domains_or_corpora=len(datasets), block_or_domain_ci_crosses_zero_count=0,
                    interval_evidence_path=str(OUT / "intervals.json")))


def verify_mapping(root, spec, plan, ledger):
    expected = skeleton(root, plan, ledger)
    for field in ("diagnostic_design", "paper_type", "result_replay", "training_evidence", "upstream_only"):
        require(spec.get(field) == expected[field], "registered mapping comparison changed at " + field)
    for key in ("models", "datasets", "baselines"):
        rows = {q["name"]: q for q in spec[key]}
        require(len(rows) == len(expected[key]) == len(spec[key]), "mismatched " + key)
        for row in expected[key]:
            require(all(rows[row["name"]].get(f) == v for f, v in row.items() if f != "score"),
                    "mismatched registered fields in " + key)


def sensitivities(root, spec, plan):
    """Independently reconstruct decisions from raw label logits. Vary the tie rule only."""
    arms = mapping_arms(plan)
    labels = {x["id"]: x for x in records(evidence_file(root, spec["datasets"][0]["evidence_path"]))}
    pred = spec["result_replay"]["predictions"]
    results = defaultdict(lambda: Counter())
    exposure = {}
    clipped = set()
    for row in records(evidence_file(root, spec["models"][0]["health_evidence_path"])):
        item = labels[row["id"]]
        cond = item["condition"]
        order = CONDITIONS.index(cond)
        require(row["dataset"] == item["dataset"] and row["model"] == f"seed-{row['seed']}",
                "model or dataset differs from prediction record")
        frozen = (row["input_sha256"], row["input_clipped"], row["logits"][plan["reference"]])
        require(exposure.setdefault(row["id"], frozen) == frozen, "prompt or frozen scores differ across seeds")
        if row["input_clipped"]:
            clipped.add(row["id"])
        for name in arms:
            a, b = row["logits"][name]
            require(all(type(v) in (int, float) and math.isfinite(v) for v in (a, b)), "invalid label logits")
            y = int(b > a) ^ order
            require(row[pred[name]["field"]] == y, "label does not match recorded logits")
            tally = results[row["dataset"], cond, name, row["seed"]]
            tally.update(n=1, tied=int(a == b), correct_A=int(y == item["gold"]),
                         correct_B=int((int(b >= a) ^ order) == item["gold"]))
    return results, len(clipped)


def effects(root, spec, plan, replay):
    study = plan["mapping_study"]
    cand, fixed, shuffled, ref = mapping_arms(plan)
    primary = study["design"]["primary_condition"]
    values, clipped = sensitivities(root, spec, plan)
    data = {}
    reasons = []
    seeds = plan["seeds"]
    for ds, table in replay["conditions"].items():
        data[ds] = {}
        for c, row in table.items():
            counts = {name: [dict(values[ds, c, name, s]) for s in seeds] for name in (cand, fixed, shuffled, ref)}
            contrasts = {}
            for baseline in (fixed, ref, shuffled):
                def delta(tie):
                    return [a["correct_" + tie]/a["n"] - b["correct_" + tie]/b["n"]
                            for a, b in zip(counts[cand], counts[baseline], strict=True)]
                da, db = delta("A"), delta("B")
                est = row["paired"][baseline]
                a_hat, b_hat = math.fsum(da)/len(da), math.fsum(db)/len(db)
                require(abs(est["estimate"]-a_hat) < 1e-10, "seed aggregation differs from the logits")
                contrasts[baseline] = dict(per_seed=da, sample_sd=stdev(da) if len(da) > 1 else None,
                    tie_A=a_hat, tie_B=b_hat, tie_half=(a_hat+b_hat)/2, low=est["low"], high=est["high"])
                if ds == study["primary_dataset"] and baseline in (fixed, ref):
                    key = f"{ds}/{c} vs {baseline}"
                    if c == primary:
                        if min(da) <= 0 or est["low"] <= study["min_primary_gain_pp"]/100:
                            reasons.append(key + " did not clear the seed and interval criteria")
                        if b_hat <= 0:
                            reasons.append(key + " lacks positive direction with B ties")
                    elif est["low"] <= -study["max_control_loss_pp"]/100:
                        reasons.append(key + " did not clear the protection margin")
                    if a_hat*b_hat < -1e-20:
                        reasons.append(key + " changed sign with B ties")
            data[ds][c] = dict(by_seed=counts, contrasts=contrasts)
    return dict(primary_dataset=study["primary_dataset"], primary_condition=primary, seeds=seeds,
                clipped_prompts=clipped, unit="fraction", results=data, meets_criterion=not reasons,
                reasons=reasons, margin_reason=study["margin_reason"], min_primary_gain_pp=study["min_primary_gain_pp"],
                max_control_loss_pp=study["max_control_loss_pp"],
                interpretation="Only the named settings and fixed seed average. Inspect validity, secondary outcomes "
                               "and selection history before any claim.")


def export(root):
    root = root.resolve(strict=True)
    frozen, ledger = (load_structured(root / p) for p in (FROZEN, LEDGER))
    audit(frozen, ledger, root)
    plan = frozen["plan"]
    spec = skeleton(root, plan, ledger)
    raw = raw_scores(root, spec, spec["result_replay"])
    scores = raw["scores"]["scores"]
    spec["proposed_method"]["primary_score"] = scores[plan["candidate"]["name"]]
    for baseline in spec["baselines"]:
        baseline["score"] = scores[baseline["name"]]
    spec["statistics"]["block_or_domain_ci_crosses_zero_count"] = sum(
        x["low"] <= 0 <= x["high"] for x in raw["paired"])
    path = root / MATRIX
    require(not any(path.with_suffix(ext).exists() for ext in (".json", ".yaml", ".yml")),
            "an experiment matrix exists already")
    outputs = root / OUT
    require(outputs.resolve() == outputs, "keep results inside the project")
    outputs.mkdir(parents=True, exist_ok=False)
    for name, value in raw.items():
        write_once(outputs / (name + ".json"), value)
    result = evaluate_matrix(spec, verify_dir=root)
    require(result["verdict"] == "PASS", " | ".join(result["errors"]))
    write_once(path, spec)
    report = result["training_audit"]["mapping_effects"]
    write_once(outputs / "effects.json", report)
    return dict(matrix=str(MATRIX), effects=str(OUT / "effects.json"), meets_criterion=report["meets_criterion"],
                reasons=report["reasons"], warnings=result["warnings"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(export(args.root), indent=2, allow_nan=False))
    except (ValueError, OSError, RuntimeError, AttributeError, TypeError, KeyError, ArithmeticError) as exc:
        print(json.dumps({"status": "BLOCKED", "error": str(exc) if type(exc) is ValueError else type(exc).__name__}))
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
