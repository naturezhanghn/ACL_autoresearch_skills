#!/usr/bin/env python3
"""Check evidence for a proposed empirical NLP study against a local research profile."""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import subprocess
import sys
import json
import math
import tempfile
from pathlib import Path

from contract_lib import load_structured as _load, yaml
from pdf_layout import gate_value
from research_design import diagnostic_design


def load_structured(path):
    try:
        return _load(path)
    except Exception as exc:
        if yaml is not None and isinstance(exc, yaml.YAMLError):
            raise ValueError(f"malformed YAML in {path}: {exc}") from exc
        raise


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field} must be a finite number")
    return value


def count(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def rows(spec, field):
    entries = spec.get(field, [])
    if not isinstance(entries, list) or not all(isinstance(row, dict) for row in entries):
        raise ValueError(f"{field} must be a list of objects")
    return entries


def unique_names(entries, field):
    names = [entry.get("name") for entry in entries]
    if any(not isinstance(name, str) or not name.strip() for name in names):
        raise ValueError(f"{field} entries need names")
    if len(set(names)) != len(names):
        raise ValueError(f"{field} names must be unique")
    return set(names)


def evidence_file(root, name):
    if not isinstance(name, str) or not name.strip() or Path(name).is_absolute():
        raise ValueError(f"expected a project-relative evidence path, got {name!r}")
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"missing or external evidence file: {name}")
    return path


def check_dataset_file(root, dataset):
    path = evidence_file(root, dataset.get("evidence_path"))
    column = dataset.get("id_column", "id")
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if path.suffix == ".csv":
            records = csv.DictReader(stream)
        elif path.suffix == ".jsonl":
            records = (json.loads(line) for line in stream if line.strip())
        else:
            raise ValueError(f"{path.name} must be CSV or JSONL")
        for row in records:
            if not isinstance(row, dict) or "dataset" not in row:
                raise ValueError(f"{path.name} needs a dataset column")
            if row["dataset"] != dataset["name"]:
                continue
            item = row.get(column)
            if isinstance(item, bool) or not isinstance(item, (int, str)) or not str(item).strip():
                raise ValueError(f"missing {column} for {dataset['name']}")
            if item in seen:
                raise ValueError(f"duplicate {column} for {dataset['name']}: {item}")
            seen.add(item)
    if len(seen) != dataset["evaluated_n"]:
        raise ValueError(f"{path.name}: {dataset['name']} records={len(seen)}, evaluated_n={dataset['evaluated_n']}")


    return seen


def check_model_health(root, model, evaluated):
    from experiment_runner import empty_output
    path = evidence_file(root, model.get("health_evidence_path"))
    seen = set()
    totals = {"truncation_rate_pct": 0, "parse_fail_rate_pct": 0, "api_filter_rate_pct": 0}
    flags = dict(zip(totals, ("truncated", "parse_failed", "http_filtered")))
    empty = 0
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict) or "model" not in row:
                raise ValueError(f"{path.name}: expected full-run records keyed by model")
            if row["model"] != model["name"]:
                continue
            key = (row.get("dataset"), row.get("id"))
            if key in seen or key not in evaluated:
                raise ValueError(f"{path.name}: duplicate or unexpected evaluation unit {key}")
            seen.add(key)
            for field, flag in flags.items():
                if type(row.get(flag)) is not bool:
                    raise ValueError(f"{path.name}: expected Boolean {flag}")
                totals[field] += row[flag]
            empty += empty_output(row) and not row["http_filtered"]
    if not seen or seen != evaluated:
        raise ValueError(f"{path.name}: {model['name']} full-run unit coverage differs")
    if empty / len(seen) > float(gate_value("scientific_scale", "max_empty_output_fraction", .02)):
        raise ValueError(f"{path.name}: {model['name']} has excessive empty outputs")
    for field, k in totals.items():
        observed = 100 * k / len(seen)
        threshold = float(gate_value("scientific_scale", "max_" + field, 1 if field == "api_filter_rate_pct" else 2))
        if observed > threshold or not math.isclose(observed, model[field], abs_tol=.011):
            raise ValueError(f"{path.name}: {model['name']} {field}={observed:g}, declared {model[field]}")


