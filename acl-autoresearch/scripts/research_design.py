"""Check that a narrow diagnostic has testable rival predictions and an observable control."""


def meaningful(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip().casefold() not in {
        "tbd", "todo", "n/a", "...", "none", "unknown", "placeholder", "[todo]",
    }


def contrast_errors(design):
    if not isinstance(design, dict):
        return ["give the decisive comparison as an object"]
    fields = ("rival_explanation", "prediction", "rival_prediction", "held_fixed", "inconclusive_if")
    errors = [f"missing {key}" for key in fields if not meaningful(design.get(key))]
    if not errors and " ".join(design["prediction"].casefold().split()) == " ".join(
        design["rival_prediction"].casefold().split()
    ):
        errors.append("the two explanations must predict different observations")
    return errors


def diagnostic_design(spec):
    """Opt in for paired categorical diagnostics on the named systems only.

    A long study requires a second measured contrast. This profile does not
    establish population generality and cannot be used to evaluate a new method.
    """
    if "diagnostic_design" not in spec:
        return None
    if spec.get("contribution_track") != "diagnostic_analysis":
        raise ValueError("diagnostic_design only applies to diagnostic_analysis")
    design = spec["diagnostic_design"]
    issues = contrast_errors(design)
    if issues:
        raise ValueError("diagnostic_design: " + " | ".join(issues))
    if design.get("generalization") != "named_systems_only":
        raise ValueError("this design is restricted to the named systems and settings")
    for key in ("scope", "boundary", "condition_field", "primary_condition", "control_condition"):
        if not meaningful(design.get(key)):
            raise ValueError(f"diagnostic_design needs {key}")
    if design["primary_condition"].strip().casefold() == design["control_condition"].strip().casefold():
        raise ValueError("diagnostic_design needs distinct primary and control conditions")
    replay = spec.get("result_replay")
    if not isinstance(replay, dict) or replay.get("kind") != "exact_label":
        raise ValueError("bounded categorical diagnostics require result_replay with exact_label")
    reserved = ["id", "dataset", "split", replay.get("gold_field", "gold"), replay.get("cluster_field")]
    reserved.extend(d.get("id_column") for d in spec.get("datasets", []) if isinstance(d, dict))
    if design["condition_field"] in reserved:
        raise ValueError("give a design condition independent of item ID and gold field")
    reference = replay.get("comparator")
    sensitivity = design.get("sensitivity_comparator")
    measured = {b["name"] for b in spec.get("baselines", []) if isinstance(b, dict)
                and meaningful(b.get("name")) and b.get("score") is not None}
    if not meaningful(reference) or reference not in measured:
        raise ValueError("bounded diagnostic needs a measured comparator")
    if spec.get("paper_type") == "long" or sensitivity is not None:
        if not meaningful(sensitivity) or sensitivity not in measured or sensitivity == reference:
            raise ValueError("name a different measured sensitivity_comparator for this diagnostic")
    return design
