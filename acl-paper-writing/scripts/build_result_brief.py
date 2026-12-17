#!/usr/bin/env python3
"""Draft scoped, numerically linked result sentences from the current verified study.

Requires the sibling acl-autoresearch skill. This creates a separate brief for the
author to inspect. It never edits the paper, selects a winner or overwrites a claim map.
"""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
from pathlib import Path
import sys


def require(condition, why):
    if not condition:
        raise ValueError(why)


def format_pair(root, replay, scores, dataset, condition, other, pair, language, precision):
    from check_claim_map import display_value
    from contract_lib import load_structured
    import result_sentence

    method = replay["method"]
    percentage = replay["unit"] in {"fraction", "percent"}
    value_unit = "percent" if percentage else "decimal"
    difference_unit = "percentage_points" if percentage else "decimal"
    scoped = condition is not None
    table = scores["conditions"][dataset][condition] if scoped else scores
    evidence, values = [], []

    def entry(location, unit, places, interval=False):
        src = replay["intervals_path"] if interval and not scoped else replay["scores_path"]
        item = dict(kind="experiment", path=src, metric=replay["metric"], method=method, comparator=other,
                    split=replay["split"], run_id=replay["run_id"], json_path=location,
                    display=dict(unit=unit, decimals=places))
        if scoped:
            item.update(dataset=dataset, condition=condition)
        values.append(display_value(root / src, item))
        evidence.append(item)

    def endpoint(key):
        return "paired." + key if scoped else "intervals." + dataset + "." + key

    # If rounding a nonzero value to zero would hide direction, show more precision.
    places = precision
    delta = table["deltas"][other]
    require(abs(delta - pair["estimate"]) <= 1e-9, "a pooled difference cannot be paired with a subset interval")
    factor = 100 if replay["unit"] == "fraction" else 1
    while any(0 < abs(Decimal(str(n))*factor) < Decimal(5).scaleb(-places-1)
              for n in (delta, pair["low"], pair["high"])):
        places += 1
    require(places <= 9, "choose a domain-appropriate display for this very small difference")
    entry("scores." + method, value_unit, places)
    entry("scores." + other, value_unit, places)
    entry("deltas." + other, difference_unit, places)
    interval = table["paired"][other] if scoped else load_structured(root / replay["intervals_path"])
    conf = Decimal(str(interval["confidence"])) * 100
    require(conf.is_finite() and 0 < conf < 100, "invalid confidence level")
    conf_places = max(0, -conf.normalize().as_tuple().exponent)
    entry("confidence", "percent", conf_places, interval=True)
    entry(endpoint("low"), difference_unit, places, interval=True)
    entry(endpoint("high"), difference_unit, places, interval=True)
    tag = dict(language=language, dataset=dataset, condition=condition)
    text = result_sentence.render(tag, evidence, values)
    return dict(text=text, type="supporting", wording_strength="single_setting", status="supported",
                result_sentence=tag, scope=result_sentence.scope(result_sentence.context(tag), replay["split"], pair),
                evidence=evidence, includes_zero=pair["low"] <= 0 <= pair["high"])


def build(root, language="en", precision=2):
    scripts = Path(__file__).resolve().parents[2] / "acl-autoresearch/scripts"
    require((scripts / "scientific_handoff.py").is_file(), "install acl-autoresearch beside acl-paper-writing")
    sys.path.insert(0, str(scripts))
    try:
        return _build(root, language, precision)
    finally:
        sys.path.pop(0)


def _build(root, language, precision):
    from scientific_handoff import current_study
    import result_sentence
    from check_scientific_scale import evidence_file, load_structured, digest
    from check_claim_map import check_claim_map
    require(language in ("en", "zh") and type(precision) is int and 1 <= precision <= 9,
            "choose en or zh and 1 through 9 decimal places")
    study = current_study(root)
    replay = study.get("result_replay", {})
    require(replay.get("status") == "REPLAYED", "require a fully replayed empirical result")
    scores = load_structured(evidence_file(root, replay["scores_path"]))
    claims = []
    notes = []
    design = replay.get("design")
    evidence = study.get("training_audit") or {}
    comparator = replay["comparator"]
    if design:
        comparisons = []
        for name, table in replay["conditions"].items():
            for c in [design["primary_condition"], design["control_condition"]]:
                row = table[c]
                for other in dict.fromkeys([comparator, *sorted(row["paired"])]):
                    comparisons.append((name, c, other, row["paired"][other]))
        notes.append(design["boundary"])
    else:
        require(len(replay["paired"]) == 1, "a pooled score needs its own pooled interval. Write up separate corpora independently")
        pair = replay["paired"][0]
        comparisons = [(pair["dataset"], None, comparator, pair)]
    for i, (ds, c, baseline, record) in enumerate(comparisons, 1):
        claim = format_pair(root, replay, scores, ds, c, baseline, record, language, precision)
        claims.append(dict(id=f"R{i}", **claim))
    if any(r["includes_zero"] for r in claims):
        notes.append("区间包含零时，方向尚未确定。等效结论需要预先论证的界值与合适检验。"
                     if language == "zh" else "An interval containing zero leaves direction unresolved. "
                     "An equivalence claim requires justified prespecified margins and an appropriate test.")
    if evidence:
        notes.append("另列每个随机种子的结果。这里的区间只描述这些固定训练结果下的样本差异。"
                     if language == "zh" else "Report individual training seeds separately. "
                     "These intervals condition on the fitted models.")
    rule = result_sentence.decision(study)
    if rule:
        if not rule["meets_criterion"]:
            notes.append("预设收益判据未达成。说明哪项比较未通过，并保留对照结果。"
                         if language == "zh" else "The registered benefit criterion was unmet. "
                         "State which comparison failed and retain the control results.")
    brief = dict(brief_format=result_sentence.FORMAT, claims=claims, checks_before_use=notes, registered_decision=rule,
                 matrix_sha256=study["matrix_sha256"], inputs=study["evidence_sha256"])
    checked = check_claim_map(brief, root, strict=True)
    require(checked["verdict"] == "PASS", " | ".join(checked["errors"] + checked["warnings"]))
    require(all(digest(evidence_file(root, k)) == h for k, h in brief["inputs"].items()),
            "source changed while building the brief")
    return brief


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="new result brief JSON")
    p.add_argument("--language", choices=("en", "zh"), default="en")
    p.add_argument("--decimals", type=int, default=2)
    args = p.parse_args()
    try:
        result = build(args.root.resolve(strict=True), args.language, args.decimals)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, allow_nan=False, indent=2)
            f.write("\n")
        print(json.dumps(dict(sentences=len(result["claims"]), decision=result["registered_decision"],
                              notes=result["checks_before_use"]), ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, ArithmeticError, RuntimeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
