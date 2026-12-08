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
import subprocess
from datetime import datetime, timezone
from pathlib import Path


SCHEMA_VERSION = "1.0"
EXPECTED_BODY_PAGES = {"long": 8, "short": 4}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str]) -> tuple[int, str]:
    try:
        process = subprocess.run(command, text=True, capture_output=True)
        return process.returncode, process.stdout + process.stderr
    except FileNotFoundError:
        return 127, f"missing executable: {command[0]}"


def pdf_text(pdf: Path) -> tuple[int | None, list[str] | None, str | None]:
    code, info = run(["pdfinfo", str(pdf)])
    if code != 0:
        return None, None, info[-800:]
    pages_match = re.search(r"Pages:\s+(\d+)", info)
    pages = int(pages_match.group(1)) if pages_match else None
    code, text = run(["pdftotext", "-raw", str(pdf), "-"])
    if code != 0:
        return pages, None, text[-800:]
    return pages, text.split("\f"), None


def page_with_heading(page_texts: list[str], heading: str, start: int = 1) -> int | None:
    pattern = re.compile(rf"(?im)^\s*(?:\d+\s+)?{re.escape(heading)}(?:\s+\d+)?\s*$")
    for index in range(max(start, 1), len(page_texts) + 1):
        if pattern.search(page_texts[index - 1]):
            return index
    return None


def substantive_last_body_page(page_text: str, min_chars: int) -> tuple[bool, int, bool]:
    compact = re.sub(r"\s+", "", page_text)
    has_float = bool(re.search(r"(?im)^\s*(?:figure|table)\s+\d+", page_text))
    threshold = min_chars if not has_float else min(min_chars, 150)
    return len(compact) >= threshold, len(compact), has_float


def read_arr_report(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, "missing"
    text = path.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"(?im)^\s*(?:overall\s+)?verdict\s*:\s*(pass|accepted|accept)\s*$", text)
    if not match:
        return False, "missing 'Verdict: PASS' line"
    return True, "PASS"


def paper_pdfs(root: Path) -> list[Path]:
    candidates = {p.resolve() for p in (root / "paper").glob("*.pdf") if p.is_file()}
    candidates |= {p.resolve() for p in root.glob("*.pdf") if p.is_file()}
    return sorted(candidates)


