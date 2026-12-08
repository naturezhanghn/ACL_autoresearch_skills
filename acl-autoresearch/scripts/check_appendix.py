#!/usr/bin/env python3
"""Validate the appendix plan and its link to body claims.

The appendix is supplementary evidence, not a second paper. This gate checks
that every appendix section maps to a body claim, points at real artifacts,
and that any explicitly configured minimum page budget is met. The default is
evidence-driven: no minimum appendix page floor. It does not judge writing
quality or decide acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from contract_lib import load_structured


ALLOWED_KINDS = {
    "experiments",
    "data",
    "reproducibility",
    "derivation",
    "error_analysis",
    "qualitative",
    "prompts",
    "ethics",
    "other",
}


def resolve(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def check_appendix(spec: dict, root: Path, min_pages: int, claim_map: dict | None,
                   actual_pages: int | None) -> dict:
    errors: list[str] = []
    sections = spec.get("sections")
    if not isinstance(sections, list) or not sections:
        errors.append("sections must be a non-empty list")
        sections = []
    declared_claims = set(spec.get("body_claims") or [])
    if claim_map is not None:
        headline = {
            c.get("id") for c in claim_map.get("claims", [])
            if isinstance(c, dict) and c.get("type") == "headline"
        }
        declared_claims |= headline
    seen: set[str] = set()
    covered: set[str] = set()
    kinds: set[str] = set()
    total = 0
    for index, section in enumerate(sections, start=1):
        if not isinstance(section, dict):
            errors.append(f"sections[{index}] must be an object")
            continue
        sid = str(section.get("id", "")).strip()
        if not sid:
            errors.append(f"sections[{index}] missing id")
            continue
        if sid in seen:
            errors.append(f"duplicate appendix id: {sid}")
        seen.add(sid)
        if not str(section.get("title", "")).strip():
            errors.append(f"{sid}: missing title")
        if not str(section.get("body_ref", "")).strip():
            errors.append(f"{sid}: missing body_ref (the body section it supports)")
        pages = section.get("pages")
        if not isinstance(pages, int) or pages <= 0:
            errors.append(f"{sid}: pages must be a positive integer")
        else:
            total += pages
        kind = section.get("kind")
        if kind not in ALLOWED_KINDS:
            errors.append(f"{sid}: invalid kind {kind!r}")
        else:
            kinds.add(kind)
        supports = section.get("supports")
        if not isinstance(supports, list) or not supports:
            errors.append(f"{sid}: supports must name at least one body claim")
        else:
            for cid in supports:
                covered.add(cid)
                if declared_claims and cid not in declared_claims:
                    errors.append(f"{sid}: supports unknown claim {cid}")
        artifacts = section.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            errors.append(f"{sid}: artifacts must be non-empty")
        else:
            for artifact in artifacts:
                if not isinstance(artifact, str) or not artifact:
                    errors.append(f"{sid}: empty artifact path")
                elif not resolve(root, artifact).exists():
                    errors.append(f"{sid}: artifact not found: {artifact}")
    if min_pages > 0 and total < min_pages:
        errors.append(f"appendix page budget {total} < required {min_pages}")
    required_kinds = set(spec.get("required_kinds") or [])
    unknown_required = required_kinds - ALLOWED_KINDS
    if unknown_required:
        errors.append(f"unknown required appendix kinds: {sorted(unknown_required)}")
    missing_kinds = required_kinds - kinds
    if missing_kinds:
        errors.append(f"appendix missing required kinds: {sorted(missing_kinds)}")
    if declared_claims:
        uncovered = declared_claims - covered
        if uncovered:
            errors.append(f"body claims without appendix support: {sorted(uncovered)}")
    if min_pages > 0 and actual_pages is not None and actual_pages < min_pages:
        errors.append(f"compiled appendix pages {actual_pages} < required {min_pages}")
    return {
        "schema_version": "1.0",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "verdict": "PASS" if not errors else "BLOCKED",
        "section_count": len(seen),
        "page_budget": total,
        "min_pages": min_pages,
        "actual_pages": actual_pages,
        "covered_claims": sorted(covered),
        "errors": errors,
        "note": "PASS checks appendix structure and claim linkage, not acceptance.",
    }


def compiled_appendix_pages(pdf: Path) -> tuple[int | None, str | None]:
    """Measure the appendix boundary from the compiled PDF."""
    try:
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as exc:
        return None, str(exc)
    match = re.search(r"Pages:\s+(\d+)", info)
    pages = int(match.group(1)) if match else None
    chunks = text.split("\f")
    reference_page = None
    appendix_page = None
    for number, chunk in enumerate(chunks, 1):
        if reference_page is None and re.search(r"(?im)^\s*references\s*$", chunk):
            reference_page = number
        if reference_page and appendix_page is None and re.search(r"(?im)^\s*appendix\s*$", chunk):
            appendix_page = number
    if appendix_page is None and reference_page:
        for number in range(reference_page, len(chunks) + 1):
            if re.search(r"(?im)^\s*A\s+", chunks[number - 1]):
                appendix_page = number
                break
    if pages is None or appendix_page is None:
        return 0, "could not locate appendix boundary in compiled PDF"
    return pages - appendix_page + 1, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--map", required=True)
    check.add_argument("--root", default=".")
    check.add_argument("--claim-map", default="")
    check.add_argument("--min-pages", type=int, default=0)
    check.add_argument("--actual-pages", type=int, default=None)
    check.add_argument("--pdf", default="", help="compiled PDF used to measure actual appendix pages")
    check.add_argument("--output", default="")
    args = parser.parse_args()
    if args.command != "check":
        return 2
    root = Path(args.root).expanduser().resolve()
    map_path = Path(args.map).expanduser().resolve()
    spec = load_structured(map_path)
    min_pages = args.min_pages or int(spec.get("min_pages", 0) or 0)
    claim_map = None
    if args.claim_map:
        claim_path = Path(args.claim_map).expanduser().resolve()
        if claim_path.exists():
            claim_map = load_structured(claim_path)
    actual_pages = args.actual_pages
    pdf_error = None
    if args.pdf:
        actual_pages, pdf_error = compiled_appendix_pages(Path(args.pdf).expanduser().resolve())
    payload = check_appendix(spec, root, min_pages, claim_map, actual_pages)
    if pdf_error:
        payload["errors"].append(f"compiled PDF audit: {pdf_error}")
        payload["verdict"] = "BLOCKED"
    payload["source_sha256"] = hashlib.sha256(map_path.read_bytes()).hexdigest()
    encoded = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        out = Path(args.output).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)
    return 0 if payload["verdict"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
