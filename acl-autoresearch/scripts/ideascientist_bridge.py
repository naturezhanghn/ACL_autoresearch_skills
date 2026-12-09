#!/usr/bin/env python3
"""Resolve a topic or rough idea into an ACL-gated candidate.

The bridge is deliberately thin. It invokes an optional IdeaScientist checkout,
keeps its raw run under the idea directory, and converts only schema-complete
proposals into the local candidate contract. It never marks novelty or ACL
worthiness as proven.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover - YAML is a declared project dependency
    yaml = None


REQUIRED = (
    "problem", "mechanism", "closest_work", "data_route", "metric",
    "minimal_experiment", "falsification", "community_decision", "worthiness",
    "venue_contract", "formalization", "decision_if_supported",
    "decision_if_refuted", "agenda_warrant",
)


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_structured(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        if yaml is None:
            raise RuntimeError("PyYAML is required for YAML configuration")
        value = yaml.safe_load(text)
    else:
        value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError(f"expected an object in {path}")
    return value


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def nonempty(value: Any) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return value is not None


def normalize_candidate(raw: dict[str, Any], index: int) -> dict[str, Any]:
    # IdeaScientist reports are results-masked proposals. Keep their fields and
    # add the local gate fields without inventing experimental outcomes.
    candidate = dict(raw)
    candidate.setdefault("idea_id", f"IS-{index:02d}")
    candidate.setdefault("source", "ideascientist")
    candidate.setdefault("imported_at", now())
    missing = [field for field in REQUIRED if not nonempty(candidate.get(field))]
    if missing:
        candidate["gate_status"] = "BLOCKED"
        candidate["missing_fields"] = missing
    else:
        candidate["gate_status"] = "REQUIRES_ACL_EVIDENCE_GATE"
        candidate["missing_fields"] = []
    return candidate


def classify(text: str, explicit: str) -> str:
    if explicit != "auto":
        return explicit
    lower = text.lower().strip()
    if len(lower.split()) < 12:
        return "topic"
    required = ("problem", "method", "data", "evaluate", "experiment")
    return "complete_idea" if sum(token in lower for token in required) >= 4 else "rough_idea"


def find_report(run_root: Path) -> Path | None:
    candidates = sorted(run_root.rglob("report.json"))
    return candidates[-1] if candidates else None


def run_upstream(repo: Path, problem: Path, run_dir: Path, config: dict[str, Any]) -> tuple[int, str]:
    script = repo / config.get("upstream", {}).get("run_script", "scripts/run_ideation.py")
    if not script.exists():
        raise FileNotFoundError(f"IdeaScientist entry point not found: {script}")
    command = [
        config.get("upstream", {}).get("python", sys.executable),
        str(script), "--problem-file", str(problem), "--run-dir", str(run_dir),
    ]
    env = os.environ.copy()
    # Never synthesize credentials. The upstream client reads these at runtime.
    result = subprocess.run(command, cwd=repo, env=env, text=True, encoding="utf-8", errors="replace", capture_output=True)
    log = result.stdout + "\n" + result.stderr
    return result.returncode, log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idea-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True, help="topic, idea.md, or idea.txt")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=None, help="IdeaScientist checkout")
    parser.add_argument("--mode", choices=("auto", "complete_idea", "rough_idea", "topic"), default="auto")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    idea_dir = args.idea_dir.resolve()
    input_path = args.input.resolve()
    config = read_structured(args.config.resolve())
    raw_text = input_path.read_text(encoding="utf-8")
    mode = classify(raw_text, args.mode if args.mode != "auto" else config.get("input", {}).get("mode", "auto"))
    out = idea_dir / "logs" / "idea_resolution"
    out.mkdir(parents=True, exist_ok=True)
    write_json(out / "input_classification.json", {
        "schema_version": "1.0", "timestamp": now(), "input": str(input_path),
        "mode": mode, "sha256": sha256(input_path),
    })
    problem = out / "problem.md"
    problem.write_text(raw_text, encoding="utf-8")

    if mode == "complete_idea":
        normalized = {"source": "user", "mode": mode, "text": raw_text, "gate_status": "REQUIRES_ACL_EVIDENCE_GATE"}
        write_json(out / "selected_candidate.json", normalized)
        (out / "normalized_idea.md").write_text(raw_text, encoding="utf-8")
        write_json(out / "bridge_report.json", {"verdict": "ROUTE_TO_IDEA_GATE", "mode": mode, "timestamp": now()})
        return 0

    repo = (args.repo or Path(config.get("upstream", {}).get("repo", ""))).expanduser()
    if not repo:
        raise SystemExit("a topic/rough idea requires --repo or upstream.repo pointing to IdeaScientist")
    repo = repo.resolve()
    if args.dry_run:
        write_json(out / "bridge_report.json", {"verdict": "DRY_RUN", "mode": mode, "repo": str(repo), "timestamp": now()})
        return 0
    run_root = out / "ideascientist_run"
    code, log = run_upstream(repo, problem, run_root, config)
    (out / "ideascientist.stdout.log").write_text(log, encoding="utf-8")
    report_path = find_report(run_root)
    candidates: list[dict[str, Any]] = []
    if report_path:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        candidates_raw = report.get("candidates") if isinstance(report, dict) else None
        if isinstance(candidates_raw, list):
            candidates = [normalize_candidate(item, i) for i, item in enumerate(candidates_raw, 1) if isinstance(item, dict)]
        elif isinstance(report, dict):
            candidates = [normalize_candidate(report, 1)]
    with (out / "candidates.jsonl").open("w", encoding="utf-8") as handle:
        for item in candidates:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    eligible = [item for item in candidates if item["gate_status"] == "REQUIRES_ACL_EVIDENCE_GATE"]
    selected = eligible[0] if len(eligible) == 1 else {
        "gate_status": "BLOCKED",
        "reason": "selection requires exactly one schema-complete candidate after ACL evidence review",
        "candidate_count": len(eligible),
    }
    write_json(out / "selected_candidate.json", selected)
    write_json(out / "provider_resolution.json", {
        "timestamp": now(), "ideascientist_repo": str(repo),
        "revision": config.get("upstream", {}).get("revision", "unknown"),
        "environment_model": os.environ.get("IDEASCIENTIST_MODEL", "unset"),
        "environment_base_url": bool(os.environ.get("IDEASCIENTIST_BASE_URL")),
        "keys_logged": False,
    })
    write_json(out / "bridge_report.json", {
        "schema_version": "1.0", "timestamp": now(), "mode": mode,
        "return_code": code, "report_path": str(report_path) if report_path else None,
        "candidate_count": len(candidates), "eligible_count": len(eligible),
        "verdict": "ROUTE_TO_IDEA_GATE" if code == 0 and len(eligible) == 1 else "BLOCKED",
    })
    return 0 if code == 0 and len(eligible) == 1 else 3


if __name__ == "__main__":
    raise SystemExit(main())
