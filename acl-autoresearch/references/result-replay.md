# Reproduce a paper number from frozen outputs

A hash can establish which file was read. To establish the result, join each prediction to its evaluation unit, run the scoring rule again and compare the number, estimator, population and display to the manuscript. Separately review whether the original predictions, clusters and labels are trustworthy.

## Run the small offline example

From the installed `acl-autoresearch` directory, with Python, NumPy and PyYAML, use a **fresh** temporary directory. All eight responses in this example are simulated. The example cannot establish any paper result.

```bash
DEMO="$(mktemp -d)"
mkdir "$DEMO/logs"
cp assets/replay-demo/*.jsonl "$DEMO/"
cp assets/replay-demo/terms.md "$DEMO/"
cp assets/replay-demo/population.json "$DEMO/logs/"
python scripts/verify_population.py --root "$DEMO" --freeze
cp assets/replay-demo/experiment_matrix.yaml "$DEMO/logs/"
cp assets/paper-claim-map.example.yaml "$DEMO/logs/claim_map.yaml"
python scripts/replay_results.py --root "$DEMO" \
  --spec "$DEMO/logs/experiment_matrix.yaml" --export "$DEMO/results"
python scripts/check_scientific_scale.py audit-idea --idea-dir "$DEMO" \
  --output "$DEMO/logs/scientific_scale_gate.json"
python scripts/check_claim_map.py check --root "$DEMO" \
  --spec "$DEMO/logs/claim_map.yaml" --strict
```

The [label rows](../assets/replay-demo/labels.jsonl) form four pairs of prompts. The [prediction rows](../assets/replay-demo/predictions.jsonl) contain three output columns. All three score 50% overall. The signed changes versus the reference are +75.0 percentage points on the focal condition and −75.0 on the protected one. The [matrix](../assets/replay-demo/experiment_matrix.yaml) and [claim map](../assets/paper-claim-map.example.yaml) carry the same split, run and contrast. Inspect the paired counts, too. The labels here confound condition and class, so the exercise demonstrates a response preference. It cannot identify better understanding.

On a second copy, change one prediction after export and run the audit again. It should block the stale scores. Reversing the sign or replacing `pp` with `%` in the claim should also block a strict check. Do not reuse a failed snapshot to select a more favorable contrast.

Run the population step with the sibling `acl-data-collection` skill installed. To run only the scorer in a standalone installation, omit the two population lines. The [population protocol](population.md) explains how to bind the split and the scoring unit to an actual study.

## Register the comparison

For your own project, save the pre-outcome protocol separately from the completed matrix. Identify which corpus, subgroup, setting and comparator define the main claim. Freeze data release, split, deduplication, template, checkpoint, decoder, parser, failure handling, status of the test set, training seeds and interval method. Check that a primary outcome is a useful measure for the intended application. Keep raw, restricted files in the verification workspace.

