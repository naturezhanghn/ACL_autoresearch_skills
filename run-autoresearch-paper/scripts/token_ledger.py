#!/usr/bin/env python3
"""Provider-agnostic token usage ledger for an autoresearch idea run.

Token totals are a required deliverable. This ledger makes them auditable instead
of fabricated: every model call appends one usage record; `summary` aggregates
prompt/completion/total and can write the canonical stats file.

Subcommands:
  add            append one usage record (from a usage-aware wrapper or manual entry)
  import-openai  import a JSONL of provider responses that carry a `usage` object
  summary        aggregate the ledger; optionally update <idea>_stats.json tokens

Never invent counts. Missing usage is recorded as null with source flags so the
run can be marked blocked rather than estimated.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def append_record(ledger: Path, record: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_records(ledger: Path) -> list[dict]:
    if not ledger.exists():
        return []
    records = []
    with ledger.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"skip malformed ledger line: {line[:80]}", file=sys.stderr)
    return records


def make_record(phase, model, prompt, completion, total, call_id, note, source):
    if total is None and prompt is not None and completion is not None:
        total = prompt + completion
    return {
        "timestamp": utc_now(),
        "phase": phase or "unspecified",
        "model": model or "unspecified",
        "call_id": call_id,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
        "source": source,
        "note": note,
    }


def cmd_add(args) -> int:
    ledger = Path(args.ledger).expanduser().resolve()
    record = make_record(
        args.phase, args.model, args.prompt_tokens, args.completion_tokens,
        args.total_tokens, args.call_id, args.note, args.source,
    )
    append_record(ledger, record)
    print(json.dumps(record, ensure_ascii=False))
    return 0


def cmd_import_openai(args) -> int:
    ledger = Path(args.ledger).expanduser().resolve()
    src = Path(args.usage_log).expanduser().resolve()
    if not src.exists():
        print(f"usage log not found: {src}", file=sys.stderr)
        return 2
    count = 0
    with src.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            usage = obj.get("usage") or {}
            prompt = usage.get("prompt_tokens", usage.get("input_tokens"))
            completion = usage.get("completion_tokens", usage.get("output_tokens"))
            total = usage.get("total_tokens")
            if prompt is None and completion is None and total is None:
                continue
            record = make_record(
                args.phase, obj.get("model"), prompt, completion, total,
                obj.get("id"), "imported provider usage", "provider_log",
            )
            append_record(ledger, record)
            count += 1
    print(json.dumps({"imported": count, "ledger": str(ledger)}, ensure_ascii=False))
    return 0


def aggregate(records: list[dict]) -> dict:
    prompt = completion = total = 0
    missing = 0
    per_phase: dict[str, dict] = {}
    for rec in records:
        p, c, t = rec.get("prompt_tokens"), rec.get("completion_tokens"), rec.get("total_tokens")
        if p is None and c is None and t is None:
            missing += 1
            continue
        p = p or 0
        c = c or 0
        t = t if t is not None else p + c
        prompt += p
        completion += c
        total += t
        phase = rec.get("phase", "unspecified")
        bucket = per_phase.setdefault(phase, {"prompt": 0, "completion": 0, "total": 0, "calls": 0})
        bucket["prompt"] += p
        bucket["completion"] += c
        bucket["total"] += t
        bucket["calls"] += 1
    return {
        "calls": len(records),
        "calls_missing_usage": missing,
        "prompt": prompt,
        "completion": completion,
        "total": total,
        "per_phase": per_phase,
        "complete": missing == 0 and len(records) > 0,
    }


def atomic_write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def cmd_summary(args) -> int:
    ledger = Path(args.ledger).expanduser().resolve()
    agg = aggregate(read_records(ledger))
    result = {"ledger": str(ledger), **agg}
    if args.stats:
        stats_path = Path(args.stats).expanduser().resolve()
        stats = {}
        if stats_path.exists():
            with stats_path.open(encoding="utf-8") as handle:
                stats = json.load(handle)
        source = "ledger" if agg["complete"] else "blocked"
        stats["tokens"] = {
            "prompt": agg["prompt"] if agg["complete"] else None,
            "completion": agg["completion"] if agg["complete"] else None,
            "total": agg["total"] if agg["complete"] else None,
            "source": source,
            "estimated": False,
            "calls": agg["calls"],
            "calls_missing_usage": agg["calls_missing_usage"],
        }
        stats["updated_at"] = utc_now()
        atomic_write_json(stats_path, stats)
        result["stats_updated"] = str(stats_path)
        result["token_source"] = source
        if not agg["complete"]:
            result["warning"] = "usage incomplete; stats tokens set to null/blocked, not estimated"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="append one usage record")
    p_add.add_argument("--ledger", required=True)
    p_add.add_argument("--phase")
    p_add.add_argument("--model")
    p_add.add_argument("--prompt-tokens", type=int)
    p_add.add_argument("--completion-tokens", type=int)
    p_add.add_argument("--total-tokens", type=int)
    p_add.add_argument("--call-id")
    p_add.add_argument("--note")
    p_add.add_argument("--source", default="wrapper")
    p_add.set_defaults(func=cmd_add)

    p_imp = sub.add_parser("import-openai", help="import provider usage JSONL")
    p_imp.add_argument("--ledger", required=True)
    p_imp.add_argument("--usage-log", required=True)
    p_imp.add_argument("--phase")
    p_imp.set_defaults(func=cmd_import_openai)

    p_sum = sub.add_parser("summary", help="aggregate ledger; optionally update stats")
    p_sum.add_argument("--ledger", required=True)
    p_sum.add_argument("--stats")
    p_sum.set_defaults(func=cmd_summary)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
