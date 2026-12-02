#!/usr/bin/env python3
"""Maintain durable research state and arbitrate research actions."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import SECRET_RE, load_structured


SCHEMA_VERSION = "1.0"
AUTHORITY_LEVELS = ("A0", "A1", "A2", "A3", "A4")
AUTHORITY_POLICIES = ("auto", "ask", "block")
CONFIDENCE_LEVELS = ("low", "medium", "high")
GAIN_LEVELS = ("low", "medium", "high")
RISK_LEVELS = ("low", "medium", "high")
READINESS_LEVELS = ("ready", "partial", "blocked")
DECISIONS = ("act", "prepare", "ask", "defer", "silence", "abort")
OUTCOMES = ("supported", "refuted", "inconclusive", "aborted")

DEFAULT_AUTHORITY = {
    "A0": "auto",
    "A1": "auto",
    "A2": "auto",
    "A3": "ask",
    "A4": "block",
}
DEFAULT_THRESHOLDS = {
    "minimum_evidence_gain": "medium",
    "maximum_cost_usd": None,
    "maximum_gpu_hours": None,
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


def load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"research state not found: {path}")
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("research state root must be an object")
    if payload.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unsupported research state schema: {payload.get('schema_version')}")
    required = {
        "created_at",
        "updated_at",
        "standing_goal",
        "status",
        "authority",
        "thresholds",
        "oracles",
        "agenda",
        "decisions",
        "outcomes",
        "beliefs",
    }
    missing = sorted(required - set(payload))
    if missing:
        raise ValueError(f"research state missing fields: {missing}")
    if not isinstance(payload["authority"], dict) or set(AUTHORITY_LEVELS) - set(payload["authority"]):
        raise ValueError("research state authority must define A0 through A4")
    return payload


def save_state(path: Path, state: dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    atomic_write_json(path, state)


def require_text(value: str | None, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{label} must be non-empty")
    text = value.strip()
    if SECRET_RE.search(text):
        raise ValueError(f"{label} contains a credential-like literal")
    return text


def optional_text(value: str | None, label: str) -> str:
    if value is None:
        return ""
    text = value.strip()
    if text and SECRET_RE.search(text):
        raise ValueError(f"{label} contains a credential-like literal")
    return text


def require_choice(value: str, choices: tuple[str, ...], label: str) -> str:
    text = value.strip().lower()
    if text not in choices:
        raise ValueError(f"{label} must be one of {', '.join(choices)}")
    return text


def require_number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be numeric")
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{label} must be finite and non-negative")
    return number


def normalize_thresholds(raw: Any) -> dict[str, Any]:
    thresholds = dict(DEFAULT_THRESHOLDS)
    if raw is not None:
        if not isinstance(raw, dict):
            raise ValueError("thresholds must be an object")
        unknown = set(raw) - set(thresholds)
        if unknown:
            raise ValueError(f"unknown threshold fields: {sorted(unknown)}")
        thresholds.update(raw)
    thresholds["minimum_evidence_gain"] = require_choice(
        str(thresholds["minimum_evidence_gain"]),
        GAIN_LEVELS,
        "minimum_evidence_gain",
    )
    for key in ("maximum_cost_usd", "maximum_gpu_hours"):
        if thresholds[key] is not None:
            thresholds[key] = require_number(thresholds[key], key)
    return thresholds


def normalize_authority(raw: Any) -> dict[str, str]:
    authority = dict(DEFAULT_AUTHORITY)
    if raw is not None:
        if not isinstance(raw, dict):
            raise ValueError("authority must be an object")
        unknown = set(raw) - set(AUTHORITY_LEVELS)
        if unknown:
            raise ValueError(f"unknown authority levels: {sorted(unknown)}")
        authority.update({str(key).upper(): value for key, value in raw.items()})
    for level in AUTHORITY_LEVELS:
        policy = str(authority[level]).strip().lower()
        if policy not in AUTHORITY_POLICIES:
            raise ValueError(f"authority.{level} must be one of {', '.join(AUTHORITY_POLICIES)}")
        if level in {"A3", "A4"} and policy == "auto":
            raise ValueError(f"authority.{level} cannot be auto; use ask or block")
        authority[level] = policy
    return authority


def normalize_oracles(raw: Any) -> list[dict[str, Any]]:
    if raw in (None, []):
        return []
    if not isinstance(raw, list):
        raise ValueError("oracles must be a list")
    oracles: list[dict[str, Any]] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"oracles[{index}] must be an object")
        independent = item.get("independent", False)
        if not isinstance(independent, bool):
            raise ValueError(f"oracles[{index}].independent must be boolean")
        oracle = {
            "id": require_text(item.get("id"), f"oracles[{index}].id"),
            "name": require_text(item.get("name"), f"oracles[{index}].name"),
            "kind": require_choice(
                str(item.get("kind", "programmatic")),
                ("programmatic", "human", "measurement", "external"),
                f"oracles[{index}].kind",
            ),
            "reliability": require_choice(
                str(item.get("reliability", "medium")),
                ("low", "medium", "high"),
                f"oracles[{index}].reliability",
            ),
            "independent": independent,
            "cost_usd": require_number(item.get("cost_usd", 0), f"oracles[{index}].cost_usd"),
            "notes": optional_text(item.get("notes"), f"oracles[{index}].notes"),
        }
        oracles.append(oracle)
    ids = [oracle["id"] for oracle in oracles]
    if len(ids) != len(set(ids)):
        raise ValueError("oracle ids must be unique")
    return oracles


def infer_authority(
    explicit: str | None,
    *,
    irreversible: bool,
    external_side_effect: bool,
    estimated_cost_usd: float,
    estimated_gpu_hours: float,
) -> str:
    if irreversible:
        inferred = "A4"
    elif external_side_effect:
        inferred = "A3"
    elif estimated_cost_usd > 0 or estimated_gpu_hours > 0:
        inferred = "A2"
    else:
        inferred = "A1"
    if explicit is None:
        return inferred
    level = explicit.strip().upper()
    if level not in AUTHORITY_LEVELS:
        raise ValueError(f"authority must be one of {', '.join(AUTHORITY_LEVELS)}")
    if irreversible and level != "A4":
        raise ValueError("irreversible actions must use authority A4")
    if external_side_effect and AUTHORITY_LEVELS.index(level) < AUTHORITY_LEVELS.index("A3"):
        raise ValueError("external side effects require authority A3 or A4")
    if (
        (estimated_cost_usd > 0 or estimated_gpu_hours > 0)
        and AUTHORITY_LEVELS.index(level) < AUTHORITY_LEVELS.index("A2")
    ):
        raise ValueError("paid or GPU-consuming actions require authority A2 or higher")
    return level


def find_item(state: dict[str, Any], item_id: str) -> dict[str, Any]:
    for item in state.get("agenda", []):
        if item.get("id") == item_id:
            return item
    raise ValueError(f"agenda item not found: {item_id}")


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    if path.exists() and not args.force:
        raise ValueError(f"research state already exists: {path}")
    config: dict[str, Any] = {}
    if args.config:
        config = load_structured(Path(args.config).expanduser().resolve())
    goal = args.goal or config.get("standing_goal")
    goal = require_text(goal, "standing_goal")
    now = utc_now()
    state = {
        "schema_version": SCHEMA_VERSION,
        "created_at": now,
        "updated_at": now,
        "standing_goal": goal,
        "status": "active",
        "authority": normalize_authority(config.get("authority")),
        "thresholds": normalize_thresholds(config.get("thresholds")),
        "oracles": normalize_oracles(config.get("oracles")),
        "agenda": [],
        "decisions": [],
        "outcomes": [],
        "beliefs": [],
    }
    save_state(path, state)
    print(json.dumps({"state": str(path), "standing_goal": goal}, ensure_ascii=False, indent=2))
    return 0


def cmd_propose(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    state = load_state(path)
    item_id = require_text(args.id, "id")
    if any(item.get("id") == item_id for item in state.get("agenda", [])):
        raise ValueError(f"duplicate agenda item id: {item_id}")
    cost = require_number(args.estimated_cost_usd, "estimated_cost_usd")
    gpu_hours = require_number(args.estimated_gpu_hours, "estimated_gpu_hours")
    authority = infer_authority(
        args.authority,
        irreversible=args.irreversible,
        external_side_effect=args.external_side_effect,
        estimated_cost_usd=cost,
        estimated_gpu_hours=gpu_hours,
    )
    oracle = optional_text(args.oracle, "oracle")
    oracle_ids = {entry["id"] for entry in state.get("oracles", [])}
    if oracle and oracle not in oracle_ids:
        raise ValueError(f"oracle not registered: {oracle}")
    now = utc_now()
    item = {
        "id": item_id,
        "question": require_text(args.question, "question"),
        "why_now": require_text(args.why_now, "why_now"),
        "closest_work": require_text(args.closest_work, "closest_work"),
        "expected_evidence_gain": require_choice(
            args.expected_gain, GAIN_LEVELS, "expected_evidence_gain"
        ),
        "confidence": require_choice(args.confidence, CONFIDENCE_LEVELS, "confidence"),
        "estimated_cost_usd": cost,
        "estimated_gpu_hours": gpu_hours,
        "risk": require_choice(args.risk, RISK_LEVELS, "risk"),
        "reversible": not args.irreversible,
        "external_side_effect": bool(args.external_side_effect),
        "authority_level": authority,
        "readiness": require_choice(args.readiness, READINESS_LEVELS, "readiness"),
        "oracle": oracle,
        "decision_if_supported": require_text(
            args.decision_if_supported, "decision_if_supported"
        ),
        "decision_if_refuted": require_text(
            args.decision_if_refuted, "decision_if_refuted"
        ),
        "stop_condition": require_text(args.stop_condition, "stop_condition"),
        "notes": optional_text(args.notes, "notes"),
        "status": "proposed",
        "created_at": now,
        "updated_at": now,
    }
    if item["authority_level"] == "A4" and item["reversible"]:
        raise ValueError("A4 actions must be marked irreversible")
    state.setdefault("agenda", []).append(item)
    save_state(path, state)
    print(json.dumps({"item": item}, ensure_ascii=False, indent=2))
    return 0


def gate(name: str, status: str, detail: str) -> dict[str, str]:
    return {"gate": name, "status": status, "detail": detail}


def cmd_arbitrate(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    state = load_state(path)
    item = find_item(state, args.id)
    if item.get("status") not in {"proposed", "asking", "deferred"}:
        raise ValueError(f"agenda item is not awaiting arbitration: {item.get('status')}")

    authority = state["authority"][item["authority_level"]]
    thresholds = state["thresholds"]
    gates: list[dict[str, str]] = []
    decision = "act"
    reasons: list[str] = []

    gain = item["expected_evidence_gain"]
    minimum_gain = thresholds["minimum_evidence_gain"]
    confidence = item["confidence"]
    readiness = item["readiness"]
    risk = item["risk"]
    reversible = bool(item["reversible"])
    cost = float(item["estimated_cost_usd"])
    gpu_hours = float(item["estimated_gpu_hours"])
    approval_reference = require_text(args.approval_reference, "approval_reference") if args.approved else ""
    approved = bool(args.approved and approval_reference)

    gain_rank = {"low": 0, "medium": 1, "high": 2}
    gain_passes = gain_rank[gain] >= gain_rank[minimum_gain]
    gates.append(
        gate(
            "evidence_gain",
            "pass" if gain_passes else "fail",
            f"{gain} (minimum {minimum_gain})",
        )
    )
    gates.append(gate("confidence", "pass" if confidence != "low" else "fail", confidence))
    gates.append(gate("readiness", "fail" if readiness == "blocked" else "pass", readiness))

    max_cost = thresholds.get("maximum_cost_usd")
    if max_cost is not None and cost > float(max_cost):
        gates.append(gate("budget_cost", "fail", f"estimated {cost} > max {max_cost}"))
    else:
        gates.append(gate("budget_cost", "pass", f"estimated {cost}"))
    max_gpu = thresholds.get("maximum_gpu_hours")
    if max_gpu is not None and gpu_hours > float(max_gpu):
        gates.append(gate("budget_gpu", "fail", f"estimated {gpu_hours} > max {max_gpu}"))
    else:
        gates.append(gate("budget_gpu", "pass", f"estimated {gpu_hours}"))

    if risk == "high":
        gates.append(
            gate(
                "risk",
                "needs_confirmation",
                f"high risk; reversible={reversible}",
            )
        )
    else:
        gates.append(gate("risk", "pass", f"risk={risk}, reversible={reversible}"))
    gates.append(gate("authority", "pass" if approved else "policy", f"{item['authority_level']}:{authority}"))

    if not gain_passes:
        decision = "silence"
        reasons.append(
            f"expected evidence gain {gain} is below the configured minimum {minimum_gain}"
        )
    elif confidence == "low":
        decision = "ask"
        reasons.append("confidence is too low to commit resources")
    elif readiness == "blocked":
        decision = "defer"
        reasons.append("required data, metric, or pilot is not ready")
    elif (max_cost is not None and cost > float(max_cost)) or (
        max_gpu is not None and gpu_hours > float(max_gpu)
    ):
        decision = "ask"
        reasons.append("estimated cost or GPU use exceeds the approved threshold")
    elif authority == "block":
        decision = "defer"
        reasons.append(f"{item['authority_level']} is blocked by the current policy")
    elif (authority == "ask" or risk == "high") and not approved:
        decision = "ask" if item["authority_level"] == "A3" else "defer"
        reasons.append("explicit approval with an auditable reference is required")
    elif readiness == "partial":
        if gain == "high" and risk == "low" and reversible:
            decision = "prepare"
            reasons.append("run only a bounded pilot before the full experiment")
        else:
            decision = "defer"
            reasons.append("complete the missing readiness item before execution")
    else:
        reasons.append("value, timing, budget, and authority gates passed")

    if decision not in DECISIONS:
        raise RuntimeError(f"internal decision error: {decision}")
    now = utc_now()
    decision_record = {
        "decision_id": f"D{len(state['decisions']) + 1:04d}",
        "question_id": item["id"],
        "verdict": decision,
        "created_at": now,
        "authority_level": item["authority_level"],
        "approval_reference": approval_reference,
        "gates": gates,
        "reasons": reasons,
    }
    state["decisions"].append(decision_record)
    status_map = {
        "act": "authorized",
        "prepare": "preparing",
        "ask": "asking",
        "defer": "deferred",
        "silence": "silenced",
        "abort": "aborted",
    }
    item["status"] = status_map[decision]
    item["updated_at"] = now
    item["last_decision_id"] = decision_record["decision_id"]
    save_state(path, state)
    print(json.dumps(decision_record, ensure_ascii=False, indent=2))
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    path = Path(args.state).expanduser().resolve()
    state = load_state(path)
    item = find_item(state, args.id)
    if item.get("status") in {"completed", "aborted"}:
        raise ValueError(f"agenda item already has a terminal outcome: {item.get('status')}")
    outcome = require_choice(args.outcome, OUTCOMES, "outcome")
    evidence = [optional_text(value, "evidence") for value in args.evidence]
    evidence = [value for value in evidence if value]
    belief_text = optional_text(args.belief, "belief")
    if outcome != "aborted" and not belief_text:
        raise ValueError("--belief is required unless the outcome is aborted")
    if outcome != "aborted" and not evidence:
        raise ValueError("--evidence is required unless the outcome is aborted")
    if outcome != "aborted":
        decision_id = item.get("last_decision_id")
        if not decision_id:
            raise ValueError("record an authorized decision before recording this outcome")
        decision = next(
            (entry for entry in state["decisions"] if entry.get("decision_id") == decision_id),
            None,
        )
        if decision is None or decision.get("verdict") not in {"act", "prepare"}:
            raise ValueError("outcome requires a prior act or prepare decision")
    note = optional_text(args.note, "note")
    actual_cost = require_number(args.actual_cost_usd, "actual_cost_usd")
    actual_gpu = require_number(args.actual_gpu_hours, "actual_gpu_hours")
    now = utc_now()
    outcome_record = {
        "outcome_id": f"O{len(state['outcomes']) + 1:04d}",
        "question_id": item["id"],
        "outcome": outcome,
        "evidence": evidence,
        "actual_cost_usd": actual_cost,
        "actual_gpu_hours": actual_gpu,
        "note": note,
        "recorded_at": now,
    }
    state["outcomes"].append(outcome_record)
    item["status"] = "completed" if outcome != "aborted" else "aborted"
    item["updated_at"] = now
    if belief_text:
        belief_status = {
            "supported": "supported",
            "refuted": "refuted",
            "inconclusive": "unresolved",
            "aborted": "unresolved",
        }[outcome]
        state["beliefs"].append(
            {
                "belief_id": f"B{len(state['beliefs']) + 1:04d}",
                "question_id": item["id"],
                "statement": belief_text,
                "status": belief_status,
                "evidence": evidence,
                "recorded_at": now,
            }
        )
    save_state(path, state)
    print(json.dumps(outcome_record, ensure_ascii=False, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state(Path(args.state).expanduser().resolve())
    statuses: dict[str, int] = {}
    for item in state.get("agenda", []):
        key = str(item.get("status", "unknown"))
        statuses[key] = statuses.get(key, 0) + 1
    verdicts: dict[str, int] = {}
    for decision in state.get("decisions", []):
        key = str(decision.get("verdict", "unknown"))
        verdicts[key] = verdicts.get(key, 0) + 1
    belief_counts: dict[str, int] = {}
    for belief in state.get("beliefs", []):
        key = str(belief.get("status", "unknown"))
        belief_counts[key] = belief_counts.get(key, 0) + 1
    next_actions = [
        {
            "id": item["id"],
            "question": item["question"],
            "status": item["status"],
            "authority_level": item["authority_level"],
        }
        for item in state.get("agenda", [])
        if item.get("status") in {"authorized", "preparing"}
    ]
    summary = {
        "standing_goal": state["standing_goal"],
        "status": state["status"],
        "agenda_counts": statuses,
        "decision_counts": verdicts,
        "belief_counts": belief_counts,
        "next_actions": next_actions,
        "unresolved_questions": [
            item["id"]
            for item in state.get("agenda", [])
            if item.get("status") in {"asking", "deferred", "preparing", "authorized"}
        ],
        "latest_belief": state.get("beliefs", [])[-1] if state.get("beliefs") else None,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="initialize durable research state")
    p_init.add_argument("--state", required=True)
    p_init.add_argument("--goal", default="")
    p_init.add_argument("--config", default="")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_propose = sub.add_parser("propose", help="add a research question or experiment")
    p_propose.add_argument("--state", required=True)
    p_propose.add_argument("--id", required=True)
    p_propose.add_argument("--question", required=True)
    p_propose.add_argument("--why-now", required=True)
    p_propose.add_argument("--closest-work", required=True)
    p_propose.add_argument("--expected-gain", required=True, choices=GAIN_LEVELS)
    p_propose.add_argument("--confidence", required=True, choices=CONFIDENCE_LEVELS)
    p_propose.add_argument("--estimated-cost-usd", type=float, default=0)
    p_propose.add_argument("--estimated-gpu-hours", type=float, default=0)
    p_propose.add_argument("--risk", default="medium", choices=RISK_LEVELS)
    p_propose.add_argument("--readiness", default="partial", choices=READINESS_LEVELS)
    p_propose.add_argument("--authority", choices=AUTHORITY_LEVELS)
    p_propose.add_argument("--external-side-effect", action="store_true")
    p_propose.add_argument("--irreversible", action="store_true")
    p_propose.add_argument("--oracle", default="")
    p_propose.add_argument("--decision-if-supported", required=True)
    p_propose.add_argument("--decision-if-refuted", required=True)
    p_propose.add_argument("--stop-condition", required=True)
    p_propose.add_argument("--notes", default="")
    p_propose.set_defaults(func=cmd_propose)

    p_arbitrate = sub.add_parser("arbitrate", help="decide act/prepare/ask/defer/silence")
    p_arbitrate.add_argument("--state", required=True)
    p_arbitrate.add_argument("--id", required=True)
    p_arbitrate.add_argument("--approved", action="store_true")
    p_arbitrate.add_argument("--approval-reference", default="")
    p_arbitrate.set_defaults(func=cmd_arbitrate)

    p_record = sub.add_parser("record", help="record an outcome and belief update")
    p_record.add_argument("--state", required=True)
    p_record.add_argument("--id", required=True)
    p_record.add_argument("--outcome", required=True, choices=OUTCOMES)
    p_record.add_argument("--evidence", action="append", default=[])
    p_record.add_argument("--belief", default="")
    p_record.add_argument("--actual-cost-usd", type=float, default=0)
    p_record.add_argument("--actual-gpu-hours", type=float, default=0)
    p_record.add_argument("--note", default="")
    p_record.set_defaults(func=cmd_record)

    p_status = sub.add_parser("status", help="summarize agenda, decisions, and beliefs")
    p_status.add_argument("--state", required=True)
    p_status.set_defaults(func=cmd_status)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
