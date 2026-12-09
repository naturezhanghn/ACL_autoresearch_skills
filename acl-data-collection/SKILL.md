---
name: acl-data-collection
description: "Build or audit a bounded, reproducible NLP dataset from a versioned public release, a provided local snapshot or an authorized web source. Record rights, provenance, splits, leakage and exclusions for downstream experiments."
---

# ACL Data Collection

Start from the population and the unit that must remain independent across splits. Read the [dataset protocol](references/acl-dataset-protocol.md). Publish counts for the acquired, eligible, excluded and evaluated populations.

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

Use the [frozen-split and blinded-audit commands](references/frozen-splits-and-human-audit.md) to generate the leakage receipt and to sample, distribute and compile a completed audit.
