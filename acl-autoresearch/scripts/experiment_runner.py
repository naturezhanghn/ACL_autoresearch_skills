#!/usr/bin/env python3
"""Run cached, ordered inference with pilot and final health checks."""
from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable


def canonical_key(item: dict[str, Any]) -> str:
    encoded = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def empty_output(record):
    value = record.get("output")
    return value is None or (isinstance(value, str) and not value.strip()) or value in ([], {})


def check_pilot_health(
    records: list[dict[str, Any]],
    max_trunc_rate: float = 0.02,
    max_parse_fail_rate: float = 0.02,
    max_filter_rate: float = 0.01,
    max_empty_rate: float = 0.02,
) -> dict[str, Any]:
    n = len(records)
    if n == 0:
        return {"healthy": False, "n": 0, "reasons": ["empty pilot batch"]}
    trunc = sum(1 for r in records if r.get("truncated"))
    pfail = sum(1 for r in records if r.get("parse_failed"))
    flt = sum(1 for r in records if r.get("http_filtered"))
    empty = sum(1 for r in records if empty_output(r) and not r.get("http_filtered"))

    rates = {
        "truncation_rate": trunc / n,
        "parse_fail_rate": pfail / n,
        "api_filter_rate": flt / n,
        "empty_rate": empty / n,
    }
    reasons: list[str] = []
    if rates["truncation_rate"] > max_trunc_rate:
        reasons.append(f"truncation_rate {rates['truncation_rate']:.1%} > {max_trunc_rate:.1%}")
    if rates["parse_fail_rate"] > max_parse_fail_rate:
        reasons.append(f"parse_fail_rate {rates['parse_fail_rate']:.1%} > {max_parse_fail_rate:.1%}")
    if rates["api_filter_rate"] > max_filter_rate:
        reasons.append(f"api_filter_rate {rates['api_filter_rate']:.1%} > {max_filter_rate:.1%}")
    if rates["empty_rate"] > max_empty_rate:
        reasons.append(f"empty_rate {rates['empty_rate']:.1%} > {max_empty_rate:.1%}")
    return {"healthy": not reasons, "n": n, "rates": rates, "reasons": reasons}


