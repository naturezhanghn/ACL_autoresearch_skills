#!/usr/bin/env python3
"""Stateful ACL research orchestrator.

This is the deterministic seam between an agent's research actions. It does not
run experiments or edit papers. It classifies an ACL research goal, records hop
outcomes, tracks remaining evidence units, and returns the next gate/action.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from review_feedback import review_history
from contract_lib import load_structured, normalize_contract


SCHEMA_VERSION = "1.0"
MAX_UNKNOWN_RUN = 5
DEFAULT_PLATEAU_WINDOW = 5

PIPELINES: dict[str, list[str]] = {
    "idea-to-paper": [
        "idea_review",
        "data_gate",
        "pilot",
        "experiment",
        "analysis",
        "figures",
        "writing",
        "paper_gate",
        "citation_audit",
        "independent_review",
        "arr_readiness",
    ],
    "pilot": ["data_gate", "pilot", "experiment", "analysis"],
    "baseline-repro": ["baseline", "debug", "fix", "regression", "experiment"],
    "experiment-blocked": ["debug", "fix", "regression", "experiment", "analysis"],
    "paper-ready": ["paper_gate", "citation_audit", "independent_review", "arr_readiness"],
    "citation-audit": ["citation_audit", "paper_gate", "independent_review", "arr_readiness"],
    "submission-ready": ["paper_gate", "citation_audit", "arr_readiness"],
}
HUMAN_GATES = {"idea_review", "data_gate"}
HOP_PURPOSE = {
    "idea_review": "validate novelty, feasibility, data route, and closest-work boundary",
    "data_gate": "verify licenses, splits, leakage controls, metrics, and pilot feasibility",
    "pilot": "run a bounded pilot that can falsify the method",
    "baseline": "reproduce the strongest baseline under the frozen protocol",
    "experiment": "run the full experiment, ablations, and robustness checks",
    "analysis": "derive claims only from saved result artifacts",
    "figures": "render the teaser, framework and result figures from the verified method and analysis",
    "writing": "draft the ACL manuscript and captions from the same evidence with acl-paper-writing",
    "paper_gate": "compile and validate the ACL paper/artifact package",
    "citation_audit": "resolve claim-to-source support and BibTeX accuracy",
    "independent_review": "run an isolated adversarial review",
    "arr_readiness": "report whether the author can take the paper to ARR or must revise; never submit",
    "debug": "form and test falsifiable failure hypotheses",
    "fix": "repair one blocking error at a time",
    "regression": "compare candidate against baseline for green-to-red transitions",
    "verify": "run independent held-out/adversarial acceptance checks",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def classify_goal(goal: str) -> str:
    text = goal.lower()
    # An explicit end-to-end request can mention pilot, citation and review subtasks.
    if (re.search(r"(?:研究问题|研究方向|选题|想法|数据.{0,4}实验|实验.{0,4}图表)", text)
            and re.search(r"(?:写成|完成|产出|形成|撰写).{0,15}(?:论文|稿件|长文|短文)", text)
            and not re.search(r"(?:仅|只)(?:需|用|要|做|核|检查)|(?:已有|现有).{0,6}(?:论文|稿件)", text)):
        return "idea-to-paper"
    if re.search(r"\b(from scratch|idea.to.paper|from (?:an? |the |my |our |this )?idea)\b|\bidea\b.*\b(?:into|to)\b.*\bpaper\b|从.{0,8}(?:想法|选题|零).*(?:论文|研究)|把.*(?:想法|idea).*论文", text):
        return "idea-to-paper"
    # Chinese has no whitespace boundary before embedded acronyms. Prefer
    # specific tasks (e.g. auditing citations in a draft) over a generic paper mention.
    chinese = [
        ("citation-audit", r"查引|引文|引用|参考文献|核[对查验].{0,6}文献|(?:核查|检查|校对).{0,8}bibtex"),
        ("experiment-blocked", r"崩溃|报错|跑不通|跑不起来|排查.{0,6}(?:训练|实验)|显存不足|训练失败"),
        ("baseline-repro", r"复现|重现.{0,6}(?:基线|结果)|重跑.{0,5}(?:baseline|基线)"),
        ("pilot", r"小试|小规模.{0,5}(?:试验|实验)|先试跑|可行性|预实验|冒烟测试"),
        ("submission-ready", r"投稿|提交前|终稿|送审|检查.{0,4}arr|arr.{0,3}(?:合规|就绪)"),
        ("paper-ready", r"已有.{0,5}(?:论文|稿件)|初稿|审稿意见|修稿|模拟评审|局限性|润色|修改.{0,4}论文"),
    ]
    for archetype, pattern in chinese:
        if re.search(pattern, text):
            return archetype
    rules = [
        ("submission-ready", ("submit", "submission", "arr", "camera-ready", "camera ready")),
        ("citation-audit", ("citation", "reference", "bibtex", "cite", "bibliography")),
        ("paper-ready", ("paper", "manuscript", "mock review", "draft", "limitations")),
        ("baseline-repro", ("baseline", "reproduce", "replication", "reproducibility")),
        ("experiment-blocked", ("bug", "broken", "failing", "error", "crash", "debug", "fix")),
        ("pilot", ("pilot", "feasibility", "feasible", "smoke test")),
    ]
    for archetype, words in rules:
        if any(re.search(r"\b" + re.escape(word) + r"(?:s|ed|ing)?\b", text) for word in words):
            return archetype
    return "idea-to-paper"


def new_state(
    goal: str,
    idea_dir: str,
    max_cycles: int,
    *,
    success_predicate: str = "",
    contract: str = "",
) -> dict[str, Any]:
    archetype = classify_goal(goal)
    pipeline = PIPELINES[archetype]
    return {
        "schema_version": SCHEMA_VERSION,
        "goal": goal,
        "idea_dir": str(Path(idea_dir).expanduser().resolve()) if idea_dir else "",
        "archetype": archetype,
        "pipeline": pipeline,
        "completed_hops": [],
        "current_hop": pipeline[0],
        "cycle": 0,
        "max_cycles": max_cycles,
        "units_remaining": [],
        "plateau_window": DEFAULT_PLATEAU_WINDOW,
        "pending_verify": False,
        "fork_rounds_since_progress": 0,
        "success_predicate": success_predicate,
        "predicate_status": "pending" if success_predicate else "not_applicable",
        "contract": contract,
        "hop_log": [],
        "blockers": [],
        "created_at": utc_now(),
        "updated_at": utc_now(),
    }


REQUIRED_STATE_FIELDS = {
    "schema_version",
    "goal",
    "archetype",
    "pipeline",
    "completed_hops",
    "current_hop",
    "cycle",
    "max_cycles",
    "units_remaining",
    "pending_verify",
    "hop_log",
}


def validate_state(state: dict[str, Any]) -> None:
    missing = REQUIRED_STATE_FIELDS - set(state)
    if missing:
        raise ValueError(f"state missing fields: {sorted(missing)}")
    if state["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"unsupported state schema: {state['schema_version']}")
    if not isinstance(state["pipeline"], list) or not state["pipeline"]:
        raise ValueError("pipeline must be a non-empty list")
    if state["archetype"] not in PIPELINES:
        raise ValueError(f"unknown archetype: {state['archetype']}")
    if not isinstance(state["cycle"], int) or state["cycle"] < 0:
        raise ValueError("cycle must be a non-negative integer")
    if not isinstance(state["max_cycles"], int) or state["max_cycles"] < 1:
        raise ValueError("max_cycles must be a positive integer")
    if not isinstance(state["units_remaining"], list):
        raise ValueError("units_remaining must be a list")
    for value in state["units_remaining"]:
        if value != "unknown" and (not isinstance(value, int) or value < 0):
            raise ValueError("units entries must be non-negative integers or 'unknown'")
    if not isinstance(state["pending_verify"], bool):
        raise ValueError("pending_verify must be boolean")
    for key in ("success_predicate", "contract"):
        if key in state and not isinstance(state[key], str):
            raise ValueError(f"{key} must be a string")
    if "predicate_status" in state and state["predicate_status"] not in {
        "pending", "met", "not_met", "not_applicable"
    }:
        raise ValueError("predicate_status must be pending, met, not_met, or not_applicable")


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"state file not found: {path}")
    state = json.loads(path.read_text(encoding="utf-8"))
    validate_state(state)
    return state


def save_state(path: Path, state: dict[str, Any], checkpoint: bool = False) -> None:
    state["updated_at"] = utc_now()
    validate_state(state)
    atomic_write_json(path, state)
    if checkpoint:
        cp_dir = path.parent / "checkpoints"
        cp_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_json(cp_dir / f"cycle-{state['cycle']:04d}.json", state)


def handoff_payload(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "source": "acl_orchestrator",
        "timestamp": utc_now(),
        "goal": state["goal"],
        "archetype": state["archetype"],
        "pipeline": state["pipeline"],
        "completed_hops": state["completed_hops"],
        "current_hop": state["current_hop"],
        "next_hop": next_hop(state),
        "review_feedback": state.get("review_feedback"),
        "success_predicate": state.get("success_predicate", ""),
        "predicate_status": state.get("predicate_status", "not_applicable"),
        "contract": state.get("contract", ""),
        "pending_verify": state["pending_verify"],
        "units_remaining": state["units_remaining"],
        "artifacts": state.get("artifacts", []),
        "blockers": state.get("blockers", []),
    }


def write_handoff(state_path: Path, state: dict[str, Any]) -> None:
    atomic_write_json(state_path.parent / "handoff.json", handoff_payload(state))


def resolve_goal_contract(args: argparse.Namespace) -> tuple[str, str, str, dict[str, Any] | None]:
    goal = args.goal or ""
    success_predicate = args.success_predicate or ""
    contract_path = ""
    contract = None
    if args.contract:
        contract_path = str(Path(args.contract).expanduser().resolve())
        contract = normalize_contract(load_structured(Path(contract_path)))
        goal = goal or contract["goal"]
        success_predicate = success_predicate or contract["success_predicate"]
    if not goal:
        raise ValueError("provide --goal or --contract with a goal")
    return goal, success_predicate, contract_path, contract


def numeric_units(values: list[Any]) -> list[int]:
    return [int(v) for v in values if v != "unknown"]


def unknown_streak(values: list[Any]) -> int:
    streak = 0
    for value in reversed(values):
        if value == "unknown":
            streak += 1
        else:
            break
    return streak


def plateau_status(state: dict[str, Any]) -> str:
    values = state["units_remaining"]
    if unknown_streak(values) >= MAX_UNKNOWN_RUN:
        return "BLOCKED"
    nums = numeric_units(values)
    window = int(state.get("plateau_window", DEFAULT_PLATEAU_WINDOW))
    if len(nums) < window:
        return "CONTINUE"
    recent = nums[-window:]
    if all(value >= recent[0] for value in recent[1:]):
        if state.get("fork_rounds_since_progress", 0) < 2:
            return "FORK"
        return "PLATEAU"
    return "CONTINUE"


def next_hop(state: dict[str, Any]) -> str:
    if state["pending_verify"]:
        return "verify"
    if state["cycle"] >= state["max_cycles"]:
        return "CEILING"
    if state.get("blockers"):
        return "BLOCKED"
    current = state.get("current_hop")
    if not current:
        values = numeric_units(state["units_remaining"])
        completed_delivery = state["completed_hops"] and state["completed_hops"][-1] == "arr_readiness"
        if (not values and completed_delivery) or (values and values[-1] == 0):
            if state.get("predicate_status") in {"pending", "not_met"}:
                return "verify"
            return "DONE"
    plateau = plateau_status(state)
    if plateau in {"BLOCKED", "PLATEAU"}:
        return plateau
    if plateau == "FORK":
        return "FORK"
    if not current:
        return "independent_review"
    return current


def cmd_classify(args: argparse.Namespace) -> int:
    archetype = classify_goal(args.goal)
    payload = {
        "goal": args.goal,
        "archetype": archetype,
        "pipeline": PIPELINES[archetype],
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    state_path = Path(args.state).expanduser().resolve()
    if state_path.exists() and not args.force:
        raise FileExistsError(f"state already exists: {state_path}; pass --force to replace")
    goal, success_predicate, contract_path, _ = resolve_goal_contract(args)
    state = new_state(
        goal,
        args.idea_dir,
        args.max_cycles,
        success_predicate=success_predicate,
        contract=contract_path,
    )
    state["check_gates"] = args.check_gates or bool(
        state["idea_dir"] and (Path(state["idea_dir"]) / "logs/stats_location.json").is_file()
    )
    save_state(state_path, state, checkpoint=True)
    write_handoff(state_path, state)
    print(json.dumps(state, ensure_ascii=False, indent=2))
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    goal, success_predicate, contract_path, contract = resolve_goal_contract(args)
    archetype = classify_goal(goal)
    payload = {
        "goal": goal,
        "archetype": archetype,
        "pipeline": PIPELINES[archetype],
        "success_predicate": success_predicate,
        "contract": contract_path,
        "human_gates": sorted(HUMAN_GATES.intersection(PIPELINES[archetype])),
        "confirmation_required": True,
        "normalized_contract": contract,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_next_hop(args: argparse.Namespace) -> int:
    state_path = Path(args.state).expanduser().resolve()
    state = load_state(state_path)
    hop = next_hop(state)
    payload = {
        "hop": hop,
        "purpose": HOP_PURPOSE.get(hop, ""),
        "human_gate": hop in HUMAN_GATES,
        "current_cycle": state["cycle"],
        "success_predicate": state.get("success_predicate", ""),
        "predicate_status": state.get("predicate_status", "not_applicable"),
        "handoff": str(state_path.parent / "handoff.json"),
        "remaining_pipeline": state["pipeline"][len(state["completed_hops"]):],
        "plateau": plateau_status(state),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if hop not in {"BLOCKED", "PLATEAU", "CEILING"} else 3


def cmd_record(args: argparse.Namespace) -> int:
    state_path = Path(args.state).expanduser().resolve()
    state = load_state(state_path)
    hop = state["current_hop"] or "independent_review"
    if args.hop:
        hop = args.hop
    if args.units_remaining is not None:
        value: str | int = args.units_remaining
        if value != "unknown":
            value = int(value)
            if value < 0:
                raise ValueError("units remaining must be non-negative")
        state["units_remaining"].append(value)
    if args.pending_verify:
        state["pending_verify"] = True
    if args.verify_complete:
        state["pending_verify"] = False
    if args.predicate_met and args.predicate_failed:
        raise ValueError("--predicate-met and --predicate-failed are mutually exclusive")
    if args.predicate_met:
        state["predicate_status"] = "met"
    if args.predicate_failed:
        state["predicate_status"] = "not_met"
    if args.fork_round:
        state["fork_rounds_since_progress"] += 1
    elif args.outcome == "progressed":
        state["fork_rounds_since_progress"] = 0
    entry = {
        "timestamp": utc_now(),
        "cycle": state["cycle"] + 1,
        "hop": hop,
        "outcome": args.outcome,
        "units_remaining": args.units_remaining,
        "artifact": args.artifact,
        "notes": args.notes,
    }
    state["hop_log"].append(entry)
    if args.artifact and args.artifact not in state.get("artifacts", []):
        state.setdefault("artifacts", []).append(args.artifact)
    if args.outcome in {"failed", "blocked"}:
        state.setdefault("blockers", [])
        state["blockers"].append({"timestamp": utc_now(), "hop": hop, "outcome": args.outcome,
                                  "notes": args.notes})
    advance = args.outcome == "progressed" and state["current_hop"] == hop
    # The standalone router can plan before a project exists. An initialized research
    # project must supply the same receipts as the stage ledger on those transitions.
    root = Path(state.get("idea_dir") or ".").resolve()
    if state.get("idea_dir") and (root / "logs/stats_location.json").is_file():
        state["check_gates"] = True
    evidence_hops = {"idea_review", "data_gate", "pilot", "experiment", "figures", "paper_gate", "citation_audit"}
    if advance and state.get("check_gates") and hop in evidence_hops:
        from run_state import stage_gate_checks
        failures = stage_gate_checks({"root": str(root), "archetype": state["archetype"]}, hop)
        if failures:
            raise ValueError(" | ".join(failures))
    if advance and hop in {"analysis", "writing"} and state["archetype"] == "idea-to-paper":
        from scientific_handoff import current_study
        current_study(Path(state.get("idea_dir") or ".").resolve())
    if advance and hop in {"independent_review", "arr_readiness"}:
        root = Path(state.get("idea_dir") or ".").resolve()
        if hop == "arr_readiness":
            from run_state import stage_gate_checks
            failures = stage_gate_checks({"root": str(root), "archetype": state["archetype"]}, hop)
            if failures:
                raise ValueError("; ".join(failures))
        else:
            feedback = review_history(root, root / "paper/main.pdf")
            if feedback["round"] <= state.get("review_round", 0):
                raise ValueError("record a new numbered mock review for this round")
            state["review_round"] = feedback["round"]
            entry["review"] = feedback
            state["review_feedback"] = feedback
            if feedback["verdict"] == "BLOCKED":
                state["blockers"].append({"hop": hop, "review_round": feedback["round"],
                                          "findings": feedback["open_issues"]})
                advance = False
            elif feedback["verdict"] == "REVISE":
                start = feedback["resume_at"]
                full = PIPELINES["idea-to-paper"]
                # A manuscript-only run may now require new experiments.
                completed = [phase for phase in state["completed_hops"] if phase in full[:full.index(start)]]
                state["pipeline"] = completed + full[full.index(start):]
                state["completed_hops"] = completed
                state["current_hop"] = start
                state["units_remaining"] = []
                state["pending_verify"] = False
                state["fork_rounds_since_progress"] = 0
                state["predicate_status"] = "pending" if state.get("success_predicate") else "not_applicable"
                advance = False
            elif feedback["round"] < 2:
                advance = False
    if advance:
        state["completed_hops"].append(hop)
        remaining = [x for x in state["pipeline"] if x not in state["completed_hops"]]
        state["current_hop"] = remaining[0] if remaining else None
    state["cycle"] += 1
    recorded_blocker = args.outcome in {"failed", "blocked"} or (entry.get("review") or {}).get("verdict") == "BLOCKED"
    if args.clear_blockers and not recorded_blocker:
        state["blockers"] = []
    save_state(state_path, state, checkpoint=True)
    write_handoff(state_path, state)
    print(json.dumps({"state": str(state_path), "next": next_hop(state), "cycle": state["cycle"],
                      "check_gates": state.get("check_gates", False), "stage_acceptance": "see run_state"},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_verdict(args: argparse.Namespace) -> int:
    state_path = Path(args.state).expanduser().resolve()
    state = load_state(state_path)
    hop = next_hop(state)
    if hop == "FORK":
        verdict = "FORK"
    elif hop in {"BLOCKED", "PLATEAU", "CEILING", "DONE"}:
        verdict = hop
    elif hop == "verify" or state["pending_verify"]:
        verdict = "VERIFY"
    else:
        verdict = "CONTINUE"
    payload = {
        "verdict": verdict,
        "next_hop": hop,
        "cycle": state["cycle"],
        "units_remaining": state["units_remaining"],
        "success_predicate": state.get("success_predicate", ""),
        "predicate_status": state.get("predicate_status", "not_applicable"),
        "plateau": plateau_status(state),
        "fork_rounds_since_progress": state.get("fork_rounds_since_progress", 0),
        "handoff": str(state_path.parent / "handoff.json"),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if verdict in {"CONTINUE", "VERIFY", "FORK", "DONE"} else 3


def cmd_validate(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    print(json.dumps({"valid": True, "schema_version": state["schema_version"],
                      "archetype": state["archetype"]}, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    payload = {
        "goal": state["goal"],
        "archetype": state["archetype"],
        "cycle": f"{state['cycle']}/{state['max_cycles']}",
        "current_hop": state["current_hop"],
        "completed_hops": state["completed_hops"],
        "units_remaining": state["units_remaining"],
        "plateau": plateau_status(state),
        "next": next_hop(state),
        "pending_verify": state["pending_verify"],
        "success_predicate": state.get("success_predicate", ""),
        "predicate_status": state.get("predicate_status", "not_applicable"),
        "contract": state.get("contract", ""),
        "handoff": str(Path(args.state).expanduser().resolve().parent / "handoff.json"),
        "blockers": state.get("blockers", []),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_classify = sub.add_parser("classify", help="classify an ACL research goal")
    p_classify.add_argument("goal")
    p_classify.set_defaults(func=cmd_classify)

    p_init = sub.add_parser("init", help="initialize orchestrator state")
    p_init.add_argument("--goal", default="")
    p_init.add_argument("--idea-dir", default="")
    p_init.add_argument("--check-gates", action="store_true",
                        help="require project receipts, enabled automatically for initialized idea runs")
    p_init.add_argument("--contract", default="")
    p_init.add_argument("--success-predicate", default="")
    p_init.add_argument("--state", required=True)
    p_init.add_argument("--max-cycles", type=int, default=50)
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_plan = sub.add_parser("plan", help="print a pipeline plan without writing state")
    p_plan.add_argument("--goal", default="")
    p_plan.add_argument("--contract", default="")
    p_plan.add_argument("--success-predicate", default="")
    p_plan.set_defaults(func=cmd_plan)

    p_next = sub.add_parser("next-hop", help="show the next ACL gate or action")
    p_next.add_argument("--state", required=True)
    p_next.set_defaults(func=cmd_next_hop)

    p_record = sub.add_parser("record", help="record one hop outcome")
    p_record.add_argument("--state", required=True)
    p_record.add_argument("--hop")
    p_record.add_argument("--outcome", choices=["progressed", "no-op", "failed", "blocked"],
                          required=True)
    p_record.add_argument("--units-remaining")
    p_record.add_argument("--pending-verify", action="store_true")
    p_record.add_argument("--verify-complete", action="store_true")
    p_record.add_argument("--predicate-met", action="store_true")
    p_record.add_argument("--predicate-failed", action="store_true")
    p_record.add_argument("--fork-round", action="store_true")
    p_record.add_argument("--clear-blockers", action="store_true")
    p_record.add_argument("--artifact", default="")
    p_record.add_argument("--notes", default="")
    p_record.set_defaults(func=cmd_record)

    p_verdict = sub.add_parser("verdict", help="compute CONTINUE/VERIFY/FORK/PLATEAU/DONE")
    p_verdict.add_argument("--state", required=True)
    p_verdict.set_defaults(func=cmd_verdict)

    p_validate = sub.add_parser("validate-state", help="validate a persisted state file")
    p_validate.add_argument("--state", required=True)
    p_validate.set_defaults(func=cmd_validate)

    p_status = sub.add_parser("status", help="show current orchestrator status")
    p_status.add_argument("--state", required=True)
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