def check_scores(root, spec, baselines, method):
    path = evidence_file(root, method.get("score_evidence_path"))
    receipt = load_structured(path)
    if not method.get("metric") or receipt.get("metric") != method["metric"]:
        raise ValueError(f"{path.name}: metric mismatch")
    if receipt.get("higher_is_better") is not method.get("higher_is_better", spec.get("higher_is_better")):
        raise ValueError(f"{path.name}: metric direction mismatch")
    expected_units = {row["name"]: row["evaluated_n"] for row in spec["datasets"]}
    if receipt.get("evaluated_n_by_dataset") != expected_units:
        raise ValueError(f"{path.name}: scorer evaluation population differs from matrix")
    observed = receipt.get("scores")
    if not isinstance(observed, dict):
        raise ValueError(f"{path.name}: expected scorer output with named scores")
    expected = {row["name"]: row["score"] for row in baselines if "score" in row}
    if method.get("name") in expected:
        raise ValueError("proposed method and baseline names overlap")
    expected[method["name"]] = method["primary_score"]
    for name, value in expected.items():
        score = number(observed.get(name), f"{path.name} score for {name}")
        if not math.isclose(score, value, abs_tol=1e-8):
            raise ValueError(f"{path.name}: {name} score {score} differs from {value}")


def check_primary_result(root, spec, result):
    path = evidence_file(root, result.get("evidence_path"))
    artifact = load_structured(path)
    if artifact.get("metric") != result["metric"] or not math.isclose(number(artifact.get("value"), "measured value"), result["value"], abs_tol=1e-8):
        raise ValueError(f"{path.name}: primary diagnostic measure differs")
    if artifact.get("evaluated_n_by_dataset") != {d["name"]: d["evaluated_n"] for d in spec["datasets"]}:
        raise ValueError(f"{path.name}: diagnostic evaluation population differs")


def check_intervals(root, stats, method):
    path = evidence_file(root, stats.get("interval_evidence_path"))
    receipt = load_structured(path)
    if receipt.get("cluster_unit") != stats["cluster_unit"] or receipt.get("metric") != method.get("metric"):
        raise ValueError(f"{path.name}: CI metric or cluster unit differs")
    intervals = receipt.get("intervals")
    if not isinstance(intervals, dict) or len(intervals) != stats["total_domains_or_corpora"]:
        raise ValueError(f"{path.name}: domain count differs")
    cross = 0
    for domain, bounds in intervals.items():
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError(f"{path.name}: invalid interval for {domain}")
        lo, hi = [number(endpoint, "CI endpoint") for endpoint in bounds]
        if lo > hi:
            raise ValueError(f"{path.name}: inverted interval for {domain}")
        cross += lo <= 0 <= hi
    if cross != stats["block_or_domain_ci_crosses_zero_count"]:
        raise ValueError(f"{path.name}: {cross} intervals include zero")


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def verify_training(root, spec, files):
    """Connect the measured comparison to its registered fits and full prediction file."""
    from training_plan import audit

    if not isinstance(spec["training_evidence"], dict):
        raise ValueError("training_evidence requires frozen and ledger files")
    def get(key):
        name = spec["training_evidence"][key]
        data = load_structured(evidence_file(root, name))
        files.append(name)
        return data

    frozen, ledger = get("frozen"), get("ledger")
    check = audit(frozen, ledger, root)
    plan = frozen["plan"]
    cfg = spec["result_replay"]
    method = spec["proposed_method"]
    direction = "higher_is_better" if method.get("higher_is_better", spec.get("higher_is_better")) else "lower_is_better"
    design = spec.get("diagnostic_design") or {}
    if plan["reference"] not in (cfg["comparator"], design.get("sensitivity_comparator")):
        raise ValueError("include the registered reference in the replayed comparisons")
    if (method["name"] != plan["candidate"]["name"] or method["metric"] != plan["metric"] or
            cfg["split"] != plan["split"] or direction != plan["direction"] or
            plan["independent_unit"] != spec["statistics"]["cluster_unit"] or
            not set(ledger["evaluation"]["arms"]) <= set(cfg["predictions"])):
        raise ValueError("training evidence differs from the declared outcome or systems")
    models = spec["models"]
    paths = {m["health_evidence_path"] for m in models}
    if len(paths) != 1 or digest(evidence_file(root, next(iter(paths)))) != ledger["evaluation"]["predictions_sha256"]:
        raise ValueError("training ledger must identify the replayed, combined predictions")
    if "labels_sha256" in ledger["evaluation"]:
        if {d.get("evidence_sha256") for d in spec["datasets"]} != {ledger["evaluation"]["labels_sha256"]}:
            raise ValueError("use the evaluation labels bound to the training ledger")
    if "output_fields" in ledger["evaluation"]:
        if cfg["predictions"] != {k: {"field": v} for k, v in ledger["evaluation"]["output_fields"].items()}:
            raise ValueError("mismatched arm and prediction column in training replay")
    if "mapping_study" in plan:
        from mapping_report import verify_mapping
        verify_mapping(root, spec, plan, ledger)
    if ({m.get("seed") for m in models} != set(plan["seeds"]) or len(models) != len(plan["seeds"]) or
            any(type(m.get("seed")) is not int for m in models) or
            any("model" in a for a in cfg["predictions"].values())):
        raise ValueError("replay each arm on the same registered seeds, with one model row per seed")
    return check


