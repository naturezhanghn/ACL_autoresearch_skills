#!/usr/bin/env python3
"""Fail-closed ARR readiness check for ACL long and short papers.

This check enforces the project delivery rule that a long paper has exactly
eight pages of main content before References (references and appendices are
excluded) and that the last body page contains substantive material. It also
checks the required ARR evidence files and emits ``logs/arr_readiness.json``
plus a short author-facing report. It never submits, uploads, or contacts
OpenReview/ARR.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from check_appendix import check_final_appendix
from check_citation_audit import citation_coverage
import first_delivery
from pdf_layout import body_page_target, gate_config, inspect_pdf, pdf_text
from review_feedback import review_history
from manuscript import bibliography_files, manuscript_text



SCHEMA_VERSION = "1.0"
def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compliance_verdict(path: Path) -> tuple[bool, str, str]:
    """Return technical approval, submission state, and an actionable explanation."""
    if not path.is_file():
        return False, "BLOCKED", "missing compliance report"
    lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    tiered = any(re.match(r"(?:Technical|Submission)\s+Verdict\s*:", line, re.I) for line in lines)
    human_section = False
    pending_human = False
    for line in lines:
        if line.startswith("#"):
            human_section = bool(re.fullmatch(r"##\s+Human-Only Pre-Upload Declarations(?: \(ARR Portal\))?", line, re.I))
        elif re.match(r"[-*]\s+\[ \]", line):
            if not (tiered and human_section):
                return False, "BLOCKED", "unresolved technical checklist item"
            pending_human = True
    if not tiered:
        ok = bool(lines and re.fullmatch(r"(?:overall\s+)?verdict\s*:\s*(?:pass|accepted|accept)", lines[-1], re.I))
        return ok, "READY" if ok else "BLOCKED", "PASS" if ok else "final verdict is missing or failing"
    verdicts = [line for line in lines if re.match(r"(?:(?:technical|submission|overall)\s+)?verdict\s*:", line, re.I)]
    if len(verdicts) != 2 or verdicts != lines[-2:]:
        return False, "BLOCKED", "expected one terminal technical verdict followed by one submission verdict"
    tech = re.fullmatch(r"Technical Verdict\s*:\s*(PASS|BLOCKED)", verdicts[0], re.I)
    sub = re.fullmatch(r"Submission Verdict\s*:\s*(PASS|PENDING_HUMAN_DECLARATIONS|BLOCKED)", verdicts[1], re.I)
    if not tech or not sub:
        return False, "BLOCKED", "invalid technical or submission verdict"
    if tech[1].upper() != "PASS":
        return False, "BLOCKED", "technical verdict is blocked"
    if sub[1].upper() == "BLOCKED" or (sub[1].upper() == "PASS" and pending_human):
        return True, "BLOCKED", "submission is blocked or human declarations remain unchecked"
    return True, ("READY" if sub[1].upper() == "PASS" else "PENDING_HUMAN_DECLARATIONS"), "PASS"


def read_arr_report(path: Path) -> tuple[bool, str]:
    ok, state, detail = compliance_verdict(path)
    return ok and state != "BLOCKED", detail


def paper_pdfs(root: Path) -> list[Path]:
    candidates = {p.resolve() for p in (root / "paper").glob("*.pdf") if p.is_file()}
    candidates |= {p.resolve() for p in root.glob("*.pdf") if p.is_file()}
    return sorted(candidates)


def check(root: Path, pdf: Path, paper_type: str, expected_body: int | None,
          min_last_page_chars: int, page_only: bool, review_triage: Path | None = None,
          first_only: bool = False, existing_paper: bool = False) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    expected = body_page_target(paper_type, expected_body)

    check_first = paper_type == "long" and (first_only or (not page_only and not existing_paper and review_triage is None))
    configured_pages = body_page_target(paper_type)
    if (not page_only or first_only) and expected != configured_pages:
        errors.append(f"full readiness requires {configured_pages} body pages for a {paper_type} paper")
    if not pdf.is_file():
        errors.append(f"PDF is missing: {pdf}")
        missing_verdict = "PAGE_CHECK_FAILED" if page_only else "NEEDS_REVISION"
        if first_only:
            missing_verdict = "FIRST_DELIVERY_BLOCKED"
        return {
            "schema_version": SCHEMA_VERSION,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "verdict": missing_verdict,
            "technical_readiness": "NOT_ASSESSED" if page_only else "REVISE",
            "submission_readiness": "NOT_ASSESSED" if page_only else "BLOCKED",
            "readiness": "NOT_ASSESSED" if page_only else "REVISE",
            "author_message": "Page check failed: PDF missing." if page_only else "Needs revision: no readable final PDF was found.",
            "paper_type": paper_type,
            "pdf": str(pdf),
            "expected_body_pages": expected,
            "errors": errors,
            "warnings": warnings,
            "note": "ARR readiness check inspects the package; it does not submit or accept the paper.",
        }

    layout = inspect_pdf(pdf, expected, min_last_page_chars, extract=pdf_text, include_pages=True)
    pages = layout.get("pages")
    references_page = layout.get("references_page")
    limitations_page = layout.get("limitations_page")
    body_pages = layout.get("body_pages")
    appendix_page = layout.get("appendix_start_page")
    last_chars = layout.get("last_body_page_non_whitespace_chars")
    last_ok = layout.get("last_body_page_substantive", False)
    has_float = layout.get("last_body_page_has_float", False)
    if layout["status"] != "READABLE":
        errors.append(f"PDF is unreadable: {layout['error']}")
    elif references_page is None:
        errors.append("cannot locate a standalone References page")
    else:
        if body_pages != expected:
            errors.append(f"{paper_type} paper must have exactly {expected} body pages before References; found {body_pages}")
        if limitations_page is None:
            errors.append("Limitations section is missing")
        elif layout["limitations_before_references"] is not True:
            errors.append("Limitations must appear before References")
        if not last_ok:
            errors.append(f"last body page is not substantive: {last_chars} non-whitespace characters")
        if appendix_page and appendix_page <= references_page:
            errors.append("Appendix must start after References")
        if layout["last_body_page_sparse_trailing_column"]:
            warnings.append("last body page has a sparse trailing right column; inspect the rendered page")

    artifacts = {
        "arr_report": root / "reviews" / "arr_compliance.md",
        "responsible_nlp_checklist": root / "reviews" / "responsible_nlp_checklist.md",
        "citation_audit": root / "reviews" / "citation_audit.csv",
        "main_tex": root / "paper" / "main.tex",
    }
    source_text = None
    artifact_status: dict[str, dict] = {}
    editorial = None
    if check_first:
        try:
            editorial = first_delivery.verify(root, pdf)
        except (ValueError, OSError, ImportError, RuntimeError) as exc:
            errors.append(f"first delivery: {exc}")
    study = None
    numbers = None
    review_evidence = "NOT_ASSESSED"
    if not page_only and not first_only:
        from scientific_handoff import current_study, delivery_numbers, linked_study
        try:
            # Keep registered evidence active through revisions. An existing
            # manuscript may also arrive without any project study record.
            if (not existing_paper and review_triage is None) or linked_study(root):
                study = current_study(root, paper_type)
                numbers = delivery_numbers(root, study, layout.get("page_texts", [])[:body_pages or 0])
            else:
                warnings.append("No study receipt supplied for this revision. Review the numerical claims separately.")
            if numbers and numbers.get("manual_semantic_review"):
                warnings.append("Review meaning, scope and comparison direction in free prose for " +
                                ", ".join(numbers["manual_semantic_review"]))
            if numbers and numbers["status"] == "EXTERNAL_RECORD":
                warnings.append("An independent numerical report is recorded. Its method requires human inspection.")
        except (OSError, ValueError, RuntimeError, TypeError, KeyError, ArithmeticError) as exc:
            errors.append(f"scientific handoff: {exc}")
    submission_state = "NOT_ASSESSED"
    source_pages = None
    appendix = {"verdict": "NOT_ASSESSED", "errors": []}
    if not page_only:
        evidence = root / "logs/literature_evidence.jsonl"
        if evidence.is_file():
            from verify_sources import verify_file
            try:
                source_pages = verify_file(root, evidence)
            except (ValueError, OSError) as exc:
                errors.append(f"source pages: {exc}")
        report_ok, submission_state, report_detail = compliance_verdict(artifacts["arr_report"])
        artifact_status["arr_report"] = {
            "path": str(artifacts["arr_report"]),
            "ok": report_ok,
            "detail": report_detail,
            "submission_verdict": submission_state,
        }
        if not report_ok:
            errors.append(
                f"reviews/arr_compliance.md: {report_detail}"
            )
        main = artifacts["main_tex"]
        try:
            source_text = manuscript_text(main)
            bibs = bibliography_files(main, source_text)
        except (OSError, ValueError) as exc:
            errors.append(f"Cannot inspect the active manuscript: {exc}")
            bibs = []
        appendix = check_final_appendix(root, layout, source_text)
        errors.extend(f"appendix: {msg}" for msg in appendix["errors"])
        if not bibs:
            errors.append("No active bibliography declared by the working manuscript")
        if source_text is not None and bibs:
            citation_errors, _, _, _ = citation_coverage(artifacts["citation_audit"], source_text, bibs)
            errors.extend(citation_errors)
        checklist = artifacts["responsible_nlp_checklist"]
        if checklist.is_file() and re.search(r"(?m)^\s*[-*]\s+\[ \]", checklist.read_text(encoding="utf-8")):
            errors.append("Responsible NLP checklist contains unresolved items")
        if review_triage is not None:
            artifacts["review_triage"] = root / review_triage
            review_evidence = "TRIAGE"
        if review_triage is None or any((root / "reviews").glob("mock_review_round_*.json")):
            try:
                review = review_history(root, pdf)
                review_evidence = review["review_evidence"]
                if review_evidence == "LEGACY_UNSCORED" and review_triage is None:
                    errors.append("unscored review summaries need the original panel policy and reports or existing-paper triage")
                if review_evidence in ("REPORTS_ONLY", "SOURCE_RECORDS"):
                    warnings.append("Review records cannot establish independence on their own. Inspect the sources and reasoning.")
                if review["round"] < 2 or review["verdict"] != "PASS":
                    errors.append(f"mock review round {review['round']}: {review['verdict']}; acceptance requires closure and two rounds")
                else:
                    artifacts["final_mock_decision"] = root / "reviews" / f"mock_review_round_{review['round']}.json"
            except (ValueError, OSError) as exc:
                errors.append(f"mock review: {exc}")
        for index, bib in enumerate(bibs):
            artifacts["bib" if index == 0 else f"bib_{index + 1}"] = bib
        for name in sorted(artifacts.keys() - {"arr_report"}):
            path = artifacts[name]
            ok = path.is_file() and bool(path.read_bytes().strip())
            artifact_status[name] = {"path": str(path), "ok": ok}
            if not ok:
                errors.append(f"missing required ARR artifact: {path}")

    duplicates = sorted(set(paper_pdfs(root)) | {pdf.resolve()})
    if len(duplicates) > 1:
        errors.append(
            "more than one paper PDF is present; keep one canonical PDF and move backups out of paper/: "
            + ", ".join(str(path.relative_to(root)) if path.is_relative_to(root) else str(path) for path in duplicates)
        )

    technical_ok = not errors
    if not page_only and report_ok and submission_state == "BLOCKED":
        errors.append(f"reviews/arr_compliance.md: {report_detail}")

    payload = {
        "schema_version": SCHEMA_VERSION,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "verdict": "READY_FOR_ARR_SUBMISSION" if not errors else "NEEDS_REVISION",
        "readiness": "READY" if not errors else "REVISE",
        "author_message": (
            "Ready to take to ARR submission."
            if not errors
            else "Needs revision; fix the blocking issues and rerun the readiness check."
        ),
        "paper_type": paper_type,
        "pdf": str(pdf),
        "pdf_sha256": sha256(pdf),
        "pages": pages,
        "body_pages_before_references": body_pages,
        "expected_body_pages": expected,
        "references_page": references_page,
        "limitations_page": limitations_page,
        "limitations_before_references": layout.get("limitations_before_references"),
        "appendix_start_page": appendix_page,
        "appendix_check": appendix,
        "last_body_page_non_whitespace_chars": last_chars,
        "last_body_page_substantive": last_ok,
        "last_body_page_has_float": has_float,
        "technical_readiness": "NOT_ASSESSED" if page_only else ("READY" if technical_ok else "REVISE"),
        "submission_readiness": "NOT_ASSESSED" if page_only else ("BLOCKED" if errors else submission_state),
        "backend": layout.get("backend"),
        **{k: v for k, v in layout.items() if k.startswith("last_body_page_")},
        "scientific_study": study,
        "source_pages": source_pages,
        "numeric_evidence": numbers,
        "review_evidence": review_evidence,
        "first_delivery": editorial,
        "artifacts": artifact_status,
        "paper_pdfs": [str(path.relative_to(root)) if path.is_relative_to(root) else str(path) for path in duplicates],
        "errors": errors,
        "warnings": warnings,
        "official_rule": {
            "source": "ACL/ARR call for papers",
            "checked_date": None,
            "note": "Refresh the live official rule before making a submission decision.",
        },
        "active_tex_sha256": hashlib.sha256(source_text.encode()).hexdigest() if source_text is not None else None,
        "main_tex_sha256": sha256(artifacts["main_tex"]) if artifacts["main_tex"].exists() else None,
        "note": "Read-only readiness report. It does not submit, upload, or contact ARR/OpenReview.",
    }
    if not errors and submission_state == "PENDING_HUMAN_DECLARATIONS":
        payload.update(verdict="READY_PENDING_HUMAN_DECLARATIONS", author_message="Technical checks passed. Author declarations remain pending.")
    if page_only:
        payload.update(verdict="PAGE_CHECK_FAILED" if errors else "PAGE_CHECK_PASSED",
                       readiness="NOT_ASSESSED", author_message="Page check only. Full ARR readiness has not been assessed.")
    if first_only:
        payload.update(verdict="FIRST_DELIVERY_BLOCKED" if errors else "FIRST_DELIVERY_PASSED",
                       readiness="NOT_ASSESSED", author_message="First-delivery check failed." if errors else
                       "First-delivery editorial record and pagination passed. ARR readiness is checked separately.")
    return payload


def write_author_report(path: Path, payload: dict) -> None:
    title = "# Page check" if payload.get("readiness") == "NOT_ASSESSED" else "# ARR Readiness"
    if payload["verdict"].startswith("FIRST_DELIVERY_"):
        title = "# First-delivery check"
    lines = [
        title,
        "",
        f"**{payload['author_message']}**",
        "",
        f"- Verdict: `{payload['verdict']}`",
        f"- Technical readiness: {payload.get('technical_readiness')}",
        f"- Numerical evidence: {(payload.get('numeric_evidence') or {}).get('status', 'NOT_ASSESSED')}",
        f"- Review evidence: {payload.get('review_evidence', 'NOT_ASSESSED')}",
        f"- Submission declarations: {payload.get('submission_readiness')}",
        f"- Paper type: {payload.get('paper_type')}",
        f"- Body pages before References: {payload.get('body_pages_before_references')} / "
        f"{payload.get('expected_body_pages')}",
        f"- References page: {payload.get('references_page')}",
        f"- Limitations page: {payload.get('limitations_page')}",
        f"- Appendix evidence: {payload.get('appendix_check', {}).get('verdict', 'NOT_ASSESSED')}",
        f"- Canonical PDF: `{payload.get('pdf')}`",
        f"- PDF SHA-256: `{payload.get('pdf_sha256')}`",
        "",
    ]
    if payload.get("errors"):
        lines.extend(["## Issues found", ""])
        lines.extend(f"- {error}" for error in payload["errors"])
        lines.append("")
    if payload.get("warnings"):
        lines.extend(["## Warnings", ""])
        lines.extend(f"- {warning}" for warning in payload["warnings"])
        lines.append("")
    lines.extend(
        [
            "## Scope",
            "",
            "This is a read-only readiness report. The skill did not submit, upload, or "
            "contact ARR/OpenReview. The author decides whether to submit.",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="paper project root")
    parser.add_argument("--pdf", default=None, help="canonical paper PDF")
    parser.add_argument("--paper-type", choices=("long", "short"), default="long")
    parser.add_argument("--expected-body-pages", type=int, default=None)
    parser.add_argument("--min-last-page-chars", type=int, default=None)
    parser.add_argument("--review-triage", type=Path, help="existing paper: completed reviewer concern / evidence / revision record, relative to --root")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--first-delivery", action="store_true", help="verify the new long paper editorial record and full eight pages before sharing")
    mode.add_argument("--existing-paper", action="store_true", help="existing manuscript using numbered mock reviews instead of triage")
    mode.add_argument("--page-only", action="store_true", help="check pages without ARR evidence files")
    parser.add_argument("--output", default=None, help="JSON report path; default logs/arr_readiness.json or logs/page_check.json")
    parser.add_argument("--report", default=None, help="author-facing Markdown report; default reviews/arr_readiness.md or reviews/page_check.md")
    parser.add_argument("--record-stats", action="store_true", help="Append this check to run telemetry")
    args = parser.parse_args()

    if args.first_delivery and (args.paper_type != "long" or args.review_triage is not None):
        parser.error("--first-delivery is for a new long paper")
    root = Path(args.root).expanduser().resolve()
    pdf = Path(args.pdf).expanduser().resolve() if args.pdf else root / "paper" / "main.pdf"
    min_last_page_chars = args.min_last_page_chars
    if min_last_page_chars is None:
        min_last_page_chars = int(gate_config().get("arr_min_last_page_chars", 500))
    payload = check(
        root,
        pdf,
        args.paper_type,
        args.expected_body_pages,
        min_last_page_chars,
        args.page_only or args.first_delivery,
        args.review_triage, args.first_delivery, args.existing_paper,
    )
    default_name = "first_delivery_check" if args.first_delivery else ("page_check" if args.page_only else "arr_readiness")
    output = Path(args.output).expanduser().resolve() if args.output else root / "logs" / f"{default_name}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = Path(args.report).expanduser().resolve() if args.report else root / "reviews" / f"{default_name}.md"
    write_author_report(report, payload)
    if args.record_stats:
        from record_stats import auto_record_stage
        auto_record_stage(root, default_name, payload["verdict"], "blocked" if payload["errors"] else "passed",
                          str(output), finish=payload["verdict"] == "READY_FOR_ARR_SUBMISSION")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 3 if payload["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
