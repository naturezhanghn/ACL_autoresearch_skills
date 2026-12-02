#!/usr/bin/env python3
"""Validate an ACL Idea Lab report before a candidate is piloted."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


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


def check_idea_report(report: dict[str, Any], min_fulltexts: int) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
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

    papers: dict[str, dict[str, Any]] = {}
    if isinstance(knowledge, list):
        for index, paper in enumerate(knowledge, start=1):
            if not isinstance(paper, dict):
                errors.append(f"knowledge_matrix[{index}] must be an object")
                continue
            pid = str(paper.get("paper_id", "")).strip()
            if not pid:
                errors.append(f"knowledge_matrix[{index}] missing paper_id")
                continue
            if pid in papers:
                errors.append(f"duplicate paper_id: {pid}")
            papers[pid] = paper
            for field in ("problem", "method", "data", "metric", "claim", "limitation"):
                if not str(paper.get(field, "")).strip():
                    errors.append(f"{pid} missing {field}")
            if not str(paper.get("url", paper.get("doi", ""))).strip():
                errors.append(f"{pid} missing url or doi")
            if not str(paper.get("venue", "")).strip():
                errors.append(f"{pid} missing venue")
            year = str(paper.get("year", "")).strip()
            if not year.isdigit():
                errors.append(f"{pid} missing numeric year")
            elif int(year) < datetime.now(timezone.utc).year - 1:
                errors.append(f"{pid} is not from the two most recent calendar years")
            if not str(paper.get("read_fulltext", "")).strip() or not isinstance(paper.get("read_fulltext"), bool):
                errors.append(f"{pid} read_fulltext must be boolean")
            if paper.get("read_fulltext") is not True:
                warnings.append(f"{pid} is not marked read_fulltext=true")

    fulltext_count = sum(1 for paper in papers.values() if paper.get("read_fulltext") is True)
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
            gid = str(gap.get("gap_id", "")).strip()
            if not gid:
                errors.append(f"gaps[{index}] missing gap_id")
                continue
            if gid in gap_ids:
                errors.append(f"duplicate gap_id: {gid}")
            gap_ids.add(gid)
            if gap.get("kind") not in GAP_KINDS:
                errors.append(f"{gid}: invalid gap kind {gap.get('kind')!r}")
            if not str(gap.get("claim", "")).strip():
                errors.append(f"{gid}: missing claim")
            supporting = gap.get("supporting_papers")
            if not isinstance(supporting, list) or not supporting:
                errors.append(f"{gid}: supporting_papers must be non-empty")
            else:
                for pid in supporting:
                    if pid not in papers:
                        errors.append(f"{gid}: unknown supporting paper {pid}")
                tiers = [
                    papers[pid].get("quality_tier") for pid in supporting
                    if pid in papers and papers[pid].get("quality_tier")
                ]
                if tiers and all(tier == "low" for tier in tiers):
                    warnings.append(f"{gid}: supported only by low-quality papers")
            page_refs = gap.get("page_refs")
            if not isinstance(page_refs, list) or not page_refs:
                errors.append(f"{gid}: page_refs must be non-empty")
            closest = gap.get("closest_read")
            if not isinstance(closest, list):
                errors.append(f"{gid}: closest_read must be a list")
            queries = gap.get("check_queries")
            if not isinstance(queries, list) or not (1 <= len(queries) <= 3):
                errors.append(f"{gid}: check_queries must contain 1-3 queries")
            if gap.get("source") not in {"authors_admit", "inferred"}:
                errors.append(f"{gid}: source must be authors_admit or inferred")

    candidate_ids: set[str] = set()
    if isinstance(candidates, list):
        for index, candidate in enumerate(candidates, start=1):
            if not isinstance(candidate, dict):
                errors.append(f"candidates[{index}] must be an object")
                continue
            cid = str(candidate.get("idea_id", "")).strip()
            if not cid:
                errors.append(f"candidates[{index}] missing idea_id")
                continue
            if cid in candidate_ids:
                errors.append(f"duplicate idea_id: {cid}")
            candidate_ids.add(cid)
            if candidate.get("innovation_type") not in INNOVATION_TYPES:
                errors.append(f"{cid}: invalid innovation_type")
            for field in ("problem", "mechanism", "falsification", "data_route",
                          "metric", "formalization"):
                if not str(candidate.get(field, "")).strip():
                    errors.append(f"{cid}: missing {field}")
            closest = candidate.get("closest_work")
            if not isinstance(closest, list) or not closest:
                errors.append(f"{cid}: closest_work must be non-empty")
            based_on = candidate.get("based_on_gaps")
            if not isinstance(based_on, list) or not based_on:
                errors.append(f"{cid}: based_on_gaps must be non-empty")
            else:
                for gid in based_on:
                    if gid not in gap_ids:
                        errors.append(f"{cid}: unknown gap {gid}")
            if not isinstance(candidate.get("minimal_experiment"), dict):
                errors.append(f"{cid}: minimal_experiment must be an object")
            # Contribution worthiness gate (ACL acceptance bar).
            for field in ("community_decision", "worthiness"):
                if not str(candidate.get(field, "")).strip():
                    errors.append(f"{cid}: missing {field} (contribution worthiness gate)")
            venue_contract = candidate.get("venue_contract")
            if not isinstance(venue_contract, dict):
                errors.append(f"{cid}: venue_contract must be an object")
            else:
                for field in ("target", "decisive_evidence"):
                    if not str(venue_contract.get(field, "")).strip():
                        errors.append(f"{cid}: venue_contract missing {field}")
            negative = (
                candidate.get("innovation_type") == "old_problem_new_evidence"
                or candidate.get("negative_result") is True
            )
            if negative and not str(candidate.get("established_belief", "")).strip():
                errors.append(
                    f"{cid}: negative-result/measurement candidate needs established_belief "
                    "(a citable belief or practice the null overturns)"
                )
            for field in ("decision_if_supported", "decision_if_refuted"):
                if not str(candidate.get(field, "")).strip():
                    errors.append(f"{cid}: missing {field}")
            supported = str(candidate.get("decision_if_supported", "")).strip()
            refuted = str(candidate.get("decision_if_refuted", "")).strip()
            if supported and supported == refuted:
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

    novelty_by_idea: dict[str, dict[str, Any]] = {}
    if isinstance(novelty, list):
        for index, review in enumerate(novelty, start=1):
            if not isinstance(review, dict):
                errors.append(f"novelty_reviews[{index}] must be an object")
                continue
            cid = str(review.get("idea_id", "")).strip()
            if cid not in candidate_ids:
                errors.append(f"novelty review for unknown idea: {cid}")
                continue
            novelty_by_idea[cid] = review
            if review.get("status") not in NOVELTY_STATUSES:
                errors.append(f"{cid}: invalid novelty status")
            if review.get("reviewer_kind") not in REVIEWER_KINDS:
                errors.append(f"{cid}: invalid reviewer_kind")
            if review.get("status") in {"clear", "caution"}:
                if not str(review.get("verdict_id", "")).strip():
                    errors.append(f"{cid}: positive novelty review needs verdict_id")
                if review.get("reviewer_kind") not in {"cross_family", "deterministic", "human"}:
                    warnings.append(f"{cid}: novelty review is provisional")

    for cid in candidate_ids:
        if cid not in novelty_by_idea:
            errors.append(f"{cid}: missing novelty review")
    if len(gap_ids) < 2:
        errors.append("idea review needs at least two evidenced gaps")
    if not any(gap.get("kind") in {"method", "theory"} for gap in gaps if isinstance(gap, dict)):
        errors.append("idea review needs a method/theory gap, not only a measurement curiosity")

    selected = str(decision.get("selected_idea", "")).strip()
    if decision:
        if selected not in candidate_ids:
            errors.append(f"decision.selected_idea is unknown: {selected or 'missing'}")
        if decision.get("gate") != "PASS":
            errors.append(f"decision.gate is {decision.get('gate')!r}; expected PASS")
        if not str(decision.get("reason", "")).strip():
            errors.append("decision.reason is required")
        if selected in novelty_by_idea:
            status = novelty_by_idea[selected].get("status")
            if status in {"overlap", "blocked", "not_reviewed"}:
                errors.append(f"selected idea {selected} has novelty status {status}")
            elif status == "caution":
                warnings.append(f"selected idea {selected} has novelty status caution")
        selected_reviews = [
            review for review in novelty if isinstance(review, dict)
            and review.get("idea_id") == selected
        ]
        if not any(
            review.get("status") in {"clear", "caution"}
            and review.get("reviewer_kind") in {"cross_family", "deterministic", "human"}
            and str(review.get("verdict_id", "")).strip()
            for review in selected_reviews
        ):
            errors.append(f"selected idea {selected} lacks independent novelty acceptance")
        if not str(decision.get("evidence_scope", "")).strip():
            errors.append("decision.evidence_scope must state the claim supported before experiments")

    verdict = "BLOCKED" if errors else "WARN" if warnings else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "source_sha256": None,
        "verdict": verdict,
        "fulltext_count": fulltext_count,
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check an idea lab report")
    p_check.add_argument("--report", required=True)
    p_check.add_argument("--min-fulltexts", type=int, default=6)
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
    payload = check_idea_report(report, args.min_fulltexts)
    import hashlib
    payload["source_sha256"] = hashlib.sha256(report_path.read_bytes()).hexdigest()
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["verdict"] == "PASS" else 1 if payload["verdict"] == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