- **Labels.** Use CSV or JSONL at each dataset's `evidence_path` with `dataset`, `id`, `split`, `gold` and the declared cluster column. Choose a stable parent such as an original question, document or conversation. Include the source file's SHA-256 as `evidence_sha256`. The bytes, including line endings, matter. CSV fields are strings. In JSON, integer 0, string "0" and Boolean false are distinct. Boolean labels are rejected. Keep one row per evaluated item and one record of the full pre-exclusion denominator. Use `id_column` and `gold_field` if necessary.
- **Predictions.** Each evaluated model points to a `health_evidence_path` in JSONL. Each row needs `model`, `dataset`, `id`, `split`, `run_id`, `output` and Boolean `truncated`, `parse_failed` and `http_filtered`. Link each arm to a distinct output column or to a named model and column via `predictions`. Use separate model rows for arms that fail independently. Shared flags on a wide row apply to every selected field. Retain failed examples and their reasons. Check per-condition rates as well as the overall health threshold.
- **Matrix.** Set `result_replay.kind`, `unit`, `cluster_field`, `comparator`, `split`, `run_id` and `predictions`. Include all scored comparators. When a separate output file contains each arm, use entries such as `changed: {model: model-under-test, field: output}`. Each arm must cover the same IDs. The evaluator reads data only. An arbitrary project script is never executed by this adapter.
- **Metrics.** For accuracy choose `exact_label` with `fraction` or `percent`. Exact answers require type and value agreement. Failed rows are rejected unless `failure_policy: count_wrong` was explicitly chosen. For `macro_f1` provide a fixed `labels` list including classes absent in some resamples. A missing class with zero denominator contributes zero. For `sacrebleu` use `metric: BLEU`, `unit: decimal`, one reference, complete outputs, `tokenizer` of `13a`, `intl` or `none` and the complete installed `signature`. The adapter uses mixed case, exponential smoothing and no effective order. Neither corpus estimator supports incomplete responses, multiple replicates or averaging single-row metrics.
- **Uncertainty.** The default replay uses 2,000 paired cluster-bootstrap draws with seed 2027 and percentile 95% endpoints. Every selected cluster contributes its complete set of examples, retaining item weighting. For macro-F1 or BLEU the estimator is recomputed on the resampled corpus. For exact-label outcomes inspect gains, losses and ties. With fixed matched seeds these counts refer to the direction of the seed-averaged item difference. The intervals exclude training, prompt-selection and label uncertainty. Very few clusters or many contrasts need separate justification. Use a [direct interaction analysis](../../acl-paper-figures/references/cluster-inference-and-macros.md) before claiming that two effects differ.

## Could output failures change the interpretation?

For exact-label scores use this after exporting the canonical files. Keep the original parser, all attempted items and the declared failure policy. Use a separate record for each prompt variant when their errors occur independently.

```bash
python scripts/failure_sensitivity.py --root "$PROJECT" \
  --spec "$PROJECT/logs/experiment_matrix.json"
```

The script verifies the replay and tabulates each dataset and registered condition. Flag totals may overlap. A failed decision contributes at most once. `both_valid` describes coverage only. With repeated seeds the denominator counts actual scored decisions across fits, without treating them as independent examples for inference.

For `count_wrong` let the observed difference in number correct be `d`, with `a` failed treatment and `b` failed control decisions among `n` per arm. Operational accuracy still changes by `d/n`. If those failed decisions had unknown latent answers, the smallest and largest possible changes are `(d−b)/n` and `(d+a)/n`. These are logical bounds, not confidence intervals. The script always reports fractions. The bounds can cross zero even if failures concentrate in one condition and the overall score looks stable.

In a 400-item example with 64 versus 67 correct, 43 and 258 failures respectively, the observed change is −0.75 percentage points. The hypothetical range is −65.25 to +10.00 points. Report the format failures and withhold a conclusion about the underlying ability. Never waive a failed health check or replace the prespecified score. If needed, freeze a new, format-matched comparison and calibrate the parser on independent development items before measuring it.

## From predictions to a checked matrix

After verification, use the writing skill's [result brief](../../acl-paper-writing/references/verified-results.md) to export checked sentences with signed changes, interval endpoints and links to the unrounded score fields.

1. Make a working specification from the closest profile. Give the proposed method and each measured comparator a numeric score field so the arms are included. Keep any provisional values out of the final evidence. Require actual inputs for every arm. Check relative paths and the [scale profile](scientific-scale-contract.md).
2. Point the output paths at the intended new directory relative to the project. For instance use `results/r1/scores.json` and `results/r1/intervals.json`. Run the following, substituting the actual matrix extension. For a managed [option-order study](training-and-resources.md), `mapping_report.py` builds these files and the completed matrix directly.

```bash
python scripts/replay_results.py --root "$PROJECT" \
  --spec "$PROJECT/logs/experiment_matrix.yaml" --export "$PROJECT/results/r1"
```

