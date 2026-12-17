#!/usr/bin/env python3
"""Shared normalization for ACL autoresearch experiment contracts."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # JSON remains available on minimal installations.
    yaml = None


SCHEMA_VERSION = "1.0"
DEFAULT_ITERATIONS = 25
DEFAULT_FORKS = 4
DEFAULT_GUIDED_FRACTION = 0.5

SECRET_RE = re.compile(
    r"(?i)(?:sk-[A-Za-z0-9_-]{20,}|github_pat_|hf_[A-Za-z0-9]{30,}|"
    r"AKIA[0-9A-Z]{16}|BEGIN .*PRIVATE KEY|Bearer [A-Za-z0-9._-]{20,}|"
    r"(?:api[_-]?key|secret|password|access_key|auth_token)\s*[:=]\s*\S+)"
)
DANGEROUS_PATTERNS = (
    r"\brm\s+-[^\n]*r[^\n]*f",
    r"\bgit\s+push\b",
    r"\bgit\s+reset\s+--hard\b",
    r"\bgit\s+clean\s+-[^\n]*f",
    r"\bfind\b[^\n]*\s-delete\b",
    r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sh|bash|zsh|python)\b",
    r"\bmkfs(?:\.[A-Za-z0-9]+)?\b",
    r"\bshutdown\b|\breboot\b",
    r">\s*/dev/(?:sd|nvme|mmcblk|md|dm-)",
)
ALLOWED_FIELDS = {
    "schema_version",
    "goal",
    "scope",
    "editable_paths",
    "readonly_paths",
    "program_file",
    "fixed_budget_seconds",
    "budget_tolerance_seconds",
    "search_metric",
    "metric",
    "acceptance_metric",
    "holdout_target",
    "direction",
    "verify",
    "guard",
    "holdout_verify",
    "iterations",
    "min_delta",
    "metric_regex",
    "command_timeout_sec",
    "repo_root",
    "success_predicate",
    "forks",
    "guided_fraction",
    "notes",
}


class ContractError(ValueError):
    """Raised when an experiment contract is incomplete or unsafe."""


def load_structured(path: Path) -> dict[str, Any]:
    """Load a JSON or YAML object from *path*."""

    path = path.expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(f"contract not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
    elif suffix in {".yaml", ".yml"}:
        if yaml is None:
            raise RuntimeError("YAML contract requires PyYAML; use JSON or install PyYAML")
        try:
            payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise ContractError(f"malformed YAML in {path}: {exc}") from exc
    else:
        raise ContractError("contract must end in .json, .yaml, or .yml")
    if not isinstance(payload, dict):
        raise ContractError("contract root must be an object")
    return payload


def normalize_direction(value: str) -> str:
    key = str(value).strip().lower().replace("-", "_")
    if key in {"higher", "higher_is_better", "increase", "max", "maximize"}:
        return "higher_is_better"
    if key in {"lower", "lower_is_better", "decrease", "min", "minimize"}:
        return "lower_is_better"
    raise ContractError("direction must be higher_is_better or lower_is_better")


def screen_command(command: str, label: str) -> None:
    if not command.strip():
        raise ContractError(f"{label} command is empty")
    if SECRET_RE.search(command):
        raise ContractError(
            f"{label} command contains a credential-like literal; use environment variables"
        )
    for pattern in DANGEROUS_PATTERNS:
        if re.search(pattern, command, re.I):
            raise ContractError(f"{label} command rejected by safety screen: {pattern}")


def _non_empty_string(raw: dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{key} must be a non-empty string")
    return value.strip()


def _scope(value: Any) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or not value:
        raise ContractError("scope must be a non-empty string or list of strings")
    items = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    if len(items) != len(value):
        raise ContractError("scope entries must be non-empty strings")
    return items


def _path_list(value: Any, key: str) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        raise ContractError(f"{key} must be a string or list of strings")
    items = [item.strip() for item in value if isinstance(item, str) and item.strip()]
    if len(items) != len(value):
        raise ContractError(f"{key} entries must be non-empty strings")
    return items


def _guard_commands(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        commands = [value.strip()]
    elif isinstance(value, list):
        commands = [item.strip() for item in value if isinstance(item, str) and item.strip()]
        if len(commands) != len(value):
            raise ContractError("guard entries must be non-empty strings")
    else:
        raise ContractError("guard must be a string or list of strings")
    for index, command in enumerate(commands, start=1):
        screen_command(command, f"guard[{index}]")
    return commands


def normalize_contract(
    raw: dict[str, Any],
    *,
    require_holdout: bool = False,
) -> dict[str, Any]:
    """Return the canonical contract used by all automation layers.

    ``metric`` is accepted as a legacy alias for ``search_metric``. The
    canonical output always uses ``search_metric`` so that the search signal
    cannot be confused with an acceptance or paper metric.
    """

    if not isinstance(raw, dict):
        raise ContractError("contract root must be an object")
    unknown = set(raw) - ALLOWED_FIELDS
    if unknown:
        raise ContractError(f"unknown contract fields: {sorted(unknown)}")
    if "search_metric" in raw and "metric" in raw:
        raise ContractError("use search_metric or the legacy metric alias, not both")

    goal = _non_empty_string(raw, "goal")
    if "scope" in raw and "editable_paths" in raw:
        raise ContractError("use scope or editable_paths, not both")
    scope_value = raw.get("scope", raw.get("editable_paths"))
    if scope_value is None:
        raise ContractError("scope or editable_paths is required")
    scope = _scope(scope_value)
    search_metric = raw.get("search_metric") or raw.get("metric")
    if not isinstance(search_metric, str) or not search_metric.strip():
        raise ContractError("search_metric (or legacy metric) must be a non-empty string")
    verify = _non_empty_string(raw, "verify")
    direction = normalize_direction(str(raw.get("direction", "higher_is_better")))

    iterations = int(raw.get("iterations", DEFAULT_ITERATIONS))
    if iterations < 1:
        raise ContractError("iterations must be positive")
    forks = int(raw.get("forks", DEFAULT_FORKS))
    if forks < 2 or forks > 8:
        raise ContractError("forks must be between 2 and 8")
    guided_fraction = float(raw.get("guided_fraction", DEFAULT_GUIDED_FRACTION))
    if not 0.0 <= guided_fraction <= 1.0:
        raise ContractError("guided_fraction must be between 0 and 1")

    min_delta = float(raw.get("min_delta", 0.0))
    if min_delta < 0:
        raise ContractError("min_delta must be non-negative")
    fixed_budget_raw = raw.get("fixed_budget_seconds")
    fixed_budget: int | None = None
    if fixed_budget_raw is not None:
        try:
            fixed_budget = int(fixed_budget_raw)
        except (TypeError, ValueError) as exc:
            raise ContractError("fixed_budget_seconds must be an integer") from exc
        if fixed_budget < 1:
            raise ContractError("fixed_budget_seconds must be positive")
    tolerance = float(raw.get("budget_tolerance_seconds", 30.0))
    if tolerance < 0:
        raise ContractError("budget_tolerance_seconds must be non-negative")
    timeout_raw = raw.get("command_timeout_sec")
    if timeout_raw is None:
        timeout = (
            1800
            if fixed_budget is None
            else int(math.ceil(fixed_budget + tolerance + 60))
        )
    else:
        timeout = int(timeout_raw)
    if timeout < 1:
        raise ContractError("command_timeout_sec must be positive")
    if fixed_budget is not None and timeout < fixed_budget + tolerance:
        raise ContractError(
            "command_timeout_sec must be at least fixed_budget_seconds + budget_tolerance_seconds"
        )

    holdout_verify = str(raw.get("holdout_verify", "")).strip()
    if require_holdout and not holdout_verify:
        raise ContractError("holdout_verify is required before acceptance")
    acceptance_metric = str(raw.get("acceptance_metric", "")).strip()
    success_predicate = str(raw.get("success_predicate", "")).strip()
    if "holdout_target" in raw:
        target = raw["holdout_target"]
        if not holdout_verify or not acceptance_metric:
            raise ContractError("holdout_target needs an acceptance_metric and holdout_verify")
        if (not isinstance(target, dict) or set(target) != {"operator", "value"}
                or target["operator"] not in (">", ">=", "<", "<=")
                or type(target["value"]) not in (int, float) or not math.isfinite(target["value"])):
            raise ContractError("holdout_target requires an operator (>, >=, <, <=) and a finite value")
    program_file = str(raw.get("program_file", "")).strip()
    readonly_paths = _path_list(raw.get("readonly_paths"), "readonly_paths")
    if program_file and program_file not in readonly_paths:
        readonly_paths.append(program_file)
    if holdout_verify:
        screen_command(holdout_verify, "holdout_verify")
    screen_command(verify, "verify")

    result = {
        "schema_version": SCHEMA_VERSION,
        "goal": goal,
        "scope": scope,
        "editable_paths": scope,
        "readonly_paths": readonly_paths,
        "budget_tolerance_seconds": tolerance,
        "search_metric": search_metric.strip(),
        "acceptance_metric": acceptance_metric,
        "direction": direction,
        "verify": verify,
        "guard": _guard_commands(raw.get("guard")),
        "holdout_verify": holdout_verify,
        "iterations": iterations,
        "min_delta": min_delta,
        "metric_regex": str(raw.get("metric_regex", "")).strip(),
        "command_timeout_sec": timeout,
        "repo_root": str(raw.get("repo_root", "")).strip(),
        "success_predicate": success_predicate,
        "forks": forks,
        "guided_fraction": guided_fraction,
        "notes": str(raw.get("notes", "")).strip(),
    }
    if program_file:
        result["program_file"] = program_file
    if fixed_budget is not None:
        result["fixed_budget_seconds"] = fixed_budget
    if "holdout_target" in raw:
        result["holdout_target"] = dict(raw["holdout_target"])
    return result
