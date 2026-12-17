#!/usr/bin/env python3
"""Recompute matched exact-label scores, macro-F1 or corpus BLEU from frozen evaluation records.

The only executable code is this installed adapter. The project's own evaluator is never run.
The paired bootstrap estimates sampling uncertainty over items (or their declared clusters),
conditional on the models and prompts used. It does not measure training-seed variation.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path

from check_scientific_scale import digest, evidence_file, load_structured
from research_design import diagnostic_design


METRICS = {"accuracy", "acc", "exact_match"}
SEED, DRAWS = 2027, 2000


def require(test, message):
    if not test:
        raise ValueError(message)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key in JSON evidence")
    return obj


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".csv":
            reader = csv.DictReader(stream)
            fields = reader.fieldnames or []
            require(fields and len(set(fields)) == len(fields), "missing or duplicate CSV columns")
            yield from reader
        else:
            require(path.suffix == ".jsonl", "replay requires CSV or JSONL label data and JSONL predictions")
            for line in stream:
                if line.strip():
                    row = json.loads(line, object_pairs_hook=unique_object)
                    require(isinstance(row, dict), f"{path.name}: expected JSON objects")
                    yield row


def identifier(value):
    require(type(value) in (str, int) and str(value).strip() and str(value) == str(value).strip(),
            "missing or invalid label, ID or cluster")
    return value


def paired_interval(values, clusters):
    """Resample whole clusters. Preserve the per-item weighting when cluster sizes differ."""
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError("NumPy is required to replay paired intervals") from exc
    groups = defaultdict(list)
    for key in sorted(values, key=str):
        groups[clusters[key]].append(values[key])
    n = len(groups)
    require(n >= 2, "paired interval needs at least two independent clusters per dataset")
    keys = sorted(groups, key=str)
    sums = np.array([sum(groups[k]) for k in keys], dtype=float)
    sizes = np.array([len(groups[k]) for k in keys], dtype=float)
    rng = np.random.default_rng(SEED)
    means = np.empty(DRAWS)
    step = max(1, 500_000 // n)
    for start in range(0, DRAWS, step):
        take = min(step, DRAWS - start)
        ix = rng.integers(0, n, size=(take, n))
        means[start:start + take] = sums[ix].sum(axis=1) / sizes[ix].sum(axis=1)
    lo, hi = np.quantile(means, [.025, .975])
    wins = sum(v > 0 for v in values.values())
    losses = sum(v < 0 for v in values.values())
    return dict(estimate=math.fsum(values.values()) / len(values), low=float(lo), high=float(hi),
                n_units=len(values), n_clusters=n, wins=wins, losses=losses,
                ties=len(values) - wins - losses, interval="cluster paired bootstrap", confidence=.95)


def condition_results(design, conditions, predictions, clusters, factor, candidate, reference):
    """Use the same arm and the same population for gain and potential damage."""
    by_condition = defaultdict(lambda: defaultdict(list))
    for key, value in conditions.items():
        by_condition[key[0]][value].append(key)
    result = {}
    for name, parts in by_condition.items():
        must = {design["primary_condition"], design["control_condition"]}
        require(must <= set(parts), f"{name}: missing focal or control condition")
        result[name] = {}
        for label, keys in parts.items():
            scores = {arm: factor * sum(values[k] for k in keys) / len(keys)
                      for arm, values in predictions.items()}
            groups = {k[1]: clusters[k] for k in keys}
            comparisons = {}
            # Report each measured contrast, including removals that might undermine the headline.
            for arm in dict.fromkeys([reference, *[a for a in predictions if a != candidate]]):
                changes = {k[1]: factor * (predictions[candidate][k] - predictions[arm][k]) for k in keys}
                comparisons[arm] = paired_interval(changes, groups)
            result[name][label] = dict(scores=scores, paired=comparisons,
                                       deltas={k: v["estimate"] for k, v in comparisons.items()})
    return result


def matched_seeds(spec, models, arms, design, repeats, kind):
    """Multiple fits compare the same inputs in each seed. They are not extra independent items."""
    if not (design and repeats > 1) and "training_evidence" not in spec:
        return False
    require(kind == "exact_label" and "training_evidence" in spec and all("model" not in a for a in arms.values()),
            "replicated diagnostics need matched columns per seed and a training audit")
    seeds = [row.get("seed") for row in models.values()]
    require(all(type(v) is int and v >= 0 for v in seeds) and len(set(seeds)) == len(seeds),
            "assign a unique integer seed to each matched replicate")
    return True


def raw_scores(root, spec, config):
    """Each arm selects a model and output field, or the same field over all model replicates."""
    explicit = config is not None
    require(spec.get("result_replay") == config, "use the replay configuration in the experiment matrix")
    cfg = config if explicit else {}
    design = diagnostic_design(spec)
    conditions = {}
    method = spec["proposed_method"]
    candidate = method["name"]
    names = [candidate] + [b["name"] for b in spec.get("baselines", []) if "score" in b]
    require(len(set(names)) == len(names), "repeated method name")
    kind = cfg.get("kind", "exact_label" if not explicit else None)
    metrics = {"exact_label": METRICS, "sacrebleu": {"bleu"}, "macro_f1": {"macro_f1"}}
    require(kind in metrics and method["metric"].lower() in metrics[kind]
            and method.get("higher_is_better", spec.get("higher_is_better")) is True,
            "choose a compatible higher-is-better metric and replay adapter")
    models = {m["name"]: m for m in spec["models"]}
    require(len(models) == len(spec["models"]), "repeated model name")
    field = cfg.get("gold_field", "gold")
    scale = cfg.get("unit", "fraction")
    require(scale in ({"decimal"} if kind == "sacrebleu" else {"fraction", "percent"}),
            "use decimal for BLEU points and fraction or percent for classification")
    factor = 100 if scale == "percent" else 1
    cluster = cfg.get("cluster_field", "id")
    if explicit:
        for key in ("run_id", "split", "cluster_field", "comparator", "unit"):
            require(isinstance(cfg.get(key), str) and cfg[key].strip(), f"result_replay needs {key}")
        require(cfg["comparator"] in names[1:], "comparison must name a measured baseline")
        require(cfg.get("failure_policy", "reject") in {"reject", "count_wrong"}, "invalid failure policy")
        require(kind == "exact_label" or cfg.get("failure_policy", "reject") == "reject",
                "non-additive metrics require valid responses for every item")
        arms = cfg["predictions"]
        require(isinstance(arms, dict) and set(arms) == set(names), "bind every reported score to a prediction field")
    else:
        # Legacy wide records have an output column and one column per measured comparator.
        arms = {name: {"field": "output" if name == candidate else name} for name in names}

    inputs, gold, clusters = {}, {}, {}
    def source(name):
        path = evidence_file(root, name)
        if name not in inputs:
            inputs[name] = digest(path)
        return path

    for ds in spec["datasets"]:
        name, filename = ds["name"], ds["evidence_path"]
        path = source(filename)
        if explicit:
            require(ds.get("evidence_sha256") == inputs[filename], f"{name}: freeze the original label file SHA-256")
            if cluster == "id":
                require(spec["statistics"]["cluster_unit"] == ds["split_unit"],
                        "different sampling and split units require an explicit cluster column")
        key_types = set()
        for row in records(path):
            if row.get("dataset") != name:
                continue
            uid = identifier(row[ds.get("id_column", "id")])
            key = (name, uid)
            require(key not in gold, f"{name}: duplicate item")
            if explicit:
                require(row.get("split") == cfg["split"], f"{name}: wrong label split")
            gold[key] = identifier(row[field])
            clusters[key] = uid if cluster == "id" else identifier(row[cluster])
            if design:
                label = identifier(row[design["condition_field"]])
                require(type(label) is str, "condition values must be strings")
                conditions[key] = label
            key_types.add((type(uid), type(clusters[key]), type(gold[key])))
            require(len(key_types) == 1, f"{name}: inconsistent ID, cluster or label types")
        require(sum(k[0] == name for k in gold) == ds["evaluated_n"], f"{name}: wrong label coverage")
    require(gold, "no evaluation labels")

    # Read only the files and fields explicitly attached to the source models in the matrix.
    selected = defaultdict(list)
    arm_sources = set()
    counts = set()
    for arm, binding in arms.items():
        col = binding["field"]
        require(isinstance(col, str) and col.strip() and col not in {
                "id", "dataset", "model", "split", "run_id", field, "truncated", "parse_failed", "http_filtered"},
                f"{arm}: invalid prediction column")
        readers = [binding["model"]] if "model" in binding else sorted(models)
        require(readers and all(m in models for m in readers), f"{arm}: unknown prediction model")
        counts.add(len(readers))
        for m in readers:
            require((m, col) not in arm_sources, f"{arm}: prediction field reused")
            arm_sources.add((m, col))
            selected[m].append((arm, col))
    require(len(counts) == 1, "the compared methods have different replicate counts")
    repeats = counts.pop()
    per_seed = matched_seeds(spec, models, arms, design, repeats, kind)
    seed_scores = {}
    require(kind == "exact_label" or repeats == 1, "corpus metrics need one prediction per item per arm")
    predictions = {arm: defaultdict(int) for arm in names}
    for m, bindings in selected.items():
        seen = set()
        strata = defaultdict(lambda: defaultdict(list))
        require(models[m]["health_evidence_path"].endswith(".jsonl"), f"{m}: expected JSONL predictions")
        for row in records(source(models[m]["health_evidence_path"])):
            if row.get("model") != m:
                continue
            key = (row["dataset"], identifier(row["id"]))
            require(key in gold and key not in seen, f"{m}: unexpected or duplicate prediction")
            seen.add(key)
            if explicit:
                require(row.get("run_id") == cfg["run_id"] and row.get("split") == cfg["split"],
                        f"{m}: prediction belongs to a different run or split")
            if per_seed:
                require(type(row.get("seed")) is int and row["seed"] == models[m]["seed"],
                        f"{m}: row seed differs from the fitted replicate")
            flags = [row[f] for f in ("truncated", "parse_failed", "http_filtered")]
            require(all(type(v) is bool for v in flags), f"{m}: invalid health flags")
            failed = any(flags)
            require(not failed or cfg.get("failure_policy") == "count_wrong", f"{m}: specify how failed records are scored")
            for arm, col in bindings:
                if failed:
                    predictions[arm][key] += 0
                    correct = 0
                else:
                    answer = identifier(row[col])
                    require(type(answer) is type(gold[key]), f"{arm}: label and prediction types differ")
                    if kind == "exact_label":
                        correct = int(answer == gold[key])
                        predictions[arm][key] += correct
                    else:
                        predictions[arm][key] = answer
                if per_seed and design:
                    strata[key[0], conditions[key]][arm].append(correct)
        require(seen == set(gold), f"{m}: missing predictions")
        if per_seed and design:
            scores_by_dataset = {}
            for (ds, label), by_method in strata.items():
                scores_by_dataset.setdefault(ds, {})[label] = {
                    arm: factor * sum(rows) / len(rows) for arm, rows in by_method.items()}
            seed_scores[str(models[m]["seed"])] = scores_by_dataset
    require(all(digest(evidence_file(root, n)) == sha for n, sha in inputs.items()), "raw data changed during replay")
    if kind == "exact_label":
        scores = {arm: factor * sum(v.values()) / (repeats * len(gold)) for arm, v in predictions.items()}
        signature = dict(name=kind, comparison="typed literal equality", repeats=repeats,
                         failure_policy=cfg.get("failure_policy", "reject"))
    else:
        import corpus_metrics
        scores, per_dataset, signature = corpus_metrics.replay(
            kind, cfg, gold, predictions, clusters, candidate, factor, DRAWS, SEED)
        signature["code_sha256"] = digest(Path(corpus_metrics.__file__))
    if not explicit:
        return dict(scores=scores, input_sha256=inputs)
    common = dict(run_id=cfg["run_id"], split=cfg["split"], metric=method["metric"], unit=scale,
                  method=candidate, comparator=cfg["comparator"], input_sha256=inputs, scorer=signature,
                  config_sha256=hashlib.sha256(json.dumps([cfg, design], sort_keys=True,
                                                          allow_nan=False).encode()).hexdigest(),
                  adapter_sha256=digest(Path(__file__)))
    deltas = {k: scores[candidate] - scores[k] for k in names[1:]}
    score_doc = dict(common, higher_is_better=True, scores=scores, deltas=deltas,
                     evaluated_n_by_dataset={d["name"]: d["evaluated_n"] for d in spec["datasets"]})
    if design:
        score_doc["conditions"] = condition_results(
            design, conditions, predictions, clusters, factor / repeats, candidate, cfg["comparator"])
        if per_seed:
            score_doc["seed_scores"] = seed_scores
            score_doc["uncertainty_scope"] = "Item clusters for the fixed seed average. Report seed variation separately."
    paired = []
    bounds = {}
    for ds in spec["datasets"]:
        name = ds["name"]
        if kind == "exact_label":
            diff = {uid: factor * (predictions[candidate][d, uid] - predictions[cfg["comparator"]][d, uid]) / repeats
                    for d, uid in gold if d == name}
            groups = {uid: clusters[name, uid] for uid in diff}
            record = paired_interval(diff, groups)
        else:
            record = per_dataset[name]
        paired.append(dict(dataset=name, treatment=candidate, baseline=cfg["comparator"], **record))
        bounds[name] = [record["low"], record["high"]]
    interval_doc = dict(common, intervals=bounds, cluster_unit=spec["statistics"]["cluster_unit"],
                        cluster_field=cluster, confidence=.95, seed=SEED, repetitions=DRAWS)
    return dict(scores=score_doc, intervals=interval_doc, paired=paired)


def verify_replay(root, spec):
    """Do not turn unsupported or incomplete legacy formats into numerical verification."""
    config = spec.get("result_replay")
    method = spec.get("proposed_method") or {}
    if "result_replay" in spec:
        require(isinstance(config, dict), "result_replay must be an object")
        actual = raw_scores(root, spec, config)
        for name, filename in (("scores", method["score_evidence_path"]),
                               ("intervals", spec["statistics"]["interval_evidence_path"])):
            raw = evidence_file(root, filename).read_text(encoding="utf-8")
            observed = json.loads(raw, object_pairs_hook=unique_object)
            # Compare the canonical artifacts, including provenance and unrounded endpoints.
            require(json.dumps(observed, sort_keys=True, allow_nan=False) ==
                    json.dumps(actual[name], sort_keys=True, allow_nan=False),
                    f"{filename}: {name} or provenance differ from the measured records")
        summary = actual["scores"]
        return dict(status="REPLAYED", metric=summary["metric"], method=summary["method"],
                    conditions=summary.get("conditions"), design=spec.get("diagnostic_design"),
                    seed_scores=summary.get("seed_scores"),
                    split=summary["split"], run_id=summary["run_id"], comparator=summary["comparator"],
                    unit=summary["unit"], scorer=summary["scorer"], deltas=summary["deltas"], paired=actual["paired"],
                    scores_path=method["score_evidence_path"],
                    intervals_path=spec["statistics"]["interval_evidence_path"],
                    config_sha256=summary["config_sha256"],
                    adapter_sha256=summary["adapter_sha256"])
    unverified = dict(status="UNVERIFIED", reason="No compatible item-level replay. Independently recompute the headline result.")
    if str(method.get("metric", "")).lower() not in METRICS:
        return unverified
    if not 0 <= method.get("primary_score", -1) <= 1:
        return dict(unverified, reason="Specify unit percent or fraction for accuracy in result_replay.")
    try:
        raw = raw_scores(root, spec, None)
    except (KeyError, TypeError, ValueError) as exc:
        return dict(unverified, reason=f"Legacy accuracy input does not define a full replay ({exc}). Supply result_replay.")
    for arm, value in raw["scores"].items():
        expected = method["primary_score"] if arm == method["name"] else next(
            b["score"] for b in spec["baselines"] if b["name"] == arm)
        require(math.isclose(value, expected, rel_tol=0, abs_tol=1e-9),
                f"{arm}: recomputed accuracy {value:g} differs from declared {expected:g}")
    return dict(status="SCORES_ONLY", scores=raw["scores"],
                reason="Checked legacy accuracy fractions. Run, split, original labels and intervals require independent verification.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--spec", type=Path, required=True)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--export", type=Path, help="new directory for scores.json, intervals.json and paired.json")
    args = cli.parse_args()
    try:
        spec = load_structured(args.spec)
        require(isinstance(spec.get("result_replay"), dict), "declare result_replay in the matrix")
        result = raw_scores(args.root, spec, spec["result_replay"])
        if args.export:
            args.export.mkdir(parents=True, exist_ok=False)
            for title, payload in result.items():
                (args.export / (title + ".json")).write_text(
                    json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, TypeError, AttributeError, KeyError, OSError, RuntimeError) as exc:
        print(json.dumps({"verdict": "BLOCKED", "errors": [str(exc)]}))
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