3. Transfer the unrounded `scores` values to `proposed_method.primary_score` and each `baselines[].score`. Use the actual `total_domains_or_corpora` and the count of domain intervals with `low <= 0 <= high` for `block_or_domain_ci_crosses_zero_count`. Preserve all outputs including `paired.json`. If more than one dataset is included, the pooled score weights items, not datasets equally. The primary research outcome can be a prespecified subgroup. Keep it separate from a pooled diagnostic.
4. Run the scientific audit again. It reads the original rows, reconstructs scores and intervals, checks exact metadata and records their digests. Use new result directories when a correction is required. Archive the old versions, include the reason and refresh all affected evidence.

```bash
python scripts/check_scientific_scale.py audit-idea --idea-dir "$PROJECT" \
  --output "$PROJECT/logs/scientific_scale_gate.json"
```

For a narrowly scoped categorical finding set `contribution_track: diagnostic_analysis` and provide `diagnostic_design` as in the demo. It requires different predictions for the focal and rival explanations, a distinct measured control condition, a named-system boundary, and the original comparison. A long diagnostic also requires a different measured `sensitivity_comparator`. Include both conditions within every dataset. This route does not support a claim of general method superiority.

For paired training, follow [the budget and trainer guide](training-and-resources.md). Record one model row per seed. Each prediction row carries the integer seed, the same input across arms, one output column per system and one row for each item. Preserve the frozen comparator. Bind `training_evidence` to the actual plan and ledger. `seed_scores` in the diagnostic separates variation across fits from item sampling.

## Link a number to its sentence

Use one active `logs/claim_map.yaml`, `.yml` or `.json`. Use short verbatim spans from one body page. Include signs and units, with one evidence item per displayed rate or decimal **in reading order**. Set the path, kind, metric, run ID, split, method, and `display.unit` with `display.decimals`. Use `decimal`, `percent` or `percentage_points`. Round once from the full saved value, with decimal ties rounded away from zero. The change from 0.8000 to 0.8125 is +1.25 percentage points. A relative gain uses a different denominator.

| Number | Path within the artifact | Additional fields |
|---|---|---|
| Absolute candidate or baseline | `scores.NAME` in scores | For a baseline also give `comparator` |
| Signed change | `deltas.NAME` in scores | Give `comparator`. Use percentage points for a rate change |
| Lower and upper bounds for a condition | `paired.low` and `paired.high` in scores | Give `dataset`, `condition` and `comparator` on each entry |
| Dataset interval endpoints | `intervals.DATASET.low` and `intervals.DATASET.high` in intervals | Give the primary `comparator` |
| Confidence level | `confidence` in intervals, or in a scoped score record | Use `percent` and include the scoped comparator where applicable |

For a condition-specific value, name both the dataset and condition. In a bounded diagnostic include the signed primary difference on the focal and protected conditions for each dataset. For training include the difference against the intact registered reference on each primary condition. A table-only entry cannot stand in for the main result in prose. Keep figures, tables, macros, captions and the abstract synchronized. Run `python scripts/check_claim_map.py check --root "$PROJECT" --spec "$PROJECT/logs/claim_map.yaml" --strict`. The final handoff checks body text on the rendered pages. Independently read the PDF for swapped group names, denominators, unlabeled integers, duplicated numbers, causal language and untied table entries. A matching number alone cannot validate an interpretation.

## Evidence statuses

- `REPLAYED` means the supported scorer reproduced the supplied outputs under the declared protocol. Verify the data, code and chain from inputs to predictions separately.
- `SCORES_ONLY` means a legacy accuracy fraction could be reconstructed. `UNVERIFIED` covers other incomplete or unsupported cases. A legacy check cannot verify the run, original population and interval. Prefer migrating supported metrics to explicit replay.
- For a genuinely different estimator, obtain an independent, reproducible reconstruction. Keep `reviews/numeric_recheck.json` with `verdict: CONSISTENT`, `reviewer`, `run_id`, `procedure`, a project-relative nonempty `report` and its `report_sha256`. Bind the current `matrix_sha256`, the `evidence_sha256` mapping from the gate and `claim_map_sha256`. Document the original inputs, exact estimator, competing numbers, limitations and reconciliation. This path records external verification. It cannot establish reviewer independence by itself. If no check is available, leave the empirical delivery open.
