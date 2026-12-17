#!/usr/bin/env python3
"""Validate an ACL Idea Lab report before a candidate is piloted."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured
from literature_records import limits, read_records
from research_design import contrast_errors, meaningful


WARRANT_FIELDS = (
    "why_now", "expected_evidence_gain", "estimated_cost_usd",
    "estimated_gpu_hours", "readiness", "oracle", "stop_condition",
)


SCHEMA_VERSION = "1.0"
GAP_KINDS = {
    "knowledge", "theory", "method", "evidence", "contradiction",
    "application", "measurement", "other",
}
INNOVATION_TYPES = {
    "new_problem_new_method", "old_problem_new_method",
    "new_problem_old_method", "old_problem_new_evidence",
}
NOVELTY_STATUSES = {"clear", "caution", "overlap", "blocked", "not_reviewed"}
REVIEWER_KINDS = {"cross_family", "deterministic", "human", "same_family", "unknown"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def valid_list(value):
    return isinstance(value, list) and value and all(meaningful(v) for v in value)


def clean_id(value):
    return value if meaningful(value) and value.strip() == value else ""


def check_idea_report(report: dict[str, Any], min_fulltexts: int, require_design: bool = False) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    require_design = require_design or report.get("schema_version") == "1.1"
    if not meaningful(report.get("research_direction")):
        errors.append("research_direction must state the question")
    if type(min_fulltexts) is not int or min_fulltexts <= 0:
        raise ValueError("min_fulltexts must be a positive integer")
    min_recent = min(min_fulltexts, limits()[1])
    knowledge = report.get("knowledge_matrix")
    gaps = report.get("gaps")
    candidates = report.get("candidates")
    novelty = report.get("novelty_reviews")
    decision = report.get("decision")
    for name, value in [("knowledge_matrix", knowledge), ("gaps", gaps),
                        ("candidates", candidates), ("novelty_reviews", novelty)]:
        if not isinstance(value, list):
            errors.append(f"{name} must be a list")
    if not isinstance(decision, dict):
        errors.append("decision must be an object")
        decision = {}
    if not decision:
        errors.append("identify the selected idea and decision")
    gaps = gaps if isinstance(gaps, list) else []
    candidates = candidates if isinstance(candidates, list) else []
    novelty = novelty if isinstance(novelty, list) else []
    knowledge = knowledge if isinstance(knowledge, list) else []
    fulltext_count, recent, issues = read_records(knowledge)
    errors.extend(issues)

    papers: dict[str, dict[str, Any]] = {}
    if isinstance(knowledge, list):
        for index, paper in enumerate(knowledge, start=1):
            if not isinstance(paper, dict):
                errors.append(f"knowledge_matrix[{index}] must be an object")
                continue
            pid = clean_id(paper.get("paper_id"))
            if not pid:
                errors.append(f"knowledge_matrix[{index}] missing paper_id")
                continue
            if pid in papers:
                errors.append(f"duplicate paper_id: {pid}")
            papers[pid] = paper
            for field in ("problem", "method", "data", "metric", "claim", "limitation"):
                if not meaningful(paper.get(field)):
                    errors.append(f"{pid} missing {field}")
            if not meaningful(paper.get("url")) and not meaningful(paper.get("doi")):
                errors.append(f"{pid} missing url or doi")
            if not meaningful(paper.get("venue")):
                errors.append(f"{pid} missing venue")
            if not isinstance(paper.get("read_fulltext"), bool):
                errors.append(f"{pid} read_fulltext must be boolean")
            if paper.get("read_fulltext") is not True:
                warnings.append(f"{pid} is not marked read_fulltext=true")

    if recent < min_recent:
        errors.append(f"only {recent} recent full texts; need {min_recent} in the current or previous calendar year")
    if fulltext_count < min_fulltexts:
        errors.append(
            f"only {fulltext_count} full-text papers; need at least {min_fulltexts}"
        )

    gap_ids: set[str] = set()
    if isinstance(gaps, list):
        for index, gap in enumerate(gaps, start=1):
            if not isinstance(gap, dict):
                errors.append(f"gaps[{index}] must be an object")
                continue
            gid = clean_id(gap.get("gap_id"))
            if not gid:
                errors.append(f"gaps[{index}] missing gap_id")
                continue
            if gid in gap_ids:
                errors.append(f"duplicate gap_id: {gid}")
            gap_ids.add(gid)
            if not meaningful(gap.get("kind")) or gap.get("kind") not in GAP_KINDS:
                errors.append(f"{gid}: invalid gap kind {gap.get('kind')!r}")
            if not meaningful(gap.get("claim")):
                errors.append(f"{gid}: missing claim")
            supporting = gap.get("supporting_papers")
            if not valid_list(supporting):
                errors.append(f"{gid}: supporting_papers must be non-empty")
            else:
                for pid in supporting:
                    if papers.get(pid, {}).get("read_fulltext") is not True:
                        errors.append(f"{gid}: supporting paper {pid} is missing or unread")
                tiers = [
                    papers[pid].get("quality_tier") for pid in supporting
                    if pid in papers and papers[pid].get("quality_tier")
                ]
                if tiers and all(tier == "low" for tier in tiers):
                    warnings.append(f"{gid}: supported only by low-quality papers")
            page_refs = gap.get("page_refs")
            if not valid_list(page_refs):
                errors.append(f"{gid}: page_refs must be non-empty")
            closest = gap.get("closest_read")
            if not valid_list(closest) or any(papers.get(pid, {}).get("read_fulltext") is not True for pid in closest):
                errors.append(f"{gid}: closest_read must name papers read in full")
            queries = gap.get("check_queries")
            if not valid_list(queries) or len(queries) > 3:
                errors.append(f"{gid}: check_queries must contain 1-3 queries")
            if gap.get("source") not in ("authors_admit", "inferred"):
                errors.append(f"{gid}: source must be authors_admit or inferred")

    candidate_ids: set[str] = set()
    if isinstance(candidates, list):
        for index, candidate in enumerate(candidates, start=1):
            if not isinstance(candidate, dict):
                errors.append(f"candidates[{index}] must be an object")
                continue
            cid = clean_id(candidate.get("idea_id"))
            if not cid:
                errors.append(f"candidates[{index}] missing idea_id")
                continue
            if cid in candidate_ids:
                errors.append(f"duplicate idea_id: {cid}")
            candidate_ids.add(cid)
            if not meaningful(candidate.get("innovation_type")) or candidate.get("innovation_type") not in INNOVATION_TYPES:
                errors.append(f"{cid}: invalid innovation_type")
            for field in ("problem", "mechanism", "falsification", "data_route",
                          "metric", "formalization"):
                if not meaningful(candidate.get(field)):
                    errors.append(f"{cid}: missing {field}")
            closest = candidate.get("closest_work")
            if not valid_list(closest) or any(papers.get(pid, {}).get("read_fulltext") is not True for pid in closest):
                errors.append(f"{cid}: closest_work must name papers read in full")
            based_on = candidate.get("based_on_gaps")
            if not valid_list(based_on):
                errors.append(f"{cid}: based_on_gaps must be non-empty")
            else:
                for gid in based_on:
                    if gid not in gap_ids:
                        errors.append(f"{cid}: unknown gap {gid}")
            if not isinstance(candidate.get("minimal_experiment"), dict) or not candidate["minimal_experiment"]:
                errors.append(f"{cid}: minimal_experiment must be a nonempty object")
            # Identify a consequential decision and the work that could change it.
            for field in ("community_decision", "worthiness"):
                if not meaningful(candidate.get(field)):
                    errors.append(f"{cid}: missing {field} (contribution worthiness gate)")
            venue_contract = candidate.get("venue_contract")
            if not isinstance(venue_contract, dict):
                errors.append(f"{cid}: venue_contract must be an object")
            else:
                for field in ("target", "decisive_evidence"):
                    if not meaningful(venue_contract.get(field)):
                        errors.append(f"{cid}: venue_contract missing {field}")
            negative = (
                candidate.get("innovation_type") == "old_problem_new_evidence"
                or candidate.get("negative_result") is True
            )
            if negative and not meaningful(candidate.get("established_belief")):
                errors.append(
                    f"{cid}: negative-result/measurement candidate needs established_belief "
                    "(a citable belief or practice the null overturns)"
                )
            for field in ("decision_if_supported", "decision_if_refuted"):
                if not meaningful(candidate.get(field)):
                    errors.append(f"{cid}: missing {field}")
            supported = str(candidate.get("decision_if_supported", "")).strip()
            refuted = str(candidate.get("decision_if_refuted", "")).strip()
            if supported and " ".join(supported.casefold().split()) == " ".join(refuted.casefold().split()):
                errors.append(f"{cid}: supported and refuted outcomes must change different decisions")
            if candidate.get("outcome") == "silence":
                errors.append(f"{cid}: silence decision cannot be selected for execution")
            warrant = candidate.get("agenda_warrant")
            if not isinstance(warrant, dict):
                errors.append(f"{cid}: agenda_warrant must be an object")
            else:
                for field in WARRANT_FIELDS:
                    value = warrant.get(field)
                    if value is None or (isinstance(value, str) and not value.strip()):
                        errors.append(f"{cid}: agenda_warrant missing {field}")
                    elif field in ("estimated_gpu_hours", "estimated_cost_usd"):
                        if type(value) not in (float, int) or not (0 <= value < math.inf):
                            errors.append(f"{cid}: {field} must be finite and nonnegative")
                    elif not meaningful(value):
                        errors.append(f"{cid}: invalid agenda_warrant {field}")

    novelty_by_idea: dict[str, dict[str, Any]] = {}
    if isinstance(novelty, list):
        for index, review in enumerate(novelty, start=1):
            if not isinstance(review, dict):
                errors.append(f"novelty_reviews[{index}] must be an object")
                continue
            cid = clean_id(review.get("idea_id"))
            if cid not in candidate_ids:
                errors.append(f"novelty review for unknown idea: {cid}")
                continue
            novelty_by_idea[cid] = review
            if not meaningful(review.get("status")) or review.get("status") not in NOVELTY_STATUSES:
                errors.append(f"{cid}: invalid novelty status")
            if not isinstance(review.get("reviewer_kind"), str) or review.get("reviewer_kind") not in REVIEWER_KINDS:
                errors.append(f"{cid}: invalid reviewer_kind")
            if review.get("status") in ("clear", "caution"):
                if not meaningful(review.get("verdict_id")):
                    errors.append(f"{cid}: positive novelty review needs verdict_id")
                if review.get("reviewer_kind") not in ("cross_family", "deterministic", "human"):
                    warnings.append(f"{cid}: novelty review is provisional")

    for cid in candidate_ids:
        if cid not in novelty_by_idea:
            errors.append(f"{cid}: missing novelty review")
    selected = clean_id(decision.get("selected_idea"))
    chosen = next((c for c in candidates if isinstance(c, dict) and c.get("idea_id") == selected), {})
    experiment = chosen.get("minimal_experiment")
    if not gap_ids:
        errors.append("explain at least one evidenced gap")
    # Legacy reports with the old two-gap policy can still be read. For a new decision,
    # a single well-sourced measurement or evidence gap is sufficient.
    legacy_shape = len(gap_ids) >= 2 and any(
        g.get("kind") in ("method", "theory") for g in gaps if isinstance(g, dict))
    has_contrast = isinstance(experiment, dict) and any(
        key in experiment for key in ("rival_explanation", "rival_prediction", "inconclusive_if"))
    checked_design = require_design or not legacy_shape or has_contrast
    if checked_design:
        errors.extend(f"{selected} minimal_experiment: {s}" for s in contrast_errors(experiment))
        if isinstance(experiment, dict):
            if not meaningful(experiment.get("data")):
                errors.append("specify the data or cases for the minimal experiment")
            if not meaningful(experiment.get("comparison")) and not valid_list(experiment.get("baselines")):
                errors.append("specify the decisive comparison")
            if not meaningful(experiment.get("decision_rule")):
                errors.append("specify an observable decision_rule")
    if decision:
        if selected not in candidate_ids:
            errors.append(f"decision.selected_idea is unknown: {selected or 'missing'}")
        if decision.get("gate") != "PASS":
            errors.append(f"decision.gate is {decision.get('gate')!r}; expected PASS")
        if not meaningful(decision.get("reason")):
            errors.append("decision.reason is required")
        for review in novelty:
            if not isinstance(review, dict) or review.get("idea_id") != selected:
                continue
            status = review.get("status")
            if status in ("overlap", "blocked", "not_reviewed"):
                errors.append(f"selected idea {selected} has novelty status {status}")
            elif status == "caution":
                warnings.append(f"selected idea {selected} has novelty status caution")
        selected_reviews = [
            review for review in novelty if isinstance(review, dict)
            and review.get("idea_id") == selected
        ]
        if not any(
            review.get("status") in ("clear", "caution")
            and review.get("reviewer_kind") in ("cross_family", "deterministic", "human")
            and meaningful(review.get("verdict_id"))
            for review in selected_reviews
        ):
            errors.append(f"selected idea {selected} lacks independent novelty acceptance")
        if not meaningful(decision.get("evidence_scope")):
            errors.append("decision.evidence_scope must state the claim supported before experiments")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "source_sha256": None,
        "verdict": verdict,
        "fulltext_count": fulltext_count,
        "recent_fulltext_count": recent,
        "min_recent_fulltexts": min_recent,
        "contrast_checked": checked_design,
        "min_fulltexts": min_fulltexts,
        "paper_count": len(papers),
        "gap_count": len(gap_ids),
        "candidate_count": len(candidate_ids),
        "selected_idea": selected,
        "errors": errors,
        "warnings": warnings,
        "note": "PASS requires enough full-text evidence, a reviewed selected candidate, "
                "and the contribution worthiness fields (community_decision, worthiness, "
                "venue_contract; established_belief for a negative-result candidate).",
    }


def verify_idea_receipt(root: Path, receipt=None):
    """Re-evaluate the chosen design. Prior standalone projects can omit this stage."""
    folder = root / "logs/idea_lab"
    path = folder / "idea-lab.json"
    required = (root / "logs/idea_policy.json").is_file()
    if receipt is None:
        gate = folder / "idea_gate.json"
        if not required and not gate.is_file() and not path.is_file():
            return None
        receipt = load_structured(gate)
    if not isinstance(receipt, dict) or receipt.get("verdict") != "PASS":
        raise ValueError("expected a passing idea receipt")
    if not required and "source_sha256" not in receipt and not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != receipt.get("source_sha256"):
        raise ValueError("the idea report changed after review")
    report = load_structured(path)
    actual = check_idea_report(report, limits()[0], require_design=required)
    from verify_sources import verify_papers
    anchors = verify_papers(root, report.get("knowledge_matrix", []))
    if anchors != receipt.get("source_pages"):
        raise ValueError("stale evidence locations for the idea report")
    if actual["verdict"] != "PASS":
        raise ValueError(" | ".join(actual["errors"] + actual["warnings"]))
    for key in ("selected_idea", "fulltext_count", "min_fulltexts", "contrast_checked"):
        if (required or key in receipt) and actual[key] != receipt.get(key):
            raise ValueError(f"stale idea receipt: {key}")
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check an idea lab report")
    p_check.add_argument("--report", required=True)
    p_check.add_argument("--min-fulltexts", type=int, default=limits()[0])
    p_check.add_argument("--require-design", action="store_true", help="require contrasting predictions and a control")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    report_path = Path(args.report).expanduser().resolve()
    report = load_structured(report_path)
    require_design = args.require_design or (report_path.parent.parent / "idea_policy.json").is_file()
    if (report_path.parent.parent / "idea_policy.json").is_file() and args.min_fulltexts != limits()[0]:
        raise ValueError("for an initialized project use the shared literature thresholds from gates.yaml")
    payload = check_idea_report(report, args.min_fulltexts, require_design)
    payload["source_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    from verify_sources import verify_papers
    canonical = report_path.parent.name == "idea_lab" and report_path.parent.parent.name == "logs"
    base = report_path.parents[2] if canonical else report_path.parent
    try:
        anchors = verify_papers(base, report.get("knowledge_matrix", []))
        if anchors:
            payload["source_pages"] = anchors
    except (OSError, ValueError) as exc:
        payload["verdict"] = "BLOCKED"
        payload["errors"].append(f"source pages: {exc}")
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
