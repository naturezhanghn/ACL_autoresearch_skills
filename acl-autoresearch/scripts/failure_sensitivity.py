#!/usr/bin/env python3
"""Bound paired accuracy changes if failed responses conceal unknown decisions.

Use the original replay, including its failure policy. This is a sensitivity analysis,
not an alternative estimator, permission to drop rows or a replacement for the health gate.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

from check_scientific_scale import digest, evidence_file, load_structured
from replay_results import records, require, verify_replay


FLAGS = ("truncated", "parse_failed", "http_filtered")


def summarize(keys, arms, candidate, repeats):
    n = len(keys) * repeats
    result = {}
    observed = {}
    for name, rows in arms.items():
        counts = Counter()
        valid = set()
        for key in keys:
            for j, (correct, reasons) in enumerate(rows[key]):
                counts.update(reasons)
                if not reasons:
                    valid.add((key, j))
                    counts["correct"] += correct
        observed[name] = valid
        result[name] = dict(correct=counts["correct"], failed=n-len(valid),
                            flag_counts={f: counts[f] for f in FLAGS})
    a = result[candidate]
    comparisons = {}
    for name, b in result.items():
        if name == candidate:
            continue
        change = a["correct"] - b["correct"]
        lo = change - b["failed"]
        hi = change + a["failed"]
        comparisons[name] = dict(strict=change/n, worst=lo/n, best=hi/n,
                                 includes_zero=lo <= 0 <= hi,
                                 both_valid=len(observed[name] & observed[candidate]))
    return dict(items=len(keys), decisions_per_arm=n, counts=result, comparisons=comparisons)


def assess(root, spec):
    cfg = spec["result_replay"]
    require(cfg.get("kind") == "exact_label", "the bounds apply only to exact-label accuracy")
    replay = verify_replay(root, spec)
    require(replay["status"] == "REPLAYED", "export and verify the original scores first")
    scores_path = evidence_file(root, replay["scores_path"])
    scores = json.loads(scores_path.read_text(encoding="utf-8"))
    sources = scores["input_sha256"]

    def source(filename):
        path = evidence_file(root, filename)
        require(sources[filename] == digest(path), "replay input changed during failure analysis")
        return path

    gold = {}
    strata = defaultdict(list)
    design = spec.get("diagnostic_design")
    for ds in spec["datasets"]:
        name = ds["name"]
        for row in records(source(ds["evidence_path"])):
            if row["dataset"] != name:
                continue
            key = (name, row[ds.get("id_column", "id")])
            gold[key] = row[cfg.get("gold_field", "gold")]
            strata[name, None].append(key)
            if design:
                strata[name, row[design["condition_field"]]].append(key)
    arms = {}
    readers = defaultdict(list)
    paths = {m["name"]: m["health_evidence_path"] for m in spec["models"]}
    repeats = replay["scorer"]["repeats"]
    for name, binding in cfg["predictions"].items():
        arms[name] = defaultdict(list)
        models = [binding["model"]] if "model" in binding else sorted(paths)
        for model in models:
            readers[model].append((name, binding["field"]))
    for model in sorted(readers):
        for row in records(source(paths[model])):
            if row["model"] != model:
                continue
            key = row["dataset"], row["id"]
            flags = [f for f in FLAGS if row[f]]
            for name, col in readers[model]:
                correct = int(not flags and row[col] == gold[key])
                arms[name][key].append((correct, flags))
    for name, rows in arms.items():
        require(rows.keys() == gold.keys() and all(len(v) == repeats for v in rows.values()),
                "incomplete decision coverage")
        hits = sum(ok for values in rows.values() for ok, _ in values)
        scale = 100 if replay["unit"] == "percent" else 1
        require(math.isclose(hits * scale / (len(gold)*repeats), scores["scores"][name], abs_tol=1e-12),
                "counts disagree with the registered score")
    for filename in sources:
        source(filename)
    cases = [dict(dataset=name, condition=condition,
                  **summarize(keys, arms, replay["method"], repeats))
             for (name, condition), keys in strata.items()]
    return dict(run_id=replay["run_id"], split=replay["split"], candidate=replay["method"],
                score_sha256=digest(scores_path), policy=replay["scorer"]["failure_policy"],
                unit="fraction", repeats=repeats, results=cases,
                note="Logical extremes on these decisions. Flag counts may overlap. No confidence or health verdict. "
                     "Retain the registered score and report protocol failures.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--spec", type=Path, required=True)
    args = ap.parse_args()
    try:
        out = assess(args.root, load_structured(args.spec))
        print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
    except (KeyError, TypeError, AttributeError, ValueError, OSError, RuntimeError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    main()
