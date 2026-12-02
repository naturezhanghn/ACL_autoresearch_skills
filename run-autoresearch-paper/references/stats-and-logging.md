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
- Use `scripts/token_ledger.py` as the concrete accounting path: `add` appends one usage record per model call, `import-openai` ingests provider usage JSONL, and `summary --stats <idea>_stats.json` aggregates exact prompt/completion/total and writes the stats tokens field. Missing usage is recorded as null with `source: "blocked"`, never estimated.
- Use provider or wrapper usage metadata for exact token counts.
- Sum all model calls used in the paper lifecycle: idea review, literature search, drafting, coding, experiments, review, and revision.
- If exact counts are unavailable while the user still requires totals, write `null`, `source: "blocked"`, and stop completion until accounting is fixed. Do not estimate unless the user explicitly authorizes an estimate.
- Never replace missing token data with an invented number.

## Time Accounting

Use wall-clock UTC timestamps. `elapsed_seconds` is the difference between idea work start and final completion. Record stage durations separately. If work pauses for the user or external scheduler, record both elapsed wall time and active compute time when available.

## GPU Telemetry

Record:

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

## Metric Loop, Orchestrator, and Worktree Logs

The three automation layers add structured evidence without replacing the
canonical stats file:

```text
logs/metric-loop-*/
  contract_snapshot.json (or config_snapshot.json)
  config_snapshot.json
  loop_state.json
  results.tsv
  handoff.json
  holdout.json
  summary.json
  evals.json
  logs/*-verify.log
  logs/*-guard-*.log

logs/orchestrator-state.json
logs/checkpoints/cycle-*.json
logs/handoff.json

logs/runs/<run_id>.json
logs/stage_evidence.jsonl
logs/integrity_report.json
logs/provider_capabilities.json
logs/budget_report.json
logs/watchdog.json

logs/scientific-regression.yaml
logs/scientific-regression.json

logs/fork-round-*/
  manifest.json
  winner.json
  _briefs/*.md
```

- `results.tsv` records the search signal and keep/revert decision.
- `holdout.json` is independent acceptance evidence, never a search signal.
- `handoff.json` is the machine-readable output of a loop or orchestrator stage.
- `orchestrator-state.json` records progress units, pending verification,
  plateau, and hop outcomes.
- `runs/<run_id>.json` separates `done` from `accepted`; `stage_evidence.jsonl`
  records the accepted artifact and verdict provenance.
- Integrity, provider, budget, and watchdog reports are execution gates, not
  paper quality scores.
- `scientific-regression.json` records metric regressions and changed protocol
  invariants; `evals.json` records TSV trends and plateau diagnosis.
- `manifest.json` and `winner.json` record branch parity, assignments, metrics,
  and the selected commit; they do not imply a merge or paper acceptance.

### Proactive research logs

For a multi-session or multi-candidate run, keep:

```text
logs/research_state.json
logs/proactive_decisions.jsonl (optional export)
```

`research_state.json` is the authoritative durable record for:

- the standing goal;
- registered experimental oracles;
- proposed questions and the closest-work boundary;
- expected evidence gain and estimated cost;
- authority level and approval reference;
- the `act / prepare / ask / defer / silence / abort` decision;
- actual cost, outcome, and belief update.

It complements, but does not replace, `<idea-id>_stats.json`. The stats file
records execution cost and artifacts; research state records why the run chose
one action over another. Do not mark a belief supported unless the outcome has
saved evidence. Do not estimate missing cost or token values.

Reference these artifacts from the idea stats record with `--artifact` and
preserve the Git SHAs needed to reproduce every kept or selected result.

## Update Protocol

Use `scripts/record_stats.py` after every stage and before the final response. The script must never silently delete an existing field. If two writers may update the same stats file, serialize updates or reject the write when a lock exists.
