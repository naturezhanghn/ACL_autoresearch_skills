#!/usr/bin/env python3
"""Manage resumable ACL research phases with explicit acceptance receipts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from first_delivery import RECORD as FIRST_DELIVERY_RECORD
from review_feedback import review_history
from manuscript import manuscript_text

try:
    import fcntl
except ImportError:  # pragma: no cover - Windows fallback
    fcntl = None



SCHEMA_VERSION = "1.0"
PHASE_STATUSES = {
    "pending", "running", "evidence_done", "done", "failed", "blocked",
    "skipped", "accepted",
}
SETTABLE_STATUSES = PHASE_STATUSES - {"accepted"}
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


@contextmanager
def state_lock(path: Path) -> Iterator[None]:
    """Serialize state mutations where fcntl is available."""

    lock_path = path.with_suffix(path.suffix + ".lock")
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        if fcntl is not None:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def phase_names(raw: str) -> list[str]:
    names = [item.strip() for item in raw.split(",") if item.strip()]
    if not names:
        raise ValueError("at least one phase is required")
    if len(names) != len(set(names)):
        raise ValueError("phase names must be unique")
    return names


def validate_state(state: dict[str, Any]) -> None:
    required = {
        "schema_version", "run_id", "root", "phases", "created_at", "updated_at",
        "auto_proceed", "blocking_checkpoints",
    }
    missing = required - set(state)
    if missing:
        raise ValueError(f"state missing fields: {sorted(missing)}")
    if state["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"unsupported state schema: {state['schema_version']}")
    if not isinstance(state["run_id"], str) or not state["run_id"].strip():
        raise ValueError("run_id must be a non-empty string")
    if not isinstance(state["root"], str) or not state["root"]:
        raise ValueError("root must be a non-empty string")
    if not isinstance(state["auto_proceed"], bool):
        raise ValueError("auto_proceed must be boolean")
    if not isinstance(state["blocking_checkpoints"], list):
        raise ValueError("blocking_checkpoints must be a list")
    if not isinstance(state["phases"], dict) or not state["phases"]:
        raise ValueError("phases must be a non-empty object")
    for name, phase in state["phases"].items():
        if not isinstance(phase, dict):
            raise ValueError(f"phase {name} must be an object")
        status = phase.get("status")
        if status not in PHASE_STATUSES:
            raise ValueError(f"phase {name} has invalid status: {status}")
        if status == "accepted":
            if not phase.get("verdict_id") or not phase.get("reviewer"):
                raise ValueError(f"accepted phase {name} needs verdict_id and reviewer")
            if phase.get("reviewer_kind") not in ACCEPTING_REVIEWER_KINDS:
                raise ValueError(
                    f"accepted phase {name} needs reviewer_kind in {sorted(ACCEPTING_REVIEWER_KINDS)}"
                )


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"state not found: {path}")
    state = json.loads(path.read_text(encoding="utf-8"))
    validate_state(state)
    return state


def save_state(path: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    validate_state(state)
    atomic_write_json(path, state)


def phase_for(state: dict[str, Any], name: str) -> dict[str, Any]:
    phase = state["phases"].get(name)
    if phase is None:
        raise ValueError(f"unknown phase: {name}")
    return phase


def load_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"gate report must be a JSON object: {path}")
    return payload


def latest_tex(root: Path) -> Path | None:
    paper = root / "paper"
    candidates = [paper / "main.tex", root / "main.tex"]
    return next((path for path in candidates if path.exists()), None)


def stage_gate_checks(state: dict[str, Any], phase_name: str) -> list[str]:
    root = Path(state["root"]).expanduser().resolve()
    tex = latest_tex(root)
    failures: list[str] = []
    required: list[str] = []
    from_idea = "idea_review" in state.get("phases", {}) or state.get("archetype") == "idea-to-paper"
    study = None
    if phase_name in {"data_gate", "pilot", "experiment"}:
        from verify_population import verify_if_registered
        try:
            verify_if_registered(root)
        except (OSError, ValueError) as exc:
            failures.append(f"data population: {exc}")
    plan_path = root / "logs/training_plan.json"
    if phase_name in {"pilot", "experiment"} and plan_path.is_file():
        from training_plan import audit, check_snapshot
        try:
            frozen = load_json(plan_path)
            check_snapshot(frozen)
            if phase_name == "pilot" and "execution" in frozen["plan"]:
                from training_run import check_job, schedule
                check_job(root, frozen["plan"], schedule(frozen)[0])
            if phase_name == "experiment":
                audit(frozen, load_json(root / "logs/training_ledger.json"), root)
        except (OSError, ValueError, TypeError, AttributeError, KeyError, ArithmeticError) as exc:
            failures.append(f"training comparison: {exc}")
    if from_idea and phase_name in {"analysis", "writing", "arr_readiness"}:
        from scientific_handoff import current_study
        try:
            study = current_study(root)
        except (OSError, ValueError, RuntimeError) as exc:
            failures.append(f"scientific handoff: {exc}")
    if phase_name == "idea_review":
        required = ["logs/idea_lab/idea_gate.json"]
    elif phase_name == "figures":
        required = ["logs/figure_gate.json"]
    elif phase_name == "paper_gate":
        required = ["logs/paper_quality.json", "logs/figure_gate.json"]
        if (root / "logs/derivation/derivation.yaml").is_file():
            required.extend(["logs/derivation/derivation_gate.json", "logs/derivation/math_verification_gate.json"])
        if (root / "logs/appendix_map.json").is_file():
            required.append("logs/appendix_gate.json")
    elif phase_name == "citation_audit":
        required = ["logs/citation_audit_gate.json"]
    elif phase_name == "arr_readiness":
        required = ["logs/arr_readiness.json"]
    if phase_name == "independent_review" or (phase_name == "arr_readiness" and any((root / "reviews").glob("mock_review_round_*.json"))):
        try:
            latest = review_history(root, root / "paper/main.pdf")
            if latest["verdict"] != "PASS" or latest["round"] < 2:
                failures.append("latest mock review requires further review or revision")
        except (ValueError, OSError) as exc:
            failures.append(str(exc))
    for relative in required:
        path = root / relative
        if not path.exists():
            failures.append(f"missing gate receipt: {relative}")
            continue
        try:
            report = load_json(path)
        except (OSError, ValueError) as exc:
            failures.append(f"invalid gate receipt {relative}: {exc}")
            continue
        if relative == "logs/idea_lab/idea_gate.json":
            from check_idea_report import verify_idea_receipt
            try:
                verify_idea_receipt(root, report)
            except (OSError, ValueError, RuntimeError) as exc:
                failures.append(f"idea review: {exc}")
        if relative == "logs/citation_audit_gate.json" and (
            "literature_sha256" in report or (root / "logs/idea_policy.json").is_file()
        ):
            literature = root / "logs/literature_evidence.jsonl"
            if not literature.is_file() or hashlib.sha256(literature.read_bytes()).hexdigest() != report.get("literature_sha256"):
                failures.append(f"{relative}: missing or stale literature evidence")
        if relative in {"logs/citation_audit_gate.json", "logs/arr_readiness.json"}:
            from verify_sources import verify_file
            literature = root / "logs/literature_evidence.jsonl"
            try:
                pages = verify_file(root, literature) if literature.is_file() else None
                if pages != report.get("source_pages"):
                    failures.append(f"{relative}: stale PDF evidence locations")
            except (ValueError, OSError) as exc:
                failures.append(f"{relative}: source pages: {exc}")
        if relative == "logs/figure_gate.json" and report.get("final") is not True:
            failures.append(f"{relative}: rerun the figure check with the final figure set")
        verdict = report.get("verdict")
        allowed = {"READY_PENDING_HUMAN_DECLARATIONS", "READY_FOR_ARR_SUBMISSION"} if phase_name == "arr_readiness" else {"PASS", "ACCEPT", "ACCEPTED"}
        if verdict not in allowed:
            failures.append(f"{relative}: verdict {verdict or 'missing'}")
        if phase_name == "arr_readiness":
            pdf = Path(report.get("pdf") or root / "paper/main.pdf")
            if not pdf.is_absolute():
                pdf = root / pdf
            if from_idea and study is not None and report.get("scientific_study") != study:
                failures.append(f"{relative}: scientific evidence changed since ARR check")
            if from_idea and study is not None and study.get("result_replay"):
                from scientific_handoff import delivery_numbers
                from pdf_layout import inspect_pdf
                try:
                    layout = inspect_pdf(pdf, include_pages=True)
                    pages = layout.get("page_texts", [])[:layout.get("body_pages") or 0]
                    if delivery_numbers(root, study, pages) != report.get("numeric_evidence"):
                        failures.append(f"{relative}: numerical claims changed since ARR check")
                except (OSError, ValueError, RuntimeError) as exc:
                    failures.append(f"{relative}: {exc}")
            if from_idea and report.get("paper_type", "long") == "long":
                editorial = report.get("first_delivery")
                ledger = root / FIRST_DELIVERY_RECORD
                if (not isinstance(editorial, dict) or not ledger.is_file()
                        or editorial.get("record_sha256") != hashlib.sha256(ledger.read_bytes()).hexdigest()):
                    failures.append(f"{relative}: missing or stale first-delivery motivation and layout check")
            if not pdf.is_file() or report.get("pdf_sha256") != hashlib.sha256(pdf.read_bytes()).hexdigest():
                failures.append(f"{relative}: missing or stale PDF hash")
        if tex is not None and report.get("active_tex_sha256"):
            try:
                current = hashlib.sha256(manuscript_text(tex).encode()).hexdigest()
                if current != report["active_tex_sha256"]:
                    failures.append(f"{relative}: active manuscript text has changed")
            except (ValueError, OSError) as exc:
                failures.append(f"{relative}: cannot read active manuscript: {exc}")
        recorded = report.get("main_tex_sha256")
        if tex is not None and recorded:
            if recorded != hashlib.sha256(tex.read_bytes()).hexdigest():
                failures.append(f"{relative}: stale main.tex hash")
    return failures


def unfinished_predecessor(state: dict[str, Any], phase_name: str) -> str | None:
    for name, phase in state["phases"].items():
        if name == phase_name:
            return None
        if phase.get("status") not in {"accepted", "skipped"}:
            return name
    return None


def artifact_path(state: dict[str, Any], artifact: str) -> Path:
    root = Path(state["root"]).expanduser().resolve()
    candidate = Path(artifact).expanduser()
    return candidate if candidate.is_absolute() else (root / candidate).resolve()


def cmd_start(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    if path.exists() and not args.force:
        raise FileExistsError(f"state exists: {path}; pass --force to replace")
    names = phase_names(args.phases)
    now = utc_now()
    state = {
        "schema_version": SCHEMA_VERSION,
        "run_id": args.run_id,
        "root": str(Path(args.root).expanduser().resolve()),
        "auto_proceed": args.auto_proceed,
        "blocking_checkpoints": [
            item.strip() for item in args.blocking_checkpoints.split(",") if item.strip()
        ],
        "phases": {
            name: {
                "status": "pending",
                "artifact": "",
                "verdict_id": "",
                "reviewer": "",
                "reviewer_kind": "",
                "trace": "",
                "notes": "",
                "updated_at": now,
            }
            for name in names
        },
        "created_at": now,
        "updated_at": now,
    }
    save_state(path, state)
    print(json.dumps({"state": str(path), "run": state}, ensure_ascii=False, indent=2))
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    with state_lock(path):
        state = load_state(path)
        phase = phase_for(state, args.phase)
        if phase["status"] == "accepted":
            raise ValueError(f"phase {args.phase} is already accepted")
        if args.status not in SETTABLE_STATUSES:
            raise ValueError(f"status must be one of {sorted(SETTABLE_STATUSES)}")
        if args.status == "done":
            if not args.artifact:
                raise ValueError("done requires --artifact")
            if not artifact_path(state, args.artifact).exists():
                raise FileNotFoundError(f"artifact does not exist: {args.artifact}")
        phase["status"] = args.status
        if args.artifact:
            phase["artifact"] = args.artifact
        if args.notes:
            phase["notes"] = args.notes
        phase["updated_at"] = utc_now()
        save_state(path, state)
    print(json.dumps({"phase": args.phase, "state": phase, "next": resume_phase(state)},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_check_gates(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    with state_lock(path):
        state = load_state(path)
        phase = phase_for(state, args.phase)
        if phase["status"] != "evidence_done":
            raise ValueError(
                f"phase {args.phase} must be evidence_done; current={phase['status']}"
            )
        failures = stage_gate_checks(state, args.phase)
        phase["gate_failures"] = failures
        phase["gate_checked_at"] = utc_now()
        if not failures:
            phase["status"] = "done"
        save_state(path, state)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "phase": args.phase,
        "verdict": "PASS" if not failures else "BLOCKED",
        "errors": failures,
        "note": "PASS validates gate receipts, not scientific acceptance.",
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not failures else 3


def cmd_accept(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    with state_lock(path):
        state = load_state(path)
        phase = phase_for(state, args.phase)
        predecessor = unfinished_predecessor(state, args.phase)
        if predecessor is not None:
            raise ValueError(f"predecessor phase is not accepted or skipped: {predecessor}")
        if phase["status"] != "done":
            raise ValueError(
                f"phase {args.phase} must be done before accept; current={phase['status']}"
            )
        failures = stage_gate_checks(state, args.phase)
        if failures:
            raise ValueError("; ".join(failures))
        if not args.verdict_id or not args.reviewer:
            raise ValueError("accept requires --verdict-id and --reviewer")
        if args.reviewer_kind not in ACCEPTING_REVIEWER_KINDS:
            raise ValueError(
                "accept requires reviewer kind cross_family, deterministic, or human; "
                "same_family/unknown reviews remain provisional"
            )
        phase.update(
            {
                "status": "accepted",
                "verdict_id": args.verdict_id,
                "reviewer": args.reviewer,
                "reviewer_kind": args.reviewer_kind,
                "trace": args.trace,
                "updated_at": utc_now(),
            }
        )
        if args.artifact:
            phase["artifact"] = args.artifact
        save_state(path, state)
    print(json.dumps({"accepted": args.phase, "state": phase, "next": resume_phase(state)},
                     ensure_ascii=False, indent=2))
    return 0


def resume_phase(state: dict[str, Any]) -> str:
    for name, phase in state["phases"].items():
        if phase["status"] not in {"accepted", "skipped"}:
            return name
    return "COMPLETE"


def cmd_resume(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    target = resume_phase(state)
    print(json.dumps({"run_id": state["run_id"], "resume_phase": target,
                      "status": "complete" if target == "COMPLETE" else "resume"},
                     ensure_ascii=False, indent=2))
    return 0 if target != "COMPLETE" else 3


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    counts: dict[str, int] = {}
    for phase in state["phases"].values():
        counts[phase["status"]] = counts.get(phase["status"], 0) + 1
    print(json.dumps({"run_id": state["run_id"], "root": state["root"],
                      "auto_proceed": state["auto_proceed"],
                      "blocking_checkpoints": state["blocking_checkpoints"],
                      "resume_phase": resume_phase(state),
                      "counts": counts,
                      "phases": state["phases"]},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_heartbeat(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    with state_lock(path):
        state = load_state(path)
        state["updated_at"] = utc_now()
        save_state(path, state)
    print(json.dumps({"run_id": state["run_id"], "updated_at": state["updated_at"]},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    print(json.dumps({"valid": True, "run_id": state["run_id"],
                      "resume_phase": resume_phase(state)}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="start a run with an ordered phase list")
    p_start.add_argument("--state", required=True)
    p_start.add_argument("--root", required=True)
    p_start.add_argument("--run-id", required=True)
    p_start.add_argument("--phases", required=True, help="comma-separated phase names")
    p_start.add_argument("--auto-proceed", action=argparse.BooleanOptionalAction, default=True)
    p_start.add_argument(
        "--blocking-checkpoints",
        default="cost,ethics,irreversible_submission",
        help="comma-separated checkpoints that may block even when auto-proceed is true",
    )
    p_start.add_argument("--force", action="store_true")
    p_start.set_defaults(func=cmd_start)

    p_set = sub.add_parser("set", help="set an execution status")
    p_set.add_argument("--state", required=True)
    p_set.add_argument("--phase", required=True)
    p_set.add_argument("--status", required=True, choices=sorted(SETTABLE_STATUSES))
    p_set.add_argument("--artifact", default="")
    p_set.add_argument("--notes", default="")
    p_set.set_defaults(func=cmd_set)

    p_gates = sub.add_parser("check-gates", help="validate receipts for evidence_done -> done")
    p_gates.add_argument("--state", required=True)
    p_gates.add_argument("--phase", required=True)
    p_gates.set_defaults(func=cmd_check_gates)

    p_accept = sub.add_parser("accept", help="record a cross-family/deterministic/human verdict")
    p_accept.add_argument("--state", required=True)
    p_accept.add_argument("--phase", required=True)
    p_accept.add_argument("--verdict-id", required=True)
    p_accept.add_argument("--reviewer", required=True)
    p_accept.add_argument("--reviewer-kind", required=True,
                          choices=sorted(ACCEPTING_REVIEWER_KINDS))
    p_accept.add_argument("--trace", default="")
    p_accept.add_argument("--artifact", default="")
    p_accept.set_defaults(func=cmd_accept)

    p_resume = sub.add_parser("resume", help="show the first non-terminal phase")
    p_resume.add_argument("--state", required=True)
    p_resume.set_defaults(func=cmd_resume)

    p_status = sub.add_parser("status", help="show run status")
    p_status.add_argument("--state", required=True)
    p_status.set_defaults(func=cmd_status)

    p_heartbeat = sub.add_parser("heartbeat", help="touch the run timestamp")
    p_heartbeat.add_argument("--state", required=True)
    p_heartbeat.set_defaults(func=cmd_heartbeat)

    p_validate = sub.add_parser("validate", help="validate a state file")
    p_validate.add_argument("--state", required=True)
    p_validate.set_defaults(func=cmd_validate)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