def check(root: Path, pdf: Path, paper_type: str, expected_body: int | None,
          min_last_page_chars: int, page_only: bool) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    expected = expected_body if expected_body is not None else EXPECTED_BODY_PAGES[paper_type]

    if not pdf.exists():
        errors.append(f"PDF is missing: {pdf}")
        return {
            "schema_version": SCHEMA_VERSION,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "verdict": "NEEDS_REVISION",
            "readiness": "REVISE",
            "author_message": "Needs revision: no readable final PDF was found.",
            "paper_type": paper_type,
            "pdf": str(pdf),
            "expected_body_pages": expected,
            "errors": errors,
            "warnings": warnings,
            "note": "ARR readiness check inspects the package; it does not submit or accept the paper.",
        }

    pages, page_texts, error = pdf_text(pdf)
    last_chars: int | None = None
    last_ok = False
    has_float = False
    body_pages: int | None = None
    references_page: int | None = None
    limitations_page: int | None = None
    appendix_page: int | None = None
    if pages is None or page_texts is None:
        errors.append(f"PDF is unreadable: {error}")
    else:
        references_page = page_with_heading(page_texts, "References", start=2)
        limitations_page = page_with_heading(page_texts, "Limitations", start=2)
        if references_page is None:
            errors.append("cannot locate a standalone References page")
            body_pages = None
        else:
            body_pages = references_page - 1
            if body_pages != expected:
                errors.append(
                    f"{paper_type} paper must have exactly {expected} body pages before References; "
                    f"found {body_pages}. References and appendices are excluded."
                )
            if limitations_page is None:
                errors.append("Limitations section is missing")
            elif limitations_page > references_page:
                errors.append("Limitations must appear before References")
            if body_pages >= 1:
                last_ok, last_chars, has_float = substantive_last_body_page(
                    page_texts[body_pages - 1], min_last_page_chars
                )
                if not last_ok:
                    errors.append(
                        f"last body page is not substantive: {last_chars} non-whitespace characters "
                        f"(minimum {min_last_page_chars}, or {min(min_last_page_chars, 150)} with a float)"
                    )
            else:
                last_chars = None
                last_ok = False
                has_float = False
        if references_page:
            for index in range(references_page + 1, len(page_texts) + 1):
                if re.search(r"(?im)^\s*(?:appendix\s*$|A\s+[A-Z])", page_texts[index - 1]):
                    appendix_page = index
                    break

    artifacts = {
        "arr_report": root / "reviews" / "arr_compliance.md",
        "responsible_nlp_checklist": root / "reviews" / "responsible_nlp_checklist.md",
        "citation_audit": root / "reviews" / "citation_audit.csv",
        "bib": root / "paper" / "refs.bib",
        "main_tex": root / "paper" / "main.tex",
    }
    artifact_status: dict[str, dict] = {}
    if not page_only:
        report_ok, report_detail = read_arr_report(artifacts["arr_report"])
        artifact_status["arr_report"] = {
            "path": str(artifacts["arr_report"]),
            "ok": report_ok,
            "detail": report_detail,
        }
        if not report_ok:
            errors.append(
                "reviews/arr_compliance.md is missing or does not end with 'Verdict: PASS'"
            )
        for name in ("responsible_nlp_checklist", "citation_audit", "bib", "main_tex"):
            path = artifacts[name]
            ok = path.exists()
            artifact_status[name] = {"path": str(path), "ok": ok}
            if not ok:
                errors.append(f"missing required ARR artifact: {path.relative_to(root)}")

    duplicates = paper_pdfs(root)
    if len(duplicates) > 1:
        errors.append(
            "more than one paper PDF is present; keep one canonical PDF and move backups out of paper/: "
            + ", ".join(str(path.relative_to(root)) for path in duplicates)
        )
    elif not duplicates:
        warnings.append("no paper PDF found at the project root or paper/")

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
        "appendix_start_page": appendix_page,
        "last_body_page_non_whitespace_chars": last_chars,
        "last_body_page_substantive": last_ok,
        "last_body_page_has_float": has_float,
        "artifacts": artifact_status,
        "paper_pdfs": [str(path.relative_to(root)) for path in duplicates],
        "errors": errors,
        "warnings": warnings,
        "official_rule": {
            "source": "ACL/ARR call for papers",
            "checked_date": None,
            "note": "Refresh the live official rule before making a submission decision.",
        },
        "main_tex_sha256": sha256(artifacts["main_tex"]) if artifacts["main_tex"].exists() else None,
        "note": "Read-only readiness report. It does not submit, upload, or contact ARR/OpenReview.",
    }
    return payload


def write_author_report(path: Path, payload: dict) -> None:
    lines = [
        "# ARR Readiness",
        "",
        f"**{payload['author_message']}**",
        "",
        f"- Verdict: `{payload['verdict']}`",
        f"- Paper type: {payload.get('paper_type')}",
        f"- Body pages before References: {payload.get('body_pages_before_references')} / "
        f"{payload.get('expected_body_pages')}",
        f"- References page: {payload.get('references_page')}",
        f"- Limitations page: {payload.get('limitations_page')}",
        f"- Canonical PDF: `{payload.get('pdf')}`",
        f"- PDF SHA-256: `{payload.get('pdf_sha256')}`",
        "",
    ]
    if payload.get("errors"):
        lines.extend(["## Must fix before ARR submission", ""])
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
    parser.add_argument("--min-last-page-chars", type=int, default=500)
    parser.add_argument("--page-only", action="store_true", help="check pages without ARR evidence files")
    parser.add_argument("--output", default=None, help="JSON report path; default logs/arr_readiness.json")
    parser.add_argument("--report", default=None, help="author-facing Markdown report; default reviews/arr_readiness.md")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    pdf = Path(args.pdf).expanduser().resolve() if args.pdf else root / "paper" / "main.pdf"
    payload = check(
        root,
        pdf,
        args.paper_type,
        args.expected_body_pages,
        args.min_last_page_chars,
        args.page_only,
    )
    output = Path(args.output).expanduser().resolve() if args.output else root / "logs" / "arr_readiness.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = Path(args.report).expanduser().resolve() if args.report else root / "reviews" / "arr_readiness.md"
    write_author_report(report, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["readiness"] == "READY" else 3


if __name__ == "__main__":
    raise SystemExit(main())
