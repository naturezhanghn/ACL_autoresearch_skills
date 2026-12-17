#!/usr/bin/env python3
"""Check split IDs, parent groups, repeated text and label collisions. Never rewrite the source."""
import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
import unicodedata
from pathlib import Path


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Ambiguous record with a repeated JSON key")
    return result


def records(path, raw):
    decoded = raw.decode("utf-8-sig")
    ext = path.suffix.lower()
    if ext in {".csv", ".tsv"}:
        reader = csv.DictReader(io.StringIO(decoded, newline=""), delimiter="\t" if ext == ".tsv" else ",")
        if len(reader.fieldnames or []) != len(set(reader.fieldnames or [])):
            raise ValueError(f"Duplicate column names in {path}")
        return reader
    if ext == ".jsonl":
        return (json.loads(line, object_pairs_hook=unique_object) for line in decoded.splitlines() if line.strip())
    if ext == ".json":
        rows = json.loads(decoded, object_pairs_hook=unique_object)
        if isinstance(rows, list):
            return rows
    raise ValueError(f"Expected CSV, TSV, JSONL or a JSON array in {path}")


def inspect(args):
    indexes = {}
    findings = {}
    examples = []
    snapshots = {}
    texts = {}
    collisions, conflicts = set(), set()
    lineage = getattr(args, "lineage_col", None) or []
    label = getattr(args, "label_col", None)
    if label and not args.text_col:
        raise ValueError("--label-col needs --text-col")
    if len(set(lineage)) != len(lineage) or any(not c.strip() for c in lineage):
        raise ValueError("Use distinct nonempty parent columns")
    fields = {"id": args.id_col}
    if args.group_col:
        fields["group"] = args.group_col
    for col in lineage:
        fields["lineage:" + col] = col
    if args.text_col:
        fields["text"] = args.text_col
    for assignment in args.split:
        name, sep, filename = assignment.partition("=")
        if not sep or not name.strip() or name != name.strip() or name in snapshots:
            raise ValueError("Use distinct --split NAME=FILE assignments")
        path = Path(filename)
        raw = path.read_bytes()
        n = 0
        local_ids = set()
        distinct = {kind: set() for kind in fields if kind != "id"}
        for row in records(path, raw):
            n += 1
            for kind, col in fields.items():
                value = row.get(col) if isinstance(row, dict) else None
                if not isinstance(value, (int, str)) or isinstance(value, bool) or not str(value).strip():
                    raise ValueError(f"{name}, record {n}: missing or invalid {col!r}")
                original = str(value)
                value = original.strip()
                if kind == "text":
                    value = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
                    if not value:
                        raise ValueError(f"{name}, record {n}: normalization erased input")
                token = hashlib.sha256(value.encode("utf-8")).hexdigest()
                if kind == "id":
                    if token in local_ids:
                        raise ValueError(f"Duplicate item ID within {name}, record {n}")
                    local_ids.add(token)
                else:
                    distinct[kind].add(token)
                if kind == "text":
                    raw_hash = hashlib.sha256(original.encode("utf-8")).hexdigest()
                    target = row.get(label) if label else None
                    if label and (type(target) not in (str, int) or not str(target).strip()):
                        raise ValueError(f"{name}, record {n}: missing or invalid {label!r}")
                    first_raw, first_target = texts.setdefault(token, (raw_hash, target))
                    if raw_hash != first_raw:
                        collisions.add(token)
                    if target != first_target:
                        conflicts.add(token)
                previous = indexes.setdefault((kind, token), set())
                if name not in previous:
                    for other in sorted(previous):
                        key = (kind, other, name)
                        findings[key] = findings.get(key, 0) + 1
                        if len(examples) < 20:
                            examples.append({"field": kind, "splits": [other, name], "value_sha256": token})
                    previous.add(name)
        if not n:
            raise ValueError(f"Empty split {name}")
        snapshots[name] = {"filename": path.name, "rows": n, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                           "distinct": {k: len(v) for k, v in distinct.items()}}
    if len(snapshots) < 2 and not (snapshots and getattr(args, "evaluation_only", False)):
        raise ValueError("Cross-split audit needs at least two splits")
    status = "OVERLAP" if findings else ("REVIEW" if conflicts else "PASS")
    report = {"status": status, "source": args.source, "revision": args.revision,
            "license": args.license, "license_sha256": hashlib.sha256(args.license_file.read_bytes()).hexdigest() if args.license_file else None,
            "checks": fields, "splits": snapshots,
            "overlap_counts": [{"field": k, "splits": [a,b], "shared_distinct_values": count} for (k,a,b),count in sorted(findings.items())],
            "overlap_examples": examples,
            "scope": "Exact IDs and declared groups plus optional NFKC, casefolded, whitespace-normalized equality."}
    if len(snapshots) == 1:
        report["scope"] = "Evaluation-only inventory. No training split available to test for contamination."
    if args.text_col:
        report["text_audit"] = {
            "normalization": "NFKC + casefold + collapse whitespace",
            "distinct_normalized": len(texts),
            "groups_merging_distinct_strings": len(collisions),
            "label_column": label,
            "groups_with_conflicting_labels": len(conflicts) if label else None,
            "review_sha256": sorted(conflicts)[:20] + sorted(collisions - conflicts)[:max(0, 20 - len(conflicts))],
            "note": "Inspect collisions against originals before deduplication. Labels may legitimately differ with context. Treat digests as sensitive.",
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", action="append", required=True, metavar="NAME=FILE")
    parser.add_argument("--id-col", required=True)
    parser.add_argument("--group-col")
    parser.add_argument("--lineage-col", action="append", help="Additional parent ID shared by variants. Repeat per relation.")
    parser.add_argument("--text-col")
    parser.add_argument("--label-col", help="Flag conflicting categorical labels on normalized text")
    parser.add_argument("--source", required=True, help="Upstream repository, DOI, or dataset identifier")
    parser.add_argument("--revision", required=True, help="Frozen upstream revision/version")
    parser.add_argument("--license", required=True, help="Recorded license or permission status, including unknown")
    parser.add_argument("--license-file", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = inspect(args)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as td:
            record = Path(td) / "report"
            record.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.link(record, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps({"status": report["status"], "output": str(args.output)}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
