---
name: acl-data-collection
description: "Collect reproducible, permission-aware NLP research data through Apify Actors for ACL/ARR datasets and evaluations, with source manifests, licenses, immutable snapshots, dataset cards, split units, deduplication, and leakage checks. Use for public web, social-post, review, search-result, or document-corpus collection needed by an ACL research project. Not for lead generation, contact enrichment, advertising intelligence, or other commercial scraping."
---

# ACL Data Collection

Build a bounded, reproducible data artifact for an ACL/NLP research project. The
output is evidence for a dataset or evaluation, not an unbounded web dump.

## Scope And Handoff

Start from a bounded collection request or a data gap identified by the research orchestrator. Define the following before acquisition:

- the research construct and unit of analysis;
- the target population and language scope;
- the collection query and time window;
- the split unit, annotation need, and metric;
- the license and redistribution boundary.

This skill produces the raw snapshot, normalized records, provenance, dataset
card, and collection log. Report which research question, population and evaluation the artifact supports. In a full run, the orchestrator uses this report at its data gate.

## Non-Negotiables

1. Do not collect private, access-controlled, or disallowed content.
2. Do not infer consent or a license from public availability.
3. Preserve raw fields before normalization.
4. Record the exact Actor, input, run, dataset, timestamp, and item count.
5. Keep unclear-rights, unclear-language, or unlabelled items in quarantine.
6. Run deduplication and train/dev/test contamination checks before release.

## Prerequisites

- Apify CLI v1.5.0 or newer.
- An authenticated session or a runtime-provided `APIFY_TOKEN`.
- A project-approved output directory, normally `<idea-dir>/data/`.

Use the host’s authenticated session when available. For an Apify collection, Codex can use a runtime token or the CLI login flow:

```bash
apify login
```

```bash
export APIFY_TOKEN=<value-from-secret-store>
```

Read credentials at runtime from the environment, the host's secret store, or an
explicitly sourced private environment file. Never commit the token or print it
in a command transcript, log, dataset card, or artifact.

## Workflow

### 1. Write The Collection Contract

Read [references/acl-dataset-protocol.md](references/acl-dataset-protocol.md) and
write a short manifest before collecting:

```text
construct:
population:
languages:
query or seeds:
time window:
include/exclude rules:
expected item count:
license/terms:
split unit:
leakage risks:
annotation plan:
storage and release plan:
```

If collection is permitted but redistribution is unresolved, limit the pilot to the permitted scope and mark release blocked. When collection permission itself is unclear, resolve it or choose another source before collecting.

### 2. Select A Pattern And Actor

Read [references/collection-patterns.md](references/collection-patterns.md) for
research-oriented pipeline shapes. Use
[references/apify/actor-index.md](references/apify/actor-index.md) to find a
candidate Actor.

Search dynamically if no indexed Actor fits:

```bash
apify actors search "KEYWORDS" \
  --user-agent apify-agent-skills/apify-ultimate-scraper \
  --json --limit 10 2>/dev/null
```

Prefer an Apify-maintained Actor when it meets the same collection need. Record
why the selected Actor fits and why alternatives were rejected.

### 3. Inspect The Schema And Cost

Fetch the input schema and README:

```bash
apify actors info "ACTOR_ID" \
  --user-agent apify-agent-skills/apify-ultimate-scraper \
  --input --json 2>/dev/null

apify actors info "ACTOR_ID" \
  --user-agent apify-agent-skills/apify-ultimate-scraper --readme
```

Read [references/apify/gotchas.md](references/apify/gotchas.md) before running a
pay-per-event Actor. Estimate the maximum item count and cost. Treat every cost
estimate as approximate and obtain user confirmation when the project's budget
threshold requires it.

### 4. Run A Bounded Collection

Use an input file for reproducible inputs:

```bash
apify actors call "ACTOR_ID" \
  --input-file input.json \
  --user-agent apify-agent-skills/apify-ultimate-scraper \
  --json 2>/dev/null
```

For long jobs:

```bash
apify actors start "ACTOR_ID" \
  --input-file input.json \
  --user-agent apify-agent-skills/apify-ultimate-scraper \
  --json 2>/dev/null
```

Save the run metadata before fetching items. Preserve:

- Actor ID and version when available;
- input JSON hash and exact input file;
- run ID, dataset ID, status, start/end time;
- requested limit and actual item count;
- item schema and retrieval command.

Fetch the dataset:

```bash
apify datasets get-items DATASET_ID \
  --user-agent apify-agent-skills/apify-ultimate-scraper \
  --format json
```

Keep the immutable dataset ID or a checksummed raw snapshot. Do not overwrite the
raw snapshot with normalized records.

### 5. Normalize Deterministically

Write a script that:

1. preserves the raw record identifier and source URL;
2. normalizes timestamps to UTC;
3. records language and language-detection confidence;
4. deduplicates by a declared key;
5. removes or masks personal data according to the approved protocol;
6. filters by the collection contract;
7. routes ambiguous records to `quarantine.jsonl`;
8. materializes provisional splits by the specified grouping key and records counts, hashes and overlap. Freeze the splits for experiments after leakage and licensing checks.

Run the script on the pilot snapshot before the full collection.

### 6. Build The Dataset Card And Provenance

Create under `<idea-dir>/data/`:

```text
dataset_card.md
provenance.jsonl
collection.log
source_manifest.json
raw/
normalized/
quarantine.jsonl
```

The dataset card states the construct, population, collection window, languages,
licenses, known exclusions, item counts, deduplication rule, split unit,
annotation status, leakage checks, PII handling, and allowed release scope.

For a comparative experiment, give the baseline and candidates the same versioned split manifest. Keep items from the same split unit together. Record which units were available for search and which were reserved for confirmation. If cleaning changes the eligible population, version the snapshot and recompute both sides of the comparison.

### 7. Hand Off To The Data Gate

Report:

- the approved collection contract and actual item counts;
- source and license status;
- immutable run and dataset identifiers;
- normalization and deduplication results;
- leakage and contamination checks;
- quarantine counts and reasons;
- remaining legal, ethical, annotation, or split blockers.

Do not present the dataset as ready for experiments until the parent gate accepts
these artifacts.

## References

- `references/acl-dataset-protocol.md`: license, provenance, dataset-card,
  deduplication, split, and leakage contract.
- `references/collection-patterns.md`: research-oriented collection shapes for
  public discourse, reviews, web content, search results, and document corpora.
- `references/apify/actor-index.md`: Actor lookup by platform and data type.
- `references/apify/gotchas.md`: authentication, cost, pagination, and common
  execution failures.