def check_audit(root, audit):
    path = evidence_file(root, audit.get("receipt_path"))
    receipt = load_structured(path)
    n = count(receipt.get("n_items"), f"{path.name} n_items")
    if not n or n != count(audit.get("sample_size"), "sample_size"):
        raise ValueError(f"{path.name}: compiled n_items differs from claimed sample_size")
    groups = rows(receipt, "by_condition")
    group_counts = []
    for group in groups:
        categories = group.get("categories")
        if not isinstance(categories, dict) or not categories:
            raise ValueError(f"{path.name}: missing label counts")
        labeled = sum(count(item["count"], "category count") for item in categories.values())
        if labeled != count(group.get("n"), "condition n"):
            raise ValueError(f"{path.name}: label counts disagree with condition n")
        group_counts.append(labeled)
    if sum(group_counts) != n:
        raise ValueError(f"{path.name}: condition counts must sum to n_items")
    if receipt.get("executed") is not True or receipt.get("condition_blinded") is not True or receipt.get("primary_rater_slot") != "A":
        raise ValueError(f"{path.name}: incomplete blind-audit execution record")
    aliases = receipt.get("rater_ids")
    double = receipt.get("double_rated")
    if type(double) is not bool or not isinstance(aliases, list) or not all(isinstance(x, str) and x.strip() for x in aliases):
        raise ValueError(f"{path.name}: invalid rater identities")
    if len(aliases) != (2 if double else 1) or len({name.strip().casefold() for name in aliases}) != len(aliases):
        raise ValueError(f"{path.name}: rater aliases disagree with audit design")
    if not receipt.get("packet_id") or receipt.get("rater_attestation") != "operator_supplied_aliases":
        raise ValueError(f"{path.name}: missing packet identity or rater attestation")
    if double and not 0 <= number(receipt.get("percent_agreement"), "agreement") <= 1:
        raise ValueError(f"{path.name}: invalid agreement")
    sources = receipt.get("files")
    if not isinstance(sources, dict):
        raise ValueError(f"{path.name}: missing source paths")
    source_paths = {}
    for role in (["source", "key", "sheet_a", "sheet_b"] if double else ["source", "key", "sheet_a"]):
        ref = sources.get(role)
        if not isinstance(ref, str) or not ref.strip() or Path(ref).is_absolute():
            raise ValueError(f"{path.name}: expected a relative source path for {role}")
        source = evidence_file(root, os.path.relpath(path.parent / ref, root))
        source_paths[role] = source
        if digest(source) != receipt.get(f"{role}_sha256"):
            raise ValueError(f"{path.name}: {role} source digest mismatch")
    key = load_structured(source_paths["key"])
    if (source_paths["key"].parent / str(key.get("source_path", ""))).resolve() != source_paths["source"]:
        raise ValueError(f"{path.name}: key points to a different annotation source")
    compiler = Path(__file__).resolve().parents[2] / "acl-data-collection" / "scripts" / "human_audit_kit.py"
    if not compiler.is_file():
        raise ValueError("the companion acl-data-collection audit compiler is required for completed audits")
    command = [sys.executable, str(compiler), "compile", "--key", str(source_paths["key"]),
               "--sheet-a", str(source_paths["sheet_a"]), "--rater-a-id", aliases[0]]
    if double:
        command.extend(["--sheet-b", str(source_paths["sheet_b"]), "--rater-b-id", aliases[1]])
    rebuilt = subprocess.run(
        command,
        cwd=path.parent,
        capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    if rebuilt.returncode:
        raise ValueError(f"{path.name}: original annotation sheets failed revalidation")
    derived = json.loads(rebuilt.stdout)
    for field in ("packet_id", "executed", "n_items", "by_condition", "double_rated", "condition_blinded",
                  "percent_agreement", "cohens_kappa", "disagreement_ids"):
        if field not in receipt or receipt[field] != derived[field]:
            raise ValueError(f"{path.name}: compiled {field} differs from original annotation sheets")
    if "double_blind_kappa" in audit:
        kappa = number(receipt.get("cohens_kappa"), "compiled kappa")
        if not double or not -1 <= kappa <= 1 or not math.isclose(kappa, number(audit["double_blind_kappa"], "declared kappa"), abs_tol=1e-4):
            raise ValueError(f"{path.name}: double-blind agreement mismatch")


def scoped_study(spec, paper, root):
    """Check the evidence trail for a formal result or a primary qualitative study."""
    errors, hashes = [], {}
    roles = {"formal": ("statement", "derivation", "verification"),
             "qualitative": ("sampling", "observations", "analysis")}[spec["contribution_track"]]
    if paper not in ("short", "long") or not all(
        isinstance(spec.get(k), str) and spec[k].strip()
        for k in ("research_question", "scope", "validity_criterion")
    ):
        errors.append("declare paper type, research question, scope and validity criterion")
    try:
        artifacts = spec["evidence"]
        for role in roles:
            entry = artifacts[role]
            if not isinstance(entry["finding"], str) or not entry["finding"].strip():
                raise ValueError(f"missing finding for {role}")
            name = entry["path"]
            if not isinstance(name, str) or not name:
                raise ValueError(f"missing path for {role}")
            if root is not None:
                path = evidence_file(Path(root), name)
                if not path.stat().st_size:
                    raise ValueError(f"empty evidence: {name}")
                hashes[name] = digest(path)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        errors.append(f"invalid study evidence: {exc}")
    return {"verdict": "BLOCKED" if errors else ("DECLARED_ONLY" if root is None else "PASS"),
            "paper_type": paper, "contribution_track": spec["contribution_track"],
            "matrix_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest(),
            "evidence_sha256": hashes, "errors": errors, "verified_files": sorted(hashes),
            "summary": {}, "warnings": ["Independent reviewers must assess scope and evidence quality."]}


def evaluate_matrix(spec, paper_type_override=None, verify_dir=None):
    errors, warnings, files = [], [], []
    paper = paper_type_override or spec.get("paper_type")
    track = spec.get("contribution_track")
    if (track in {"formal", "qualitative"} and "diagnostic_design" not in spec
            and "training_evidence" not in spec):
        return scoped_study(spec, paper, verify_dir)
    summary = {}
    result = {"paper_type": paper, "contribution_track": track, "summary": summary,
              "errors": errors, "warnings": warnings, "verified_files": files}
    canonical = json.dumps(spec, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    result["matrix_sha256"] = hashlib.sha256(canonical).hexdigest()
    if verify_dir is not None:
        verify_dir = Path(verify_dir).resolve()
        if not verify_dir.is_dir():
            errors.append(f"verification directory does not exist: {verify_dir}")

    def verify(check, args, path):
        if verify_dir is None:
            return
        try:
            value = check(verify_dir, *args)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(str(exc))
        else:
            if path not in files:
                files.append(path)
            return value

    try:
        if verify_dir is not None:
            from verify_population import verify_if_registered
            population = verify_if_registered(verify_dir, spec)
            if population:
                result["population"] = population
                files.extend(["logs/population.json", "logs/data_gate.json"])
                warnings.extend(population["limits"])
        if (verify_dir is not None and (Path(verify_dir) / "logs/training_plan.json").is_file()
                and (spec.get("training_evidence") or {}).get("frozen") != "logs/training_plan.json"):
            raise ValueError("link the registered logs/training_plan.json via training_evidence")
        design = diagnostic_design(dict(spec, paper_type=paper))
        if design:
            summary["claim_scope"] = design["scope"]
            warnings.append("Bounded diagnostic: " + design["boundary"])
        if paper not in {"long", "short"} or track not in {"method", "diagnostic_analysis", "benchmark_data"}:
            raise ValueError("declare paper_type (long|short) and contribution_track (method|diagnostic_analysis|benchmark_data)")
        datasets, models, baselines = [rows(spec, key) for key in ("datasets", "models", "baselines")]
        dataset_names = unique_names(datasets, "dataset")
        unique_names(models, "model")
        unique_names(baselines, "baseline")
        settings = {d.get("setting") for d in datasets}
        benchmark_ids = {d.get("benchmark_id", d["name"]) for d in datasets}
        if not datasets or (paper == "long" and not design and len(benchmark_ids) < int(
            gate_value("scientific_scale", "long_min_benchmarks", 2)
        ) and not {"closed_pool", "open_domain"} <= settings):
            errors.append("insufficient independent benchmarks or evaluation settings for this profile")
        if paper == "long" and not design and not any(d.get("data_realism") in {"natural", "mixed"} for d in datasets):
            errors.append("long profile requires a documented natural or mixed evaluation split")
        if design and not all(d.get("data_realism") in {"natural", "mixed", "synthetic"} for d in datasets):
            errors.append("state whether each diagnostic population is natural, mixed or synthetic")
        evaluated = set()
        for d in datasets:
            n = count(d.get("evaluated_n"), f"{d['name']} evaluated_n")
            total = count(d.get("split_total"), f"{d['name']} split_total")
            if not 0 < n <= total:
                errors.append(f"{d['name']}: require 0 < evaluated_n <= split_total")
            elif n < float(gate_value("scientific_scale", "full_split_fraction", .9)) * total \
                    and n < int(gate_value("scientific_scale", "full_split_min_items", 2000)) \
                    and not d.get("compute_cap_justification"):
                (errors if paper == "long" else warnings).append(f"{d['name']}: justify partial split coverage")
            if not d.get("split_unit") or d.get("has_leakage_check") is not True:
                errors.append(f"{d['name']}: identify split unit and completed leakage check")
            ids = verify(check_dataset_file, (d,), d.get("evidence_path"))
            if ids:
                evaluated.update((d["name"], item) for item in ids)

        tiers = {"modern_pretrained_llm", "pretrained_transformer"}
        eligible_roles = {"reader", "evaluated", "ranker"}
        if any(m.get("role") not in eligible_roles or not m.get("family") for m in models):
            errors.append("give each evaluated model a family and role")
        families = {m["family"].strip().casefold() for m in models if isinstance(m.get("family"), str) and m["family"].strip()}
        readers = {m["family"].strip().casefold() for m in models if m.get("role") in {"reader", "evaluated"} and isinstance(m.get("family"), str)}
        modern = sum(m.get("model_tier") in tiers for m in models)
        required_families = int(gate_value(
            "scientific_scale",
            "long_min_model_families" if paper == "long" else "short_min_model_families",
            3 if paper == "long" else 2,
        ))
        if len(families) < (1 if design else required_families):
            errors.append("too few distinct evaluated model families for the selected profile")
        if not modern:
            (errors if paper == "long" and not design else warnings).append("no declared modern pretrained comparison model")
        if type(spec.get("upstream_only")) is not bool:
            errors.append("declare upstream_only explicitly")
        if spec.get("upstream_only") or (any(m.get("role") == "ranker" for m in models) and len(readers) < 2):
            if not design:
                (errors if paper == "long" else warnings).append("downstream task closure needs two reader families")
        budgets, loaders = [], set()
        for m in models:
            threshold_keys = {
                "truncation_rate_pct": ("max_truncation_rate_pct", 2),
                "parse_fail_rate_pct": ("max_parse_fail_rate_pct", 2),
                "api_filter_rate_pct": ("max_api_filter_rate_pct", 1),
            }
            for field, threshold in (
                (field, gate_value("scientific_scale", key, fallback))
                for field, (key, fallback) in threshold_keys.items()
            ):
                rate = number(m.get(field), f"{m['name']} {field}")
                if rate < 0 or rate > threshold:
                    errors.append(f"{m['name']}: {field}={rate} outside [0,{threshold}]")
            if m.get("role") in {"reader", "evaluated"} and m.get("max_new_tokens"):
                budgets.append(count(m["max_new_tokens"], "max_new_tokens"))
            loaders.add(m.get("loader_type"))
            if m.get("max_new_tokens") or m.get("model_tier") == "modern_pretrained_llm" or m.get("health_evidence_path"):
                verify(check_model_health, (m, evaluated), m.get("health_evidence_path"))
        budget_ratio = float(gate_value("scientific_scale", "max_generation_budget_ratio", 2))
        if budgets and max(budgets) > budget_ratio * min(budgets) and not spec.get("explicit_budget_ablation"):
            errors.append(f"generation budgets differ by more than {budget_ratio:g}x")
        if {"text_causal", "multimodal_processor"} <= loaders and not spec.get("loader_ablation"):
            errors.append("mixed text and multimodal loaders need a documented comparison")

        method = spec.get("proposed_method", {})
        gain = None
        if "result_replay" in spec and method.get("primary_score") is None:
            raise ValueError("numerical replay requires a proposed_method with primary_score")
        if track == "method" or method.get("primary_score") is not None:
            higher = method.get("higher_is_better", spec.get("higher_is_better"))
            if type(higher) is not bool or not method.get("name") or not method.get("metric"):
                raise ValueError("name the method, primary metric and its Boolean direction")
            proposed = number(method.get("primary_score"), "primary_score")
            simple = [number(b.get("score"), b["name"]) for b in baselines if b.get("kind") == "simple_sanity"]
            if not simple:
                raise ValueError("method comparison needs a measured simple baseline")
            if paper == "long" and track == "method" and not any(
                row.get("kind") in {"closest_published", "strong_non_trivial"} and row.get("score") is not None
                for row in baselines
            ):
                errors.append("long method profile needs a measured nontrivial or closest published comparator")
            best = max(simple) if higher else min(simple)
            delta = (proposed - best) if higher else (best - proposed)
            if best:
                gain = 100 * delta / abs(best)
            if "relative_improvement_pct" in method and (gain is None or not math.isclose(number(method["relative_improvement_pct"], "relative improvement"), gain, abs_tol=.02)):
                errors.append("declared relative gain disagrees with measured scores")
            if method.get("beats_all_simple_baselines") is not None and method["beats_all_simple_baselines"] is not (delta > 0):
                errors.append("simple-baseline win flag contradicts measured scores")
            if method.get("beats_closest_published") is True:
                closest = [number(b.get("score"), b["name"]) for b in baselines if b.get("kind") == "closest_published"]
                if not closest or not all((proposed > x if higher else proposed < x) for x in closest):
                    errors.append("closest published baseline win lacks a matching measured comparison")
            required_gain = float(gate_value("scientific_scale", "long_method_min_relative_gain_pct", 2))
            if track == "method" and paper == "long" and (
                gain is None
                or gain < required_gain
            ):
                errors.append(f"local long method profile requires a measurable {required_gain:g}% relative gain")
            if spec.get("is_multi_call_or_ensemble") and not any(b.get("kind") == "equal_compute_sampling" and b.get("score") is not None for b in baselines):
                errors.append("multi-call method needs a measured equal-compute comparison")
            verify(check_scores, (spec, baselines, method), method.get("score_evidence_path"))

        else:
            primary = spec.get("primary_result", {})
            if not primary.get("metric"):
                raise ValueError("declare a primary_result metric and scorer evidence for this study")
            number(primary.get("value"), "primary_result.value")
            verify(check_primary_result, (spec, primary), primary.get("evidence_path"))
        stats = spec.get("statistics", {})
        if not stats.get("cluster_unit") or stats.get("uses_iid_on_clustered_prompts") is not False:
            errors.append("declare the independent unit and account for repeated observations")
        if stats.get("multiplicity_m_consistent") is False or stats.get("permutation_collision_rate_pct", 0) != 0:
            errors.append("check multiplicity adjustment and permutation identity collisions")
        if ("block_or_domain_ci_crosses_zero_count" in stats or "result_replay" in spec
                or (track == "method" and paper == "long")):
            cross = count(stats.get("block_or_domain_ci_crosses_zero_count"), "domain CIs crossing zero")
            domains = count(stats.get("total_domains_or_corpora"), "total domains")
            if domains == 0 or cross > domains:
                errors.append("invalid domain CI counts")
            elif cross / domains >= float(gate_value("scientific_scale", "max_interval_cross_zero_fraction", .5)):
                (errors if paper == "long" and track == "method" else warnings).append(
                    f"intervals include zero in {cross}/{domains} domains; assess precision before claiming absence")
            verify(check_intervals, (stats, method if method.get("metric") else spec.get("primary_result", {})), stats.get("interval_evidence_path"))
        if method.get("primary_score") is not None:
            comparisons = {
                b["name"]: (proposed - b["score"]) * (1 if higher else -1)
                for b in baselines if b.get("score") is not None
            }
            summary["signed_gain_by_baseline"] = comparisons
            stronger = [b["name"] for b in baselines if b.get("kind") in {"closest_published", "strong_non_trivial"}
                        and b["name"] in comparisons and comparisons[b["name"]] <= 0]
            if stronger:
                warnings.append("limit the claim; no measured advantage over " + ", ".join(stronger))
        if verify_dir is not None and not errors:
            from replay_results import verify_replay
            try:
                if "training_evidence" in spec:
                    result["training_audit"] = verify_training(verify_dir, spec, files)
                result["result_replay"] = verify_replay(verify_dir, spec)
                if "training_evidence" in spec and "training_audit" in result:
                    train = spec["training_evidence"]
                    plan = load_structured(evidence_file(verify_dir, train["frozen"]))["plan"]
                    if "mapping_study" in plan:
                        from mapping_report import effects
                        outcomes = effects(verify_dir, spec, plan, result["result_replay"])
                        result["training_audit"]["mapping_effects"] = outcomes
                        if not outcomes["meets_criterion"]:
                            warnings.append("The predeclared mapping benefit criterion was not met. "
                                            "Report the trade-off or unresolved comparison.")
                if result["result_replay"]["status"] != "REPLAYED":
                    warnings.append(result["result_replay"]["reason"])
                if design:
                    focal = design["primary_condition"]
                    control = design["control_condition"]
                    comparator = spec["result_replay"]["comparator"]
                    for ds, table in result["result_replay"]["conditions"].items():
                        if table[focal]["deltas"][comparator] * table[control]["deltas"][comparator] < 0:
                            warnings.append(f"{ds}: effects have opposite signs in {focal} and {control}. "
                                            "Report both and test the interaction before generalizing.")
            except (OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
                result["result_replay"] = {"status": "BLOCKED"}
                errors.append(f"numeric replay: {exc}")
        audit = spec.get("human_or_witness_audit", {})
        if audit.get("executed") is True:
            verify(check_audit, (audit,), audit.get("receipt_path"))
        elif track == "benchmark_data" and paper == "long":
            errors.append("long benchmark profile requires a completed human audit")
        else:
            warnings.append("no completed human audit declared")
        summary.update(dataset_count=len(dataset_names), model_count=len(models), distinct_families=sorted(families),
                       modern_pretrained_count=modern, relative_gain_pct=gain, human_audit_executed=audit.get("executed") is True)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        errors.append(f"invalid experiment matrix: {exc}")
    result["evidence_sha256"] = {}
    for name in files:
        try:
            result["evidence_sha256"][name] = digest(evidence_file(verify_dir, name))
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    result["verdict"] = "BLOCKED" if errors else ("PASS" if verify_dir is not None else "DECLARED_ONLY")
    return result


def split_inventory(path):
    """Read reported split sizes without equating eligibility with completed evaluation."""
    manifest = load_structured(path)
    counts = []
    def visit(group, item):
        fields = ("eligible", "validation_eligible", "official_validation", "validation_raw",
                  "validation", "test_eligible", "test_raw", "test", "test_sentences", "total")
        sizes = {k: count(item[k], k) for k in fields if k in item and not isinstance(item[k], dict)}
        if any(n < 0 for n in sizes.values()):
            raise ValueError(f"negative count in {group}")
        if sizes:
            counts.append({"group": group, "declared_counts": sizes})
        for k, child in item.items():
            if isinstance(child, dict):
                visit(f"{group}/{k}", child)
    visit(str(manifest.get("dataset") or "root"), manifest)
    if not counts:
        raise ValueError("no recognized split count fields")
    return {"status": "INVENTORY_ONLY", "source_sha256": digest(path), "groups": counts}


def infer_matrix_from_idea_dir(root, paper_type=None):
    matches = [f"logs/experiment_matrix.{suffix}" for suffix in ("yaml", "yml", "json")
               if (root / f"logs/experiment_matrix.{suffix}").is_file()]
    if not matches:
        raise ValueError("missing logs/experiment_matrix.yaml (or .yml/.json); freeze the actual comparisons and evidence paths")
    if len(matches) != 1:
        raise ValueError("keep one active experiment matrix in logs. Archive earlier versions separately")
    return load_structured(evidence_file(root, matches[0]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    inventory = sub.add_parser("inspect-splits", help="Inspect flat or nested split counts before planning the matrix")
    inventory.add_argument("--manifest", required=True, type=Path)
    explicit = sub.add_parser("check")
    explicit.add_argument("--spec", type=Path, required=True)
    explicit.add_argument("--verify-dir", type=Path)
    project = sub.add_parser("audit-idea")
    project.add_argument("--idea-dir", type=Path, required=True)
    for p in (explicit, project):
        p.add_argument("--paper-type", choices=["short", "long"])
        p.add_argument("--output", type=Path)
        p.add_argument("--record-stats", action="store_true")
    args = parser.parse_args()
    if args.mode == "inspect-splits":
        try:
            print(json.dumps(split_inventory(args.manifest), ensure_ascii=False, indent=2))
        except (OSError, ValueError, RuntimeError) as exc:
            parser.error(str(exc))
        return 0
    root = args.verify_dir if args.mode == "check" else args.idea_dir
    try:
        spec = load_structured(args.spec) if args.mode == "check" else infer_matrix_from_idea_dir(root)
        result = evaluate_matrix(spec, args.paper_type, root)
    except (ValueError, OSError, RuntimeError) as exc:
        result = {"verdict": "BLOCKED", "errors": [str(exc)], "warnings": []}
    value = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=args.output.parent, delete=False, encoding="utf8") as handle:
            handle.write(value + "\n")
        Path(handle.name).replace(args.output)
    if args.record_stats:
        if root is None:
            parser.error("--record-stats requires a project directory")
        from record_stats import auto_record_stage
        auto_record_stage(root, phase="scientific_scale_gate", event=result["verdict"],
                          status="passed" if result["verdict"] == "PASS" else "blocked",
                          artifact=str(args.output) if args.output else None)
    print(value)
    return 0 if result["verdict"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
