# Frozen splits and human ratings

Separate gold labels spent on fitting, prompt development, validation, filtering and adjudication. Keep matched access to the original items and record each use. Disclose prior access when an evaluation set is reused. The suite includes a [cost comparison worksheet](../../acl-autoresearch/references/comparison-budgets.md) and [ACL examples on rating units and unscorable outcomes](../../acl-autoresearch/references/resource-and-evaluation-lessons.md).

For an automated evaluator, run the separate [model preference controls](model-judge.md). Label the result as a model judgment. No quality threshold turns machine outputs into human judgments.

For an official release, record its DOI or repository, immutable revision, license or permission basis, and the date of acquisition. Save the original files. For derived splits, archive the deterministic transformation and its arguments alongside the original snapshot. Record any exclusions in the dataset card.

If using the whole collection, [register the split files and evaluation denominator](../../acl-autoresearch/references/population.md) before the pilot. A [worked example](../../acl-autoresearch/references/feature-controls.md) demonstrates how a standard chronological split can still share information across related examples.

The following example checks item IDs, document groups and normalized text across two local splits. Each split accepts CSV, TSV, JSONL, or a JSON record array. The receipt records exact file hashes and split sizes. Exit 1 writes a report of overlapping values. Exit 2 means the input or command could not be processed.

```sh
python scripts/check_leakage.py --split train=data/train.jsonl --split test=data/test.jsonl \
  --source org/corpus --revision v2.1 --license CC-BY-4.0 --license-file data/LICENSE \
  --id-col item_id --group-col document_id --text-col text --output logs/split_snapshot.json
```

Choose the group that captures dependence for the research claim. Review temporal and near-duplicate leakage separately when relevant. The recorded license is the operator’s declaration.

For derived examples, separately check translations, rewrites or generations
against their parents. Add `--lineage-col original_question` and repeat it with
other shared keys such as `--lineage-col author_id` when the claim requires
speaker independence. Use stable identifiers across all splits. Each column
is checked as its own namespace. Build connected groups before splitting if
relationships span columns. A table of common ID strings is insufficient when
distinct exports use different aliases for the same source.

Add `--text-col text --label-col gold` for categorical targets. The audit uses
NFKC, case folding and whitespace collapse for comparison. It reports the
number of groups merging distinct raw strings and any conflicting labels.
`OVERLAP` or `REVIEW` exits 1. Inspect the immutable originals, seek domain
adjudication when needed and preserve excluded counts. Do not use first-row
deduplication for a conflict. Run the revised comparison under a new output
name. The report contains digests, which can still expose short or sensitive
values. Keep them private where needed. Preserve the official result with its
disclosure and add a clean grouped comparison, both denominators and exclusions.

For blind evaluation, prepare one row per source ID and condition, with prompt, reference and output columns. Produce both randomized annotator forms from the same sample. Give each person only their own form and the offline workbench. Keep the key private. Sample size and strata should follow the research question.

```sh
python scripts/human_audit_kit.py sample --input data/outputs.csv --id-col item_id \
  --strata-col language --condition-col method --n 120 --out-dir data/audit_packet
python scripts/human_audit_kit.py compile --key data/audit_packet/blind_key_secret.json \
  --sheet-a private/completed_a.csv --sheet-b private/completed_b.csv \
  --rater-a-id reviewer17 --rater-b-id reviewer29 \
  --out logs/human_audit.json --latex-out tables/human_audit.tex
```

Use a fresh packet or output path for each revision. The compiler checks packet identity, rater slot, original question/reference/output, label vocabulary and completeness. The operator supplies pseudonyms for the people who actually rated the forms. Omitting aliases leaves `executed=false`; a completed fixture demonstrates software behavior only. For single-rater designs, omit sheet B and its alias. The JSON records the source, key and sheet hashes and their paths relative to the receipt directory. Keep the private verification bundle available for authorized local review.

The summaries report the primary rater A’s judgments on the sampled items. The compiler lists disagreements, agreement and Cohen’s kappa separately when both sheets are present. Constant identical ratings yield undefined kappa (`null`). Wilson intervals assume independent items within each condition. Balanced sampling across strata describes the sampled mix. Population-weighted estimates and adjudicated labels require the corresponding analysis.
