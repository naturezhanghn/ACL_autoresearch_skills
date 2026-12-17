#!/usr/bin/env python3
"""Run a bounded, Git-backed metric optimization loop.

The agent makes one scoped code change, then calls `run-iteration`. This helper
commits the change, runs Verify and Guard, keeps a real improvement, and reverts
everything else. It never pushes or publishes.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import operator
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured, normalize_contract
from run_state import state_lock


SCHEMA_VERSION = "1.0"
RESULTS_COLUMNS = (
    "iteration",
    "timestamp",
    "commit",
    "metric",
    "delta",
    "guard",
    "status",
    "description",
    "elapsed_sec",
    "exit_code",
)
NUMBER_RE = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def slug(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-")
    return value[:80] or "loop"


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def validate_config(raw: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_contract(raw)
    config = {
        "schema_version": SCHEMA_VERSION,
        "goal": normalized["goal"],
        "scope": normalized["scope"],
        "readonly_paths": normalized["readonly_paths"],
        "program_file": normalized.get("program_file", ""),
        "fixed_budget_seconds": normalized.get("fixed_budget_seconds"),
        "budget_tolerance_seconds": normalized["budget_tolerance_seconds"],
        "metric": normalized["search_metric"],
        "search_metric": normalized["search_metric"],
        "acceptance_metric": normalized["acceptance_metric"],
        "direction": normalized["direction"],
        "verify": normalized["verify"],
        "guard": normalized["guard"],
        "holdout_verify": normalized["holdout_verify"],
        "iterations": normalized["iterations"],
        "min_delta": normalized["min_delta"],
        "metric_regex": normalized["metric_regex"],
        "command_timeout_sec": normalized["command_timeout_sec"],
        "repo_root": normalized["repo_root"],
        "success_predicate": normalized["success_predicate"],
        "forks": normalized["forks"],
        "guided_fraction": normalized["guided_fraction"],
    }
    if "holdout_target" in normalized:
        config["holdout_target"] = normalized["holdout_target"]
    return config


def target_status(config, metric):
    """Evaluate only an explicitly structured scalar target. Never execute predicate text."""
    target = config.get("holdout_target")
    if target is None:
        return "REQUIRES_REVIEW" if config.get("success_predicate") else "UNSPECIFIED"
    compare = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}
    return "MET" if compare[target["operator"]](metric, target["value"]) else "NOT_MET"


def frozen_config(run_dir, state):
    raw = (run_dir / "config_snapshot.json").read_bytes()
    if state.get("config_sha256") and hashlib.sha256(raw).hexdigest() != state["config_sha256"]:
        raise RuntimeError("the frozen experiment configuration changed after the baseline")
    return json.loads(raw)


def git(repo: Path, *args: str, check: bool = True) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout.strip()


def repo_root(config: dict[str, Any], override: str | None) -> Path:
    root = Path(override or config.get("repo_root") or Path.cwd()).expanduser().resolve()
    if not (root / ".git").exists():
        raise ValueError(f"not a git repository root: {root}")
    return root


def changed_files(repo: Path) -> list[str]:
    tracked = [x for x in git(repo, "diff", "--name-only", "HEAD").splitlines() if x]
    untracked = [
        x for x in git(repo, "ls-files", "--others", "--exclude-standard").splitlines() if x
    ]
    return sorted(set(tracked + untracked))


def exclude_run_dir(changes: list[str], repo: Path, run_dir: Path) -> list[str]:
    try:
        rel = run_dir.resolve().relative_to(repo.resolve())
    except ValueError:
        return changes
    kept = []
    for path in changes:
        candidate = Path(path)
        if candidate == rel or rel in candidate.parents:
            continue
        kept.append(path)
    return kept


def in_scope(path: str, patterns: list[str]) -> bool:
    normalized = path.replace(os.sep, "/")
    return any(
        fnmatch.fnmatch(normalized, pattern)
        or fnmatch.fnmatch(normalized, pattern.rstrip("/") + "/**")
        for pattern in patterns
    )


def parse_metric(output: str, metric_regex: str) -> float:
    if metric_regex:
        match = re.search(metric_regex, output, re.MULTILINE)
        if not match:
            raise ValueError("metric_regex did not match Verify output")
        token = match.group(1) if match.groups() else match.group(0)
    else:
        matches = NUMBER_RE.findall(output)
        if not matches:
            raise ValueError("Verify output contains no numeric metric")
        token = matches[-1]
    value = float(token)
    if value != value or value in {float("inf"), float("-inf")}:
        raise ValueError("metric must be finite")
    return value


def run_logged(
    command: str,
    repo: Path,
    timeout_sec: int,
    log_path: Path,
) -> tuple[int, str, str, float]:
    started = time.monotonic()
    try:
        proc = subprocess.run(
            command,
            cwd=repo,
            shell=True,
            text=True, encoding="utf-8", errors="replace",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
        )
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        stderr = ((exc.stderr or "") if isinstance(exc.stderr, str) else "") + "\nTIMEOUT"
        code = 124
    elapsed = time.monotonic() - started
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(
        f"$ {command}\n\n[stdout]\n{stdout}\n[stderr]\n{stderr}\n[exit={code} elapsed={elapsed:.3f}s]\n",
        encoding="utf-8",
    )
    return code, stdout, stderr, elapsed


def append_tsv(path: Path, row: list[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = "\t".join(str(x).replace("\t", " ").replace("\n", " ") for x in row)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def write_tsv_header(path: Path, direction: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# metric_direction: {direction}\n" + "\t".join(RESULTS_COLUMNS) + "\n",
        encoding="utf-8",
    )


def load_state(run_dir: Path) -> dict[str, Any]:
    path = run_dir / "loop_state.json"
    if not path.exists():
        raise FileNotFoundError(f"loop state not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(run_dir: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    atomic_write_json(run_dir / "loop_state.json", state)


def write_handoff(run_dir: Path, state: dict[str, Any]) -> None:
    artifacts = ["config_snapshot.json", "loop_state.json", "results.tsv"]
    for name in ("holdout.json", "summary.json"):
        if (run_dir / name).exists():
            artifacts.append(name)
    atomic_write_json(
        run_dir / "handoff.json",
        {
            "schema_version": SCHEMA_VERSION,
            "source": "metric_loop",
            "timestamp": utc_now(),
            "goal": state["goal"],
            "search_metric": state.get("search_metric", state["metric"]),
            "acceptance_metric": state.get("acceptance_metric", ""),
            "program_file": state.get("program_file", ""),
            "readonly_paths": state.get("readonly_paths", []),
            "fixed_budget_seconds": state.get("fixed_budget_seconds"),
            "budget_tolerance_seconds": state.get("budget_tolerance_seconds", 30.0),
            "direction": state["direction"],
            "iteration": state["iteration"],
            "best_metric": state["best_metric"],
            "best_commit": state["best_commit"],
            "pending_verify": state["pending_verify"],
            "holdout": state.get("holdout"),
            "target_status": (state.get("holdout") or {}).get("target_status", "NOT_EVALUATED"),
            "success_predicate": state.get("success_predicate", ""),
            "artifacts": artifacts,
        },
    )


def measure(
    config: dict[str, Any],
    repo: Path,
    run_dir: Path,
    iteration: int,
    label: str,
) -> dict[str, Any]:
    verify_code, verify_out, verify_err, verify_elapsed = run_logged(
        config["verify"],
        repo,
        config["command_timeout_sec"],
        run_dir / "logs" / f"{label}-verify.log",
    )
    result: dict[str, Any] = {
        "verify_exit": verify_code,
        "verify_stdout": verify_out,
        "verify_stderr": verify_err,
        "elapsed_sec": verify_elapsed,
        "metric": None,
        "guard": "-",
        "guard_exit": None,
        "error": None,
    }
    if verify_code != 0:
        result["error"] = f"verify_exit_{verify_code}"
        return result
    try:
        result["metric"] = parse_metric(verify_out, config["metric_regex"])
    except Exception as exc:
        result["error"] = f"metric_error: {exc}"
        return result
    if config["guard"]:
        result["guard"] = "pass"
        for index, guard_command in enumerate(config["guard"], start=1):
            guard_code, _, _, _ = run_logged(
                guard_command,
                repo,
                config["command_timeout_sec"],
                run_dir / "logs" / f"{label}-guard-{index}.log",
            )
            result["guard_exit"] = guard_code
            if guard_code != 0:
                result["guard"] = "fail"
                result["error"] = "guard_failed"
                break
    if result["error"] is None and config.get("fixed_budget_seconds") is not None:
        budget = float(config["fixed_budget_seconds"])
        tolerance = float(config.get("budget_tolerance_seconds", 30.0))
        low, high = max(0.0, budget - tolerance), budget + tolerance
        if not low <= verify_elapsed <= high:
            result["error"] = (
                f"budget_mismatch: {verify_elapsed:.3f}s outside "
                f"[{low:.3f}, {high:.3f}]"
            )
    return result


def cmd_init(args: argparse.Namespace) -> int:
    config = validate_config(load_structured(Path(args.config).expanduser().resolve()))
    repo = repo_root(config, args.repo)
    if git(repo, "status", "--porcelain"):
        raise RuntimeError("baseline requires a clean Git working tree")
    run_dir = Path(args.run_dir).expanduser().resolve()
    if run_dir.exists() and any(run_dir.iterdir()):
        raise FileExistsError(f"run directory is not empty: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(run_dir / "config_snapshot.json", config)
    baseline = measure(config, repo, run_dir, 0, "iteration-000")
    if baseline["error"]:
        raise RuntimeError(f"baseline failed: {baseline['error']}")
    commit = git(repo, "rev-parse", "HEAD")
    state = {
        "schema_version": SCHEMA_VERSION,
        "created_at": utc_now(),
        "config_sha256": hashlib.sha256((run_dir / "config_snapshot.json").read_bytes()).hexdigest(),
        "updated_at": utc_now(),
        "goal": config["goal"],
        "program_file": config["program_file"],
        "readonly_paths": config["readonly_paths"],
        "fixed_budget_seconds": config["fixed_budget_seconds"],
        "budget_tolerance_seconds": config["budget_tolerance_seconds"],
        "metric": config["metric"],
        "search_metric": config["search_metric"],
        "acceptance_metric": config["acceptance_metric"],
        "direction": config["direction"],
        "iterations": config["iterations"],
        "forks": config["forks"],
        "guided_fraction": config["guided_fraction"],
        "success_predicate": config["success_predicate"],
        "iteration": 0,
        "baseline_metric": baseline["metric"],
        "best_metric": baseline["metric"],
        "best_commit": commit,
        "last_commit": commit,
        "pending_verify": False,
        "holdout": None,
        "history": [],
    }
    write_tsv_header(run_dir / "results.tsv", config["direction"])
    append_tsv(
        run_dir / "results.tsv",
        [0, utc_now(), commit, baseline["metric"], 0, baseline["guard"], "baseline", "initial state",
         round(baseline["elapsed_sec"], 3), baseline["verify_exit"]],
    )
    save_state(run_dir, state)
    write_handoff(run_dir, state)
    print(json.dumps({"run_dir": str(run_dir), "baseline": state}, indent=2, ensure_ascii=False))
    return 0


def improvement(metric: float, incumbent: float, direction: str, min_delta: float) -> tuple[float, bool]:
    delta = metric - incumbent
    gain = delta if direction == "higher_is_better" else -delta
    return delta, gain > 0 and gain >= min_delta


def cmd_run_iteration(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).expanduser().resolve()
    state = load_state(run_dir)
    config = frozen_config(run_dir, state)
    if state.get("frozen_commit") or state.get("holdout") is not None:
        raise RuntimeError("search is closed after holdout confirmation begins")
    if state["iteration"] >= state["iterations"]:
        raise RuntimeError("iteration budget exhausted")
    repo = repo_root(config, args.repo)
    changes = exclude_run_dir(changed_files(repo), repo, run_dir)
    if not changes:
        append_tsv(
            run_dir / "results.tsv",
            [state["iteration"] + 1, utc_now(), "", state["best_metric"], 0, "-", "no-op",
             args.description, 0, 0],
        )
        state["iteration"] += 1
        save_state(run_dir, state)
        write_handoff(run_dir, state)
        print(json.dumps({"status": "no-op", "iteration": state["iteration"]}, indent=2))
        return 0
    readonly = [
        path
        for path in changes
        if config.get("readonly_paths") and in_scope(path, config["readonly_paths"])
    ]
    if readonly:
        raise RuntimeError(f"changes touch read-only paths: {readonly}")
    outside = [path for path in changes if not in_scope(path, config["scope"])]
    if outside:
        raise RuntimeError(f"changes outside Scope: {outside}")
    iteration = state["iteration"] + 1
    git(repo, "add", "--", *changes)
    git(repo, "commit", "-m", f"experiment: {args.description}")
    commit = git(repo, "rev-parse", "HEAD")
    measured = measure(config, repo, run_dir, iteration, f"iteration-{iteration:03d}")
    status = "keep"
    delta = 0.0
    if measured["error"] == "guard_failed":
        status = "guard-fail"
    elif measured["error"] and measured["error"].startswith("budget_mismatch"):
        status = "budget-error"
    elif measured["error"]:
        status = "crash" if measured["error"].startswith("verify_exit") else "metric-error"
    else:
        delta, better = improvement(
            measured["metric"], state["best_metric"], state["direction"], config["min_delta"]
        )
        if not better:
            status = "discard"
    if status == "keep":
        state["best_metric"] = measured["metric"]
        state["best_commit"] = commit
        state["last_commit"] = commit
    else:
        git(repo, "revert", "--no-edit", commit)
        state["last_commit"] = git(repo, "rev-parse", "HEAD")
    record_commit = commit if status == "keep" else "-"
    append_tsv(
        run_dir / "results.tsv",
        [iteration, utc_now(), record_commit, measured["metric"], round(delta, 8), measured["guard"],
         status, args.description, round(measured["elapsed_sec"], 3), measured["verify_exit"]],
    )
    state["iteration"] = iteration
    state["history"].append(
        {
            "iteration": iteration,
            "commit": commit,
            "status": status,
            "metric": measured["metric"],
            "delta": round(delta, 8),
            "description": args.description,
            "artifact": f"logs/iteration-{iteration:03d}-verify.log",
        }
    )
    state["pending_verify"] = status == "keep"
    save_state(run_dir, state)
    write_handoff(run_dir, state)
    print(json.dumps({"status": status, "iteration": iteration, "metric": measured["metric"],
                      "delta": delta, "commit": commit}, indent=2))
    return 0 if status in {"keep", "discard", "no-op"} else 1


def cmd_finalize(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).expanduser().resolve()
    state = load_state(run_dir)
    config = frozen_config(run_dir, state)
    if not config["holdout_verify"]:
        raise RuntimeError("no holdout_verify configured")
    repo = repo_root(config, args.repo)
    if state.get("holdout") is not None:
        atomic_write_json(run_dir / "holdout.json", state["holdout"])
        write_handoff(run_dir, state)
        print(json.dumps(state["holdout"], indent=2, ensure_ascii=False))
        return 4 if args.require_target and state["holdout"].get("target_status") != "MET" else 0
    # A revert may change HEAD while restoring the winning tracked tree.
    head_tree = git(repo, "rev-parse", "HEAD^{tree}")
    winning_tree = git(repo, "rev-parse", state["best_commit"] + "^{tree}")
    if head_tree != winning_tree or exclude_run_dir(changed_files(repo), repo, run_dir):
        raise RuntimeError("holdout requires the clean selected candidate tree")
    state["frozen_commit"] = state["best_commit"]
    save_state(run_dir, state)
    code, out, _err, elapsed = run_logged(
        config["holdout_verify"],
        repo,
        config["command_timeout_sec"],
        run_dir / "logs" / "holdout-verify.log",
    )
    if code != 0:
        raise RuntimeError(f"holdout_verify failed with exit {code}")
    metric = parse_metric(out, config["metric_regex"])
    payload = {
        "timestamp": utc_now(),
        "holdout_metric": metric,
        "holdout_target": config.get("holdout_target"),
        "target_status": target_status(config, metric),
        "candidate_commit": state["frozen_commit"],
        "candidate_tree": winning_tree,
        "acceptance_metric": config.get("acceptance_metric", ""),
        "success_predicate": config.get("success_predicate", ""),
        "best_search_metric": state["best_metric"],
        "elapsed_sec": round(elapsed, 3),
        "note": "Search is closed. target_status covers only the declared scalar threshold. Review any text predicate separately.",
    }
    state["holdout"] = payload
    state["pending_verify"] = False
    save_state(run_dir, state)
    atomic_write_json(run_dir / "holdout.json", payload)
    write_handoff(run_dir, state)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 4 if args.require_target and payload["target_status"] != "MET" else 0


def cmd_summary(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).expanduser().resolve()
    state = load_state(run_dir)
    results = []
    for line in (run_dir / "results.tsv").read_text(encoding="utf-8").splitlines()[2:]:
        if line.strip():
            results.append(line.split("\t"))
    counts: dict[str, int] = {}
    for row in results:
        counts[row[6]] = counts.get(row[6], 0) + 1
    baseline = state["baseline_metric"]
    best = state["best_metric"]
    if state["direction"] == "higher_is_better":
        gain = best - baseline
        pct = (gain / abs(baseline) * 100) if baseline else None
    else:
        gain = baseline - best
        pct = (gain / abs(baseline) * 100) if baseline else None
    payload = {
        "idea": state["goal"],
        "search_metric": state.get("search_metric", state["metric"]),
        "acceptance_metric": state.get("acceptance_metric", ""),
        "program_file": state.get("program_file", ""),
        "fixed_budget_seconds": state.get("fixed_budget_seconds"),
        "budget_tolerance_seconds": state.get("budget_tolerance_seconds", 30.0),
        "success_predicate": state.get("success_predicate", ""),
        "iterations_run": state["iteration"],
        "baseline": baseline,
        "best": best,
        "gain": gain,
        "gain_pct": pct,
        "best_commit": state["best_commit"],
        "pending_holdout": state["holdout"] is None,
        "target_status": (state.get("holdout") or {}).get("target_status", "NOT_EVALUATED"),
        "status_counts": counts,
    }
    atomic_write_json(run_dir / "summary.json", payload)
    write_handoff(run_dir, state)
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="establish baseline and initialize a loop")
    p_init.add_argument("--config", required=True)
    p_init.add_argument("--run-dir", required=True)
    p_init.add_argument("--repo")
    p_init.set_defaults(func=cmd_init)

    p_run = sub.add_parser("run-iteration", help="commit, verify, keep, or revert one change")
    p_run.add_argument("--run-dir", required=True)
    p_run.add_argument("--description", required=True)
    p_run.add_argument("--repo")
    p_run.set_defaults(func=cmd_run_iteration)

    p_final = sub.add_parser("finalize", help="run the independent holdout verify")
    p_final.add_argument("--run-dir", required=True)
    p_final.add_argument("--repo")
    p_final.add_argument("--require-target", action="store_true",
                         help="return 4 if the scalar threshold is absent or unmet, preserving the measurement")
    p_final.set_defaults(func=cmd_finalize)

    p_summary = sub.add_parser("summary", help="summarize the run")
    p_summary.add_argument("--run-dir", required=True)
    p_summary.set_defaults(func=cmd_summary)

    args = parser.parse_args()
    try:
        if args.command in {"run-iteration", "finalize", "summary"}:
            state_path = Path(args.run_dir).expanduser().resolve() / "loop_state.json"
            with state_lock(state_path):
                return args.func(args)
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
