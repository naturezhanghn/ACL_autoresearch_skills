# Frozen splits and human ratings

For an official release, record its DOI or repository, immutable revision, license or permission basis, and the date of acquisition. Save the original files. For derived splits, archive the deterministic transformation and its arguments alongside the original snapshot. Record any exclusions in the dataset card.

The following example checks item IDs, document groups and normalized text across two local splits. Each split accepts CSV, TSV, JSONL, or a JSON record array. The receipt records exact file hashes and split sizes. Exit 1 writes a report of overlapping values. Exit 2 means the input or command could not be processed.

```sh
python scripts/check_leakage.py --split train=data/train.jsonl --split test=data/test.jsonl \
  --source org/corpus --revision v2.1 --license CC-BY-4.0 --license-file data/LICENSE \
  --id-col item_id --group-col document_id --text-col text --output logs/split_snapshot.json
```

Choose the group that captures dependence for the research claim. Review temporal and near-duplicate leakage separately when relevant. The recorded license is the operator’s declaration.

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
