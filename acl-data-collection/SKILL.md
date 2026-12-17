---
name: acl-data-collection
description: "Build or audit a bounded, reproducible NLP dataset from a versioned public release, a provided local snapshot or an authorized web source. Record rights, provenance, splits, leakage and exclusions for downstream experiments."
---

# ACL Data Collection

Start from the population and the unit that must remain independent. Read the [dataset protocol](references/acl-dataset-protocol.md). Preserve a count trail from acquisition through eligibility, exclusions, scoring and release.

For menus, conversations and related prompts, compare what one request can see with what other unlabeled requests reveal. Try a baseline using order or history alone. Keep labels, source IDs, filenames and grouping roles out of its inputs. Document who gets batch access. An exposed cue alone cannot prove a model used it.

Run `python scripts/audit_visibility.py views.jsonl` on an explicit projection such as `{"id":"q7","split":"test","context":["text","question"],"history":[["turn","reply"]]}`. Use opaque unique IDs and fixed context fields. History may be empty. The diagnostic counts exact duplicates and one-turn extensions within and across splits. Add `--events events.jsonl` for a separate join of Boolean records like `{"id":"q7","event":true}`. Inspect the aggregate event table and contradictory labels. Longer matches, normalization, implicit IDs and semantic overlap need separate checks.

A common intersection can silently drop the same missing item from every system. Compare each arm against a separate roster of eligible IDs and parent IDs. If the scoring rule also determines eligibility, keep the original mask for one comparison, then rebuild it under the new rule. Record which IDs move and why.

When labels can be completed in several ways, preserve the IDs that tie judgments together. Save whether a choice applies to a single item, a whole batch or all systems. Keep explicit support, partial evidence and unresolved cases separate. Record passage coordinates, text versions and neighboring context for claims that depend on a wider reading. An unsuccessful search leaves a label open.

For a release decision, keep an independent roster with split and parent IDs. Store the confidence before rounding, the actual decision and the potential answer separately. Distinguish a missing query from a negative answer. For a search study record what a failed query rules out. A search that can confirm presence but misses valid sources cannot identify absence.

## Before large-scale collection or training

- **Rights and access.** Check the licence for use, derivative works and redistribution separately. Unknown rights stay unresolved. Where permitted, release retrieval code, versions, aggregate counts and checksums while keeping restricted text, answers, personal data and keys private. Redact examples before sharing them. A hash can still identify short or sensitive content.
- **Lineage.** Give each example a stable ID and a parent ID. Partition whole documents, conversations, speakers or source questions before translation, paraphrase or augmentation. New IDs do not break dependence. Keep the parent for statistical resampling. For multiple relations, keep connected groups together and check each relation. If a published split leaks, preserve the original and report an explicitly defined clean sensitivity split with both denominators.
- **Meaning.** Preserve raw inputs. Inspect exact and near duplicates and cases where normalization merges distinct strings or labels. Names, case, negation, accents and dialect can carry meaning. Keep reversible mappings, reasons and counts. Do not silently drop conflicting labels. Stress-test conclusions on plausible construction choices.
- **Human evidence.** Sample before unblinding. Hide method and gold identities, randomize display order, keep the key private and collect independent judgments. An empty or partially returned sheet cannot establish completed double review. Report actual coverage, agreement before adjudication, disagreements and exclusions. Separate model labels from human evidence.

1. **Select the source.** Prefer the benchmark's official release or a supplied local snapshot. For a repository or dataset hub pin a commit and configuration. For a direct download record its version, URL and file digest. For a restricted source record the reproducible acquisition instructions and permitted release scope.
2. **Preserve the snapshot.** Record retrieval date, source license, file paths and hashes, schema, IDs and input parameters. Keep raw and normalized rows separate. Inspect a small sample against the source before building the complete split.
3. **Control leakage.** Partition by the declared group (document, argument, conversation or question). Check repeated IDs, normalized text and source overlap, including related prompts, translations and rewrites. Preserve exclusions and their reason. When an existing public split has contamination, report the supplied result and an explicit cleaned sensitivity population.
4. **Verify labels.** Separate source votes, aggregation, model outputs and newly collected human judgments. Use opaque sample IDs, keep the answer key separate, and report completed paired ratings, coverage, disagreements and uncertainty. A generated sheet is a preparation artifact.
5. **Hand back evidence.** Return the immutable release, source manifest, dataset card, split/group counts, leakage report and reproducible preparation command. For a paper these feed the experiment matrix and scientific-scale check. An existing well-documented frozen dataset can be used directly after verification.

For a single public file, freeze it without a custom downloader:

```bash
python scripts/acquire_snapshot.py \
  --source https://example.org/release.jsonl \
  --output data/raw/release.jsonl \
  --manifest data/acquisition.yaml \
  --source-id example-release --revision v1 --license CC-BY-4.0 \
  --license-file data/raw/LICENSE
```

The command refuses to overwrite a frozen snapshot unless `--force` is explicit,
checks an optional `--expected-sha256`, and records the byte count, digest,
retrieval time and license metadata. It does not accept credentials on the
command line; use the provider's normal authenticated environment for private
sources.

For web-only sources, bound the query, dates, item count and cost. An optional provider such as Apify may implement this acquisition when access is available. Record its version, run ID, pagination and exclusions in the same manifest. A dataset hub, local file or public benchmark needs no commercial crawler.

Use the [frozen-split and blinded-audit commands](references/frozen-splits-and-human-audit.md) to generate the leakage receipt and compile actual ratings. For related variants, add `--lineage-col original_id` to `scripts/check_leakage.py`. Repeat it for each additional parent field. Use `--text-col text --label-col gold` for categorical conflict review.