class ParallelCachedRunner:
    def __init__(self, cache_db: Path, max_workers: int = 8, *, cache_namespace: str | None = None) -> None:
        self.cache_db = Path(cache_db)
        self.cache_db.parent.mkdir(parents=True, exist_ok=True)
        self.max_workers = max(1, max_workers)
        self._lock = threading.Lock()
        if cache_namespace is not None and not cache_namespace.strip():
            raise ValueError("cache_namespace must identify the inference configuration")
        self.cache_namespace = cache_namespace
        self._worker_namespaces = {}
        self._inflight = {}
        self._init_db()

    def _init_db(self) -> None:
        with contextlib.closing(sqlite3.connect(self.cache_db)) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS responses (cache_key TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at REAL NOT NULL)"
            )
            conn.commit()

    def _get_cached(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            with contextlib.closing(sqlite3.connect(self.cache_db)) as conn:
                row = conn.execute("SELECT payload FROM responses WHERE cache_key = ?", (key,)).fetchone()
                return json.loads(row[0]) if row else None

    def _put_cached(self, key: str, payload: dict[str, Any]) -> None:
        encoded = json.dumps(payload, ensure_ascii=False)
        with self._lock:
            with contextlib.closing(sqlite3.connect(self.cache_db)) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO responses (cache_key, payload, created_at) VALUES (?, ?, ?)",
                    (key, encoded, time.time()),
                )
                conn.commit()

    def run_batch(
        self,
        items: list[dict[str, Any]],
        worker_fn: Callable[[dict[str, Any]], dict[str, Any]],
        pilot_n: int = 32,
        enforce_circuit_breaker: bool = True,
    ) -> dict[str, Any]:
        results: list[dict[str, Any] | None] = [None] * len(items)
        cache_hits = 0
        executed = 0

        if pilot_n <= 0:
            raise ValueError("pilot_n must be positive")
        with self._lock:
            namespace = self.cache_namespace
            if namespace is None:
                # Without an explicit revision, reuse only this live worker's results.
                if worker_fn not in self._worker_namespaces:
                    self._worker_namespaces[worker_fn] = uuid.uuid4().hex
                namespace = self._worker_namespaces[worker_fn]

        def process(idx: int, item: dict[str, Any]) -> tuple[int, dict[str, Any], bool]:
            key = canonical_key({"namespace": namespace, "request": item})
            with self._lock:
                future = self._inflight.get(key)
                owner = future is None
                if owner:
                    future = concurrent.futures.Future()
                    self._inflight[key] = future
            if not owner:
                return idx, future.result(), True
            try:
                cached = self._get_cached(key)
                if cached is not None:
                    future.set_result(cached)
                    return idx, cached, True
                out = worker_fn(item)
                if not isinstance(out, dict):
                    out = {"output": out}
                if check_pilot_health([out])["healthy"]:
                    self._put_cached(key, out)
                future.set_result(out)
                return idx, out, False
            except BaseException as exc:
                future.set_exception(exc)
                raise
            finally:
                with self._lock:
                    del self._inflight[key]

        # Stage 1: Pilot slice + Circuit Breaker
        first_n = min(pilot_n, len(items)) if enforce_circuit_breaker else len(items)
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futs = [pool.submit(process, i, items[i]) for i in range(first_n)]
            for fut in concurrent.futures.as_completed(futs):
                idx, out, hit = fut.result()
                results[idx] = out
                cache_hits += int(hit)
                executed += int(not hit)

        pilot_records = [r for r in results[:first_n] if r is not None]
        health = check_pilot_health(pilot_records)
        if enforce_circuit_breaker and not health["healthy"]:
            return {
                "status": "TRIPPED",
                "pilot_health": health,
                "cache_hits": cache_hits,
                "executed": executed,
                "results": pilot_records,
            }

        # Stage 2: Remaining items in parallel
        if first_n < len(items):
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as pool:
                futs = [pool.submit(process, i, items[i]) for i in range(first_n, len(items))]
                for fut in concurrent.futures.as_completed(futs):
                    idx, out, hit = fut.result()
                    results[idx] = out
                    cache_hits += int(hit)
                    executed += int(not hit)

        final_health = check_pilot_health([r for r in results if r is not None])
        return {
            "status": "COMPLETED" if final_health["healthy"] else "FAILED_HEALTH",
            "final_health": final_health,
            "pilot_health": health,
            "cache_hits": cache_hits,
            "executed": executed,
            "total": len(items),
            "results": results,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_chk = sub.add_parser("check-pilot", help="Inspect a pilot JSONL log with the circuit breaker")
    p_chk.add_argument("--input", type=Path, required=True)
    p_chk.add_argument("--max-trunc", type=float, default=0.02)
    p_chk.add_argument("--max-parse-fail", type=float, default=0.02)
    p_chk.add_argument("--max-filter", type=float, default=0.01)

    p_stat = sub.add_parser("cache-stats", help="Show SQLite cache count")
    p_stat.add_argument("--cache-db", type=Path, required=True)

    args = parser.parse_args()
    if args.command == "check-pilot":
        records = [json.loads(line) for line in args.input.read_text(encoding="utf-8").splitlines() if line.strip()]
        health = check_pilot_health(records, args.max_trunc, args.max_parse_fail, args.max_filter)
        print(json.dumps(health, ensure_ascii=False, indent=2))
        return 0 if health["healthy"] else 4
    if not args.cache_db.is_file():
        parser.error(f"cache does not exist: {args.cache_db}")
    with contextlib.closing(sqlite3.connect(args.cache_db)) as conn:
        try:
            cnt = conn.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
        except sqlite3.DatabaseError as exc:
            parser.error(str(exc))
    print(json.dumps({"cache_db": str(args.cache_db), "entries": cnt}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
