# ACL Dataset Protocol

Use this reference for any collected dataset intended for ACL training,
development, evaluation, or analysis.

## Construct And Unit

Name the construct before choosing a source:

- target behavior or phenomenon;
- population and language scope;
- unit of analysis: document, post, comment, conversation, item, pair, or
  annotation;
- inclusion and exclusion rules;
- intended label or evaluation target;
- split unit and grouping key.

Do not treat a social platform's available fields as the task definition.

## Rights And Access

Record:

- source platform and terms version or retrieval date;
- license or permission basis;
- whether redistribution is allowed;
- whether derived text, identifiers, or model outputs may be released;
- personal-data and deletion constraints;
- geographic, age, or sensitivity restrictions.

Public visibility is not a license. If rights are unclear, keep the item in
quarantine and do not include it in the release split.

## Provenance Record

`provenance.jsonl` should contain one record per collected item or snapshot:

```json
{
  "item_id": "...",
  "source_platform": "...",
  "source_url": "...",
  "source_revision": "...",
  "file_sha256": "...",
  "run_id": "...",
  "dataset_id": "...",
  "retrieved_at": "...",
  "input_hash": "...",
  "raw_record_path": "...",
  "license_status": "...",
  "language": "...",
  "dedup_key": "...",
  "quarantine_reason": null
}
```

Never overwrite the raw record with a normalized or model-generated version.
For a single public file, use `scripts/acquire_snapshot.py` to record the
source, revision, license, byte count and SHA-256 before any normalization.

## Dataset Card

`dataset_card.md` states:

- dataset name, version, and creation date;
- research construct and intended use;
- source platforms, collection window, and query or seed set;
- languages, regions, and demographic limitations;
- item counts by split and source;
- license and redistribution status;
- collection, normalization, and deduplication rules;
- annotation protocol and agreement when labels exist;
- PII handling and removal policy;
- known leakage risks and checks;
- release scope and contact or maintenance plan.

## Normalization

Normalization must be deterministic and rerunnable:

- stable item identifiers;
- UTC timestamps;
- Unicode normalization;
- language detection with a recorded model or library;
- URL cleanup without destroying the original;
- removal of collection-only fields from model inputs;
- explicit handling of deleted, blocked, duplicated, or truncated content.

## Deduplication

Declare the key before running:

- exact source ID;
- canonical URL;
- normalized text hash;
- near-duplicate similarity threshold;
- conversation or thread grouping.

Report the number removed at each stage. Do not deduplicate across train/dev/test
in a way that hides contamination; instead detect and document cross-split
near-duplicates.

## Splits And Leakage

The split unit follows the research claim:

- document-level for independent documents;
- question or item-level for prompts;
- conversation or user-level when related turns share dependence;
- benchmark-level for contamination analysis.

Check:

- exact and near-duplicate overlap;
- source URL overlap;
- template and prompt overlap;
- entity or answer leakage;
- temporal leakage;
- label leakage through metadata;
- benchmark contamination in any pretrained corpus when knowable.

Freeze one split version and record its hash. Do not reselect splits after
looking at test outcomes.

## Personal Data

Remove or mask:

- names and handles when not required for the research construct;
- email addresses, phone numbers, addresses, and account identifiers;
- private messages and access-controlled content;
- sensitive attributes without an approved research basis;
- URLs containing tokens or signed parameters.

Retain a documented mapping only when linkage is necessary, and keep it outside
the release artifact.

## Quarantine

Route an item to `quarantine.jsonl` when:

- rights or license status is unclear;
- the language or task label is uncertain;
- the item may contain personal or sensitive content;
- the record is truncated or structurally broken;
- the source is duplicated under an ambiguous identifier.

Report quarantine counts and reasons. Quarantine is not a silent drop.

## Acceptance Checklist

- [ ] Collection contract approved before execution.
- [ ] Source revision, query or transformation, dataset, digest and retrieval time recorded.
- [ ] Raw snapshot preserved and checksummed.
- [ ] License and redistribution status stated.
- [ ] Normalization script reproducible.
- [ ] Deduplication key and counts reported.
- [ ] Split unit and hash recorded.
- [ ] Leakage checks completed.
- [ ] PII handling documented.
- [ ] Quarantine counts and reasons reported.
- [ ] Dataset card and provenance complete.
- [ ] Parent data gate has accepted the artifact.

Use distinct paths for source, license, data and manifest. Acquisition stages both outputs before publication. On a reported write failure it restores prior files; after an interrupted process, verify the manifest hash and confirm no writer is active before clearing a stale sibling .snapshot-lock directory and retrying.
