"""Consistent publication identities and recency for idea, quality and citation checks."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from pdf_layout import gate_value


def limits():
    return (int(gate_value("quality", "min_fulltext_records", 6)),
            int(gate_value("quality", "min_recent_fulltext_records", 4)))


def identifiers(paper):
    """Deduplicate common forms of one record. Version matching still needs a reader."""
    keys = set()
    for name in ("paper_id", "doi", "url"):
        raw = paper.get(name)
        if not isinstance(raw, str) or not raw.strip():
            continue
        value = raw.strip().casefold().rstrip("/")
        if name == "paper_id":
            keys.add("id:" + value)
        else:
            keys.add(name + ":" + value)
        try:
            link = urlsplit(value)
        except ValueError:
            continue
        if link.hostname in {"doi.org", "dx.doi.org"}:
            value = link.path.strip("/")
        if value.startswith("doi:"):
            value = value[4:].strip()
        if re.match(r"10\.\d{4,9}/", value):
            keys.add("doi:" + value)
            value = value.removeprefix("10.18653/v1/")
        if link.hostname in {"aclanthology.org", "www.aclanthology.org"}:
            value = link.path.strip("/").removesuffix(".pdf")
        if re.fullmatch(r"(?:[12]\d{3}\.[a-z0-9_-]+\.\d+|[a-z]\d{2}-\d+)", value):
            keys.add("acl:" + value)
    return keys


def read_records(papers, *, year=None, legacy=False):
    year = year or datetime.now(timezone.utc).year
    seen, errors = set(), []
    total = recent = 0
    for i, paper in enumerate(papers, 1):
        if not isinstance(paper, dict):
            errors.append(f"literature row {i}: expected an object")
            continue
        name = paper.get("paper_id") or f"row {i}"
        keys = identifiers(paper)
        if not keys:
            errors.append(f"literature {name}: missing stable identity")
            continue
        if seen.intersection(keys):
            errors.append(f"literature {name}: repeated publication or identifier")
            continue
        if len([k for k in keys if k.startswith("acl:")]) > 1:
            errors.append(f"literature {name}: conflicting Anthology identifiers")
            continue
        seen.update(keys)
        raw = str(paper.get("year", "")).strip()
        if not re.fullmatch("[0-9]{4}", raw) or not 1000 <= int(raw) <= year:
            errors.append(f"literature {name}: supply a valid publication year through {year}")
            continue
        if paper.get("read_fulltext") is True or (legacy and "read_fulltext" not in paper
                                                   and paper.get("fulltext_verified") is True):
            total += 1
            recent += int(raw) >= year - 1
    return total, recent, errors


def read_file(path: Path, *, legacy=False):
    records, errors = [], []
    if not path.is_file():
        return 0, 0, ["literature_evidence.jsonl missing"]
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            errors.append(f"literature line {i} is not JSON")
    total, recent, issues = read_records(records, legacy=legacy)
    return total, recent, errors + issues
