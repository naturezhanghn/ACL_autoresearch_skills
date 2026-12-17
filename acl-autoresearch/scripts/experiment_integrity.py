#!/usr/bin/env python3
"""Check ground-truth provenance, metric result existence, and eval wiring."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
VALID_GT_SOURCES = {"real_gt", "dataset_label", "human_annotation"}
PROXY_SOURCE = "synthetic_proxy"
FORBIDDEN_GT_SOURCES = {"model_output", "prediction", "pseudo_gt", "reference_model_output"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def resolve(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def nested_get(payload: Any, path: str) -> Any:
    current = payload
    for part in path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise KeyError(path)
        current = current[part]
    return current


def field_present(path: Path, field: str) -> bool:
    if path.suffix.lower() == ".jsonl":
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                return isinstance(item, dict) and field in item
        return False
    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            return field in payload
        if isinstance(payload, list) and payload:
            return isinstance(payload[0], dict) and field in payload[0]
    return False


def check(root: Path, spec: dict[str, Any]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"check": name, "status": status, "detail": detail})

    eval_value = spec.get("eval_script")
    if not isinstance(eval_value, str) or not eval_value:
        add("eval_script", "blocked", "missing eval_script")
        eval_path = None
    else:
        eval_path = resolve(root, eval_value)
        add("eval_script", "pass" if eval_path.exists() else "blocked",
            str(eval_path) if eval_path.exists() else f"not found: {eval_path}")

    split_value = spec.get("split_file")
    split_path = resolve(root, split_value) if isinstance(split_value, str) and split_value else None
    if split_path is None:
        add("split_file", "blocked", "missing split_file")
    else:
        add("split_file", "pass" if split_path.exists() else "blocked",
            str(split_path) if split_path.exists() else f"not found: {split_path}")

    gt = spec.get("ground_truth")
    gt_path = None
    gt_field = ""
    if not isinstance(gt, dict):
        add("ground_truth", "blocked", "ground_truth must be an object")
    else:
        source_type = str(gt.get("source_type", "")).strip()
        gt_value = gt.get("path")
        gt_field = str(gt.get("field", "")).strip()
        if source_type in FORBIDDEN_GT_SOURCES:
            add("ground_truth.source_type", "blocked",
                f"{source_type} cannot serve as dataset ground truth")
        elif source_type in VALID_GT_SOURCES:
            add("ground_truth.source_type", "pass", source_type)
        elif source_type == PROXY_SOURCE:
            if gt.get("proxy_allowed") is True and str(gt.get("proxy_justification", "")).strip():
                add("ground_truth.source_type", "warn",
                    "synthetic proxy accepted only as a labeled proxy; not GT fidelity")
            else:
                add("ground_truth.source_type", "blocked",
                    "synthetic_proxy requires proxy_allowed: true and proxy_justification")
        else:
            add("ground_truth.source_type", "warn",
                f"unrecognized source_type: {source_type or 'missing'}")
        if not isinstance(gt_value, str) or not gt_value:
            add("ground_truth.path", "blocked", "missing ground_truth.path")
        else:
            gt_path = resolve(root, gt_value)
            if not gt_path.exists():
                add("ground_truth.path", "blocked", f"not found: {gt_path}")
            else:
                add("ground_truth.path", "pass", str(gt_path))
                if gt_field and gt_path.suffix.lower() in {".json", ".jsonl"}:
                    present = field_present(gt_path, gt_field)
                    add("ground_truth.field", "pass" if present else "blocked",
                        f"field={gt_field} present={present}")
        if not gt_field:
            add("ground_truth.field", "warn", "field is not declared")

    metrics = spec.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        add("metrics", "blocked", "metrics must be a non-empty list")
        metrics = []
    eval_text = eval_path.read_text(encoding="utf-8", errors="replace") if eval_path and eval_path.exists() else ""
    for index, metric in enumerate(metrics, start=1):
        if not isinstance(metric, dict):
            add(f"metric[{index}]", "blocked", "must be an object")
            continue
        name = str(metric.get("name", "")).strip()
        result_value = metric.get("result_file")
        json_path = str(metric.get("json_path", name)).strip()
        if not name:
            add(f"metric[{index}].name", "blocked", "missing metric name")
            continue
        if not isinstance(result_value, str) or not result_value:
            add(f"metric[{index}].result_file", "blocked", "missing result_file")
            continue
        result_path = resolve(root, result_value)
        if not result_path.exists():
            add(f"metric[{index}].result_file", "blocked", f"not found: {result_path}")
            continue
        try:
            payload = json.loads(result_path.read_text(encoding="utf-8"))
            value = nested_get(payload, json_path)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError("metric value is not numeric")
            number = float(value)
            if not math.isfinite(number):
                raise ValueError("metric value is not finite")
            add(f"metric[{index}].value", "pass", f"{name}={number}")
        except Exception as exc:
            add(f"metric[{index}].value", "blocked", f"{name}: {exc}")
        if not eval_text:
            add(f"metric[{index}].eval_wiring", "warn",
                "eval_script unavailable; cannot verify metric wiring")
        elif name not in eval_text:
            add(f"metric[{index}].eval_wiring", "warn",
                f"metric name {name!r} not found in eval_script; verify dynamic wiring")
        else:
            add(f"metric[{index}].eval_wiring", "pass", "metric name appears in eval_script")

    # Cross-check only a matrix that actually declares one of the requested result files.
    # A partial run need not have a final study matrix. Never execute the submitted evaluator.
    replay_status = "NOT_ASSESSED"
    if any((root / "logs" / f"experiment_matrix.{ext}").is_file() for ext in ("yaml", "yml", "json")):
        from check_scientific_scale import check_scores, infer_matrix_from_idea_dir
        from replay_results import verify_replay
        try:
            matrix = infer_matrix_from_idea_dir(root)
            score_file = matrix.get("proposed_method", {}).get("score_evidence_path")
            if score_file and any(isinstance(m, dict) and isinstance(m.get("result_file"), str)
                                  and resolve(root, m["result_file"]) == resolve(root, score_file) for m in metrics):
                check_scores(root, matrix, matrix.get("baselines", []), matrix["proposed_method"])
                replay = verify_replay(root, matrix)
                replay_status = replay["status"]
                add("result_replay", "pass" if replay_status == "REPLAYED" else "warn",
                    replay.get("reason", replay_status))
        except (TypeError, ValueError, RuntimeError, AttributeError, OSError, KeyError, ArithmeticError) as exc:
            replay_status = "BLOCKED"
            add("result_replay", "blocked", str(exc))
    statuses = {row["status"] for row in checks}
    verdict = "BLOCKED" if "blocked" in statuses else "WARN" if "warn" in statuses else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "root": str(root),
        "verdict": verdict,
        "result_replay": replay_status,
        "checks": checks,
        "note": "The wiring check alone cannot establish a score. See result_replay for numerical coverage.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check an integrity specification")
    p_check.add_argument("--spec", required=True)
    p_check.add_argument("--root", default=".")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).expanduser().resolve()
    payload = check(root, load_structured(Path(args.spec).expanduser().resolve()))
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if payload["verdict"] == "PASS":
        return 0
    return 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
