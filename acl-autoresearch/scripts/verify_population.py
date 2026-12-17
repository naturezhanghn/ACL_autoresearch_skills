#!/usr/bin/env python3
"""Recheck the registered population before a job and against the actual scoring population.

An optional local manifest covers one connected source pool. Keep the declaration,
terms and snapshots in the project. Only aggregate counts and file digests are returned.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace

from check_scientific_scale import digest, evidence_file
from replay_results import records, unique_object, identifier
from research_design import meaningful

PLAN, RECEIPT = "logs/population.json", "logs/data_gate.json"


def check(flag, message):
    if not flag:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)


def scanner():
    # Import only the installed sibling skill. Never execute code from the study.
    path = Path(__file__).resolve().parents[2] / "acl-data-collection/scripts/check_leakage.py"
    check(path.is_file(), "install acl-data-collection beside acl-autoresearch to replay a population")
    spec = importlib.util.spec_from_file_location("_acl_split_scanner", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, digest(path)


def fields(config, keys):
    check(isinstance(config, dict) and all(meaningful(config.get(k)) for k in keys),
          "supply " + ", ".join(keys))


def identity(value):
    identifier(value)
    return type(value), value


def binding(root, spec, declared, rows, cols, names, mode):
    """Check the link between eligibility and scoring, including the independent unit."""
    replay = spec["result_replay"]
    datasets = {d["name"]: d for d in spec["datasets"]}
    check(set(datasets) == set(names), "evaluation datasets differ from the registered population")
    mapping = mode == "binary_order"
    multiplier = 2 if mapping else 1
    if mapping:
        training = spec.get("training_evidence", {})
        check(training.get("frozen") == "logs/training_plan.json"
              and "mapping_study" in read(evidence_file(root, training["frozen"]))["plan"],
              "binary_order requires a registered mapping study with its full label replay")
    for key, n in names.items():
        d = datasets[key]
        check(d["evaluated_n"] == multiplier*n and d["split_total"] == multiplier*declared[key]["total"],
              "matrix denominator differs from registered population")
        if mapping:
            continue  # mapping_report.skeleton independently rebuilds both orders and compares every field
        expected = {}
        def project(row, uid, parent, label, condition):
            values = [identity(row[parent]), identity(row[label])]
            if condition:
                values.append(identity(row[condition]))
            return identity(row[uid]), tuple(values)
        condition = (spec.get("diagnostic_design") or {}).get("condition_field")
        for row in rows:
            if row["dataset"] == key:
                uid, result = project(row, cols["id"], cols["group"], cols["gold"], condition)
                expected[uid] = result
        remaining = dict(expected)
        for row in records(evidence_file(root, d["evidence_path"])):
            if row["dataset"] == key:
                id_col = d.get("id_column", "id")
                cluster = id_col if replay["cluster_field"] == "id" else replay["cluster_field"]
                uid, result = project(row, id_col, cluster, replay.get("gold_field", "gold"), condition)
                check(remaining.pop(uid, None) == result, "scoring IDs, groups, labels or conditions changed")
        check(not remaining, "missing registered evaluation cases")


def inspect(root, spec=None):
    plan = evidence_file(root, PLAN)
    plan_sha = digest(plan)
    cfg = read(plan)
    check(cfg.get("version") == 1 and type(cfg["version"]) is int, "use population version 1")
    fields(cfg, ["source", "revision", "license", "use_basis_file", "release", "unit", "scope"])
    check(cfg["release"] in ("aggregate_only", "derived_only", "data_permitted"), "identify release scope")
    basis = evidence_file(root, cfg["use_basis_file"])
    check(basis.read_bytes().strip(), "document the basis for use and redistribution")
    columns, sources, declared = cfg["columns"], cfg["splits"], cfg["datasets"]
    fields(columns, ["id", "group", "gold"])
    check(columns["gold"] not in {columns["id"], columns["group"]}, "separate gold from IDs")
    check(isinstance(sources, dict) and "evaluation" in sources and all(
        meaningful(k) and "=" not in k and k.strip() == k for k in sources), "name each split including evaluation")
    check(isinstance(declared, dict) and declared and all(meaningful(k) for k in declared), "name each population")
    check(set(columns) <= {"id", "group", "gold", "text", "lineage"}, "unknown check column")
    lineage = columns.get("lineage", [])
    check(isinstance(lineage, list) and all(meaningful(s) for s in lineage), "lineage must list parent columns")
    if "text" in columns:
        fields(columns, ["text"])
    else:
        fields(cfg, ["text_check_limit"])
    mode = cfg.get("projection", "direct")
    check(mode in ("direct", "binary_order"), "unknown scoring projection")
    files = {k: evidence_file(root, v) for k, v in sources.items()}
    check(basis not in files.values() and basis != plan, "use a separate basis file")
    evaluator_only = cfg.get("evaluation_only", False)
    check(evaluator_only is (len(files) == 1), "evaluation_only must agree with actual split availability")
    module, scanner_hash = scanner()
    args = SimpleNamespace(split=[k + "=" + str(p) for k, p in files.items()], id_col=columns["id"],
        group_col=columns["group"], lineage_col=lineage, text_col=columns.get("text"),
        label_col=columns["gold"] if "text" in columns else None, source=cfg["source"],
        revision=cfg["revision"], license=cfg["license"], license_file=basis, evaluation_only=evaluator_only)
    audit = module.inspect(args)
    check(audit["status"] != "OVERLAP", "cross-split overlap. Inspect the original and report a separate "
          "sensitivity split before asserting independence. Counts: " + str(audit["overlap_counts"]))
    limits = ["Only declared relations are checked. Review terms, near duplicates and pretraining exposure separately."]
    if evaluator_only:
        limits.append(audit["scope"])
    if "text" not in columns:
        limits.append("No normalized text check here. " + cfg["text_check_limit"])
    text = audit.get("text_audit", {})
    text.pop("review_sha256", None)
    review = None
    if text.get("groups_with_conflicting_labels") or text.get("groups_merging_distinct_strings"):
        note = evidence_file(root, cfg.get("collision_review"))
        check(note not in (*files.values(), basis, plan) and note.read_bytes().strip(),
              "review distinct strings or conflicting labels before merging normalized text")
        review = digest(note)
        limits.append("Inspect the collision review and document the chosen treatment of ambiguous cases.")
    for entry in audit["splits"].values():
        entry.pop("filename", None)
    items = list(module.records(files["evaluation"], files["evaluation"].read_bytes()))
    names = Counter(r["dataset"] for r in items)
    check(set(names) == set(declared), "register every dataset in the evaluation file")
    # If children of a shared parent are split over bootstrap units, precision can be overstated.
    parents = {}
    for r in items:
        identity(r[columns["gold"]])
        for col in lineage:
            key = (col, str(r[col]).strip())
            group = (r["dataset"], identity(r[columns["group"]]))
            check(parents.setdefault(key, group) == group, "lineage must stay in the same evaluation group")
    for key, n in names.items():
        d = declared[key]
        excluded = d["excluded"]
        check(type(d["total"]) is int and isinstance(excluded, dict) and all(
              meaningful(k) and type(v) is int and v > 0 for k, v in excluded.items())
              and d["total"] == n + sum(excluded.values()), "scored plus excluded must equal original total")
    hashes = {k: r["sha256"] for k, r in audit["splits"].items()}
    if mode == "binary_order":
        check((root / "logs/training_plan.json").is_file(), "freeze the mapping plan first")
        check((columns["id"], columns["group"], columns["gold"], columns.get("text")) ==
              ("id", "group", "gold", "text"), "use the binary driver input columns")
    if (root / "logs/training_plan.json").exists():
        from training_plan import digest as manifest_hash
        training = read(evidence_file(root, "logs/training_plan.json"))["plan"]
        check(not evaluator_only and manifest_hash(hashes) == training["data_sha256"],
              "training snapshot must cover the exact declared splits")
        check(("mapping_study" in training) == (mode == "binary_order"), "match the training projection")
    if spec is not None:
        check(spec["statistics"]["cluster_unit"] == cfg["unit"], "independent unit changed")
        binding(root, spec, declared, items, columns, names, mode)
    check(digest(plan) == plan_sha and all(digest(f) == hashes[k] for k, f in files.items()),
          "inputs changed during audit")
    return dict(verdict="PASS", plan_sha256=plan_sha, scanner_sha256=scanner_hash,
                verifier_sha256=digest(Path(__file__)), terms_sha256=audit["license_sha256"],
                release=cfg["release"], projection=mode, unit=cfg["unit"], splits=audit["splits"],
                evaluation=dict(names), collision_review_sha256=review, text_audit=text, limits=limits)


def verify_if_registered(root, spec=None):
    if not any((root / k).exists() or (root / k).is_symlink() for k in (PLAN, RECEIPT)):
        return None
    try:
        current = inspect(root, spec)
        receipt = evidence_file(root, RECEIPT)
        check(json.dumps(read(receipt), sort_keys=True) == json.dumps(current, sort_keys=True),
              "stale data gate. Audit the updated population in a new study directory")
        return current
    except (TypeError, AttributeError, KeyError, csv.Error) as exc:
        raise ValueError(f"invalid population registration or scoring data: {exc}") from exc


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    cli.add_argument("--freeze", action="store_true", help="write the initial receipt once")
    args = cli.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if args.freeze:
            result = inspect(root)
            logs = root / "logs"
            check(logs.resolve() == logs, "use a local logs directory")
            with tempfile.TemporaryDirectory(dir=logs) as td:
                temp = Path(td) / "receipt"
                temp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                os.link(temp, root / RECEIPT)
        else:
            result = verify_if_registered(root)
            check(result, "supply logs/population.json and freeze before verification")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, TypeError, AttributeError, KeyError, csv.Error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
