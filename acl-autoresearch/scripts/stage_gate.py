#!/usr/bin/env python3
"""Validate stage evidence and prevent complete-looking but skipped workflows."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
ACCEPTING_REVIEWER_KINDS = {"cross_family", "deterministic", "human"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"state not found: {path}")
    state = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(state.get("phases"), dict) or not state["phases"]:
        raise ValueError("state has no phases")
    return state


def read_evidence(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid evidence JSONL: {line[:80]}") from exc
        if not isinstance(payload, dict):
            raise ValueError("evidence records must be JSON objects")
        records.append(payload)
    return records


def root_path(state: dict[str, Any]) -> Path:
    root = state.get("root")
    if not isinstance(root, str) or not root:
        raise ValueError("state.root is missing")
    return Path(root).expanduser().resolve()


def resolve_artifact(root: Path, artifact: str) -> Path:
    candidate = Path(artifact).expanduser()
    return candidate if candidate.is_absolute() else (root / candidate).resolve()


def latest_by_phase(records: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for record in records:
        phase = record.get("phase")
        if isinstance(phase, str) and phase:
            latest[phase] = record
    return latest


def check_gate(
    state: dict[str, Any],
    evidence: list[dict[str, Any]],
    review_phases: set[str],
) -> dict[str, Any]:
    root = root_path(state)
    latest = latest_by_phase(evidence)
    missing: list[str] = []
    invalid: list[str] = []
    accepted: list[str] = []
    full_study = {"idea_review", "pilot", "independent_review", "arr_readiness"} <= state["phases"].keys()
    for name, phase in state["phases"].items():
        status = phase.get("status")
        if status == "skipped":
            if full_study and name in {"data_gate", "pilot", "experiment", "analysis", "figures", "writing", "paper_gate", "citation_audit", "independent_review", "arr_readiness", "idea_review"}:
                invalid.append(f"{name}: required full-paper phase skipped")
            continue
        if status != "accepted":
            missing.append(name)
            continue
        if full_study and name == "arr_readiness":
            from run_state import stage_gate_checks
            invalid.extend(stage_gate_checks(state, name))
        accepted.append(name)
        record = latest.get(name)
        if not record:
            missing.append(f"{name}:evidence")
            continue
        artifact = record.get("artifact") or phase.get("artifact")
        if not isinstance(artifact, str) or not artifact:
            invalid.append(f"{name}:artifact missing")
        elif not resolve_artifact(root, artifact).exists():
            invalid.append(f"{name}:artifact not found: {artifact}")
        verdict = str(record.get("verdict", "")).upper()
        allowed = {"PASS", "ACCEPT", "ACCEPTED"}
        if name == "arr_readiness":
            allowed.update({"READY_PENDING_HUMAN_DECLARATIONS", "READY_FOR_ARR_SUBMISSION"})
        if verdict not in allowed:
            invalid.append(f"{name}:verdict {verdict or 'missing'}")
        kind = record.get("reviewer_kind")
        if name in review_phases:
            if kind not in ACCEPTING_REVIEWER_KINDS:
                invalid.append(f"{name}:reviewer_kind {kind or 'missing'}")
        if not record.get("reviewer") or not record.get("verdict_id"):
            invalid.append(f"{name}:reviewer/verdict_id missing")
    for phase in latest:
        if phase not in state["phases"] and phase not in review_phases:
            invalid.append(f"unknown evidence phase: {phase}")
    if not accepted:
        missing.append("no phase accepted")
    verdict = "PASS" if not missing and not invalid else "BLOCKED"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "run_id": state.get("run_id", ""),
        "verdict": verdict,
        "accepted_phases": accepted,
        "missing": sorted(set(missing)),
        "invalid": sorted(set(invalid)),
        "note": "PASS means every non-skipped phase is accepted with inspectable evidence.",
    }


def cmd_record(args: argparse.Namespace) -> int:
    path = Path(args.evidence).expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp": utc_now(),
        "phase": args.phase,
        "artifact": args.artifact,
        "verdict": args.verdict.upper(),
        "reviewer": args.reviewer,
        "reviewer_kind": args.reviewer_kind,
        "verdict_id": args.verdict_id,
        "trace": args.trace,
        "notes": args.notes,
    }
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps({"evidence": str(path), "record": record}, ensure_ascii=False, indent=2))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    evidence = read_evidence(Path(args.evidence).expanduser().resolve())
    review_phases = {item.strip() for item in args.review_phases.split(",") if item.strip()}
    payload = check_gate(state, evidence, review_phases)
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 3


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_record = sub.add_parser("record", help="append one stage evidence record")
    p_record.add_argument("--evidence", required=True)
    p_record.add_argument("--phase", required=True)
    p_record.add_argument("--artifact", required=True)
    p_record.add_argument("--verdict", required=True)
    p_record.add_argument("--reviewer", required=True)
    p_record.add_argument("--reviewer-kind", required=True,
                          choices=sorted(ACCEPTING_REVIEWER_KINDS))
    p_record.add_argument("--verdict-id", required=True)
    p_record.add_argument("--trace", default="")
    p_record.add_argument("--notes", default="")
    p_record.set_defaults(func=cmd_record)

    p_check = sub.add_parser("check", help="check that every phase has accepted evidence")
    p_check.add_argument("--state", required=True)
    p_check.add_argument("--evidence", required=True)
    p_check.add_argument("--review-phases", default="")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
