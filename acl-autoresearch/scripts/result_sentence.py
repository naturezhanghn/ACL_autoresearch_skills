"""Render and verify an opt-in, typed result span, separate from free manuscript prose."""

FORMAT = "paired-results-v1"


def require(condition, why):
    if not condition:
        raise ValueError(why)


def scope(context, split, pair):
    return f"{context}, {split}. {pair['n_units']} observations, {pair['n_clusters']} clusters."


def context(tag):
    dataset, condition = tag["dataset"], tag["condition"]
    require(isinstance(dataset, str) and dataset.strip(), "missing result dataset")
    require(condition is None or (isinstance(condition, str) and condition.strip()), "invalid result condition")
    return dataset if condition is None else f"{dataset} ({condition})"


def render(tag, evidence, values):
    """Use the ordered score records as the only source of names, metric, units and direction."""
    require(isinstance(tag, dict) and set(tag) == {"language", "dataset", "condition"}, "invalid result_sentence")
    lang = tag["language"]
    require(lang in ("en", "zh"), "choose en or zh")
    where = context(tag)
    require(len(evidence) == len(values) == 6, "bind two scores, difference, confidence and both interval endpoints")
    first = evidence[0]
    method, other = first["method"], first["comparator"]
    require(isinstance(other, str) and other and method != other, "missing or identical comparator")
    prefix = "paired." if tag["condition"] is not None else f"intervals.{tag['dataset']}."
    fields = ["scores." + method, "scores." + other, "deltas." + other, "confidence",
              prefix + "low", prefix + "high"]
    for i, (record, field) in enumerate(zip(evidence, fields)):
        require(record["kind"] == "experiment" and record["json_path"] == field, "incorrect result field order")
        require(all(record[k] == first[k] for k in ("metric", "method", "run_id", "split", "comparator")),
                "mixed result identities")
        if tag["condition"] is not None:
            require((record["dataset"], record["condition"]) == (tag["dataset"], tag["condition"]),
                    "different dataset or condition in result sentence")
        else:
            require("dataset" not in record and "condition" not in record, "mixed result scopes")
        file_index = 0 if i < 3 or tag["condition"] is not None else 3
        require(record["path"] == evidence[file_index]["path"], "mixed result sources")

    rates = values[0][1] == "percent"
    score, diff = ("percent", "percentage_points") if rates else ("decimal", "decimal")
    require([v[1] for v in values] == [score, score, diff, "percent", diff, diff],
            "use the correct units for scores, differences and confidence")
    require(len({values[i][2] for i in (0, 1, 2, 4, 5)}) == 1, "inconsistent display precision")
    require(values[4][0] <= values[5][0], "inverted interval")

    def number(i):
        value, unit, _ = values[i]
        sign = "+" if i in (2, 4, 5) and value > 0 else ""
        return sign + format(abs(value) if value == 0 else value, "f") + ("%" if unit == "percent" else "")

    left, right, delta, level, low, high = map(number, range(6))
    points = (" 个百分点" if lang == "zh" else " pp") if rates else ""
    name = first["metric"]
    metric = {"acc": "accuracy", "macro_f1": "macro-F1", "exact_match": "exact match"}.get(name.lower(), name)
    if lang == "zh":
        metric = {"accuracy": "准确率", "macro-F1": "宏平均 F1", "exact match": "精确匹配率"}.get(metric, metric)
        return (f"在 {where} 上，{method} 和 {other} 的{metric}分别为 {left} 和 {right}。"
                f"{method} 减去 {other} 为 {delta}{points}（{level} 置信区间 [{low}, {high}]{points}）。")
    return (f"On {where}, {metric} was {left} for {method} and {right} for {other}. "
            f"The difference ({method} minus {other}) was {delta}{points} ({level} CI [{low}, {high}]{points}).")


def check_replay(claim, replay):
    """The stored statement metadata must also agree with the recomputed population."""
    tag = claim["result_sentence"]
    first = claim["evidence"][0]
    require(replay.get("status") == "REPLAYED" and all(first[k] == replay[k]
            for k in ("run_id", "split", "method", "metric")), "sentence differs from the active run")
    ds, cond, other = tag["dataset"], tag["condition"], first["comparator"]
    if cond is None:
        pairs = [p for p in replay["paired"] if p["dataset"] == ds and p["baseline"] == other]
        require(not replay.get("design") and len(replay["paired"]) == len(pairs) == 1,
                "missing the matching pooled comparison")
        pair = pairs[0]
    else:
        pair = replay["conditions"][ds][cond]["paired"][other]
    require(claim["scope"] == scope(context(tag), replay["split"], pair),
            "reported split, observations or clusters differ from replay")
    require(claim["includes_zero"] is (pair["low"] <= 0 <= pair["high"]),
            "zero-coverage flag differs from the unrounded interval")


def decision(study):
    effects = (study.get("training_audit") or {}).get("mapping_effects")
    if effects:
        return {k: effects[k] for k in ("primary_dataset", "primary_condition", "meets_criterion", "reasons")}
    return None
