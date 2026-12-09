# Statistics and Logging

## Canonical Stats File

Write `<STATS_ROOT>/<idea-id>_stats.json` with:

```json
{
  "idea_id": "example",
  "status": "running",
  "started_at": "ISO-8601",
  "updated_at": "ISO-8601",
  "finished_at": null,
  "elapsed_seconds": 0,
  "tokens": {
    "prompt": null,
    "completion": null,
    "total": null,
    "source": "unavailable",
    "estimated": false
  },
  "stages": [],
  "gpu": {
    "devices": [],
    "peak_memory_mib": {},
    "average_utilization_pct": {}
  },
  "artifacts": [],
  "blockers": []
}
```

## Token Accounting

- If the user requires exact token totals, set up a usage-aware provider wrapper or exported usage log before Phase 0. A run without a viable token-accounting path is blocked, not estimated.
- Use `scripts/token_ledger.py` as the concrete accounting path: `add` appends one usage record per model call, `import-openai` ingests provider usage JSONL, and `summary --stats <idea>_stats.json` aggregates exact prompt/completion/total and writes the stats tokens field. Import each provider export once. The importer reads responses with usage fields. Reconcile imported IDs and component counts with the complete export, and add a missing-usage record for any call without counts. Report unavailable lifecycle totals as null.
- Use provider or wrapper usage metadata for exact token counts.
- Reconcile unique calls against provider records before reporting a lifecycle total. Cover idea review, literature search, drafting, coding, experiments, review, and revision.
- If exact counts are unavailable while the user still requires totals, write `null`, `source: "blocked"`, and stop completion until accounting is fixed. Do not estimate unless the user explicitly authorizes an estimate.
- Never replace missing token data with an invented number.

## Time Accounting

Use wall-clock UTC timestamps. `elapsed_seconds` is the difference between idea work start and final completion. Record stage durations separately. If work pauses for the user or external scheduler, record both elapsed wall time and active compute time when available.

## GPU Telemetry

For GPU jobs, record the fields below. For CPU evaluation, record the command, environment and elapsed time.

- device index/name;
- total, used, and peak memory;
- average and peak utilization;
- external co-resident processes;
- command and run ID;
- duration.

Use `scripts/gpu_status.py` for a snapshot. For scheduling, retain periodic samples under `logs/gpu/`.

## Artifact Inventory

Record relative paths for:

- final PDF;
- LaTeX source archive;
- code archive;
- data or acquisition scripts;
- tables and figures;
- experiment logs;
- citation audit;
- mock reviews;
- artifact README.

Every path is relative to the idea folder or clearly labeled as the sibling stats folder.

## Update Protocol

Use `scripts/record_stats.py` after every stage and before the final response. The script must never silently delete an existing field. If two writers may update the same stats file, serialize updates or reject the write when a lock exists.

After resolving dependencies, record the distributions actually used with `record_stats.py --stats <stats.json> --phase setup --event "environment checked" --dependency PyYAML --dependency jsonschema`. If packages were installed, describe the actual installation action in the event. For template builds attach the TeX engine version and build log with `--artifact`.
