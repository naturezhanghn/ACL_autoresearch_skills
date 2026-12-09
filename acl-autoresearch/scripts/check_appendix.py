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
import sys
from datetime import datetime, timezone
from pathlib import Path

from pdf_layout import inspect_pdf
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
    body_claims = spec.get("body_claims", [])
    if not isinstance(body_claims, list) or not all(isinstance(c, str) and c.strip() for c in body_claims):
        errors.append("body_claims must be a list of claim IDs")
        body_claims = []
    declared_claims = set(body_claims)
    known_claims = set(declared_claims)
    if claim_map is not None:
        headline = {
            c.get("id") for c in claim_map.get("claims", [])
            if isinstance(c, dict) and c.get("type") == "headline"
        }
        known_claims = {c["id"] for c in claim_map.get("claims", []) if isinstance(c, dict) and c.get("id")}
        if declared_claims - known_claims:
            errors.append("appendix map declares claims absent from the manuscript claim map")
        declared_claims |= headline
    if not known_claims:
        errors.append("declare the body claim IDs supported by the appendix")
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
                if not isinstance(cid, str) or not cid.strip():
                    errors.append(f"{sid}: invalid claim ID")
                    continue
                covered.add(cid)
                if cid not in known_claims:
                    errors.append(f"{sid}: supports unknown claim {cid}")
        artifacts = section.get("artifacts")
        if not isinstance(artifacts, list) or not artifacts:
            errors.append(f"{sid}: artifacts must be non-empty")
        else:
            for artifact in artifacts:
                if not isinstance(artifact, str) or not artifact:
                    errors.append(f"{sid}: empty artifact path")
                elif not resolve(root, artifact).is_file():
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


def check_final_appendix(root: Path, layout: dict, source: str | None) -> dict:
    """Check the map against current artifacts when an appendix appears in the final paper."""
    if layout["status"] != "READABLE":
        return {"verdict": "NOT_ASSESSED", "errors": ["cannot inspect the appendix in an unreadable PDF"]}
    if not layout.get("appendix_start_page"):
        if source and re.search(r"\\appendix\b", source):
            return {"verdict": "BLOCKED", "errors": ["appendix declared in TeX but missing in the PDF layout"]}
        return {"verdict": "NOT_APPLICABLE", "errors": []}

    path = root / "logs/appendix_map.json"
    receipt = {"map": "logs/appendix_map.json", "verdict": "BLOCKED"}
    try:
        spec = load_structured(path)
        receipt["source_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        claims = root / "logs/claim_map.yaml"
        claim_map = load_structured(claims) if claims.exists() else None
        if claim_map is not None:
            receipt["claim_map_sha256"] = hashlib.sha256(claims.read_bytes()).hexdigest()
        receipt.update(check_appendix(spec, root, int(spec.get("min_pages", 0)), claim_map,
                                      layout.get("appendix_pages")))
    except (OSError, ValueError, TypeError, RuntimeError, KeyError) as exc:
        receipt["errors"] = [str(exc)]
    return receipt


def compiled_appendix_pages(pdf: Path) -> tuple[int | None, str | None]:
    """Measure the appendix boundary from the compiled PDF."""
    layout = inspect_pdf(pdf)
    if layout["status"] != "READABLE":
        return None, layout["error"]
    if not layout["appendix_start_page"]:
        return 0, "could not locate appendix boundary in compiled PDF"
    return layout["appendix_pages"], None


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
