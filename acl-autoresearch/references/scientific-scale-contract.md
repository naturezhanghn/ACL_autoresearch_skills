# Scientific-scale checks for empirical NLP studies

Check the study before drafting a new paper and at final delivery. The empirical profile applies to claims about method improvements, benchmark quality or diagnostic findings. Long and short describe the local comparison profiles. ACL venue requirements are tracked separately in the submission workflow. Determine novelty, study validity, data suitability and final scientific claims through independent review.

Freeze the matrix in `logs/experiment_matrix.yaml`. The example in `assets/experiment-matrix.example.yaml` shows an illustrative long method study. Replace its names, values and paths with measured project outputs. Relative artifact paths resolve from the idea directory. JSON matrices also work.

The repository-level `gates.yaml` is the single numeric source for body-page,
sample, effect-size, interval, generation-health and review thresholds. The
scripts carry conservative defaults for standalone installation but should use
the checked-in values when run from this collection.

```bash
python scripts/check_experiment_scale.py --spec PROJECT/logs/experiment_matrix.yaml
python scripts/check_scientific_scale.py audit-idea --idea-dir PROJECT --output PROJECT/logs/scientific_scale_gate.json
python scripts/score_acl_rubric.py --auto-audit PROJECT
```

The verified gate returns exit 0 on `PASS` and 3 on `BLOCKED`. A valid matrix checked with `check --spec MATRIX` alone reports `DECLARED_ONLY` with exit 3. To verify a matrix outside the default location use `check --spec MATRIX --verify-dir PROJECT`. The rubric scores verified projects only. Its four local dimensions use a 36-point ceiling on a 40-point scale. The score describes evidence coverage and carries no calibrated acceptance probability.

`check_experiment_scale.py` is the early planning view: it reports missing
dataset breadth, downstream closure, subsampling justification, modern-model
coverage and nontrivial baselines as warnings. Pass `--strict` at the writing
handoff to promote those warnings to errors. The evidence-bound
`check_scientific_scale.py` remains the blocking gate.

## Evidence formats

For eligible row-level tasks, the [population check](population.md) reopens the actual splits and compares registered counts, groups and labels with the scoring population. Declared-only projects without this registration require an independent check of the original data.

Use [result replay](result-replay.md) for an executable example and the exact schema for exact labels, macro-F1 and corpus BLEU. Preserve labels, split and run identity, predictions for every arm and a parent cluster for each item. File identity alone cannot establish the reported score. A full empirical handoff needs numerical links into the compiled body. Unsupported measures need a documented independent reconstruction. The warnings `SCORES_ONLY` and `UNVERIFIED` indicate incomplete numeric verification even when the structural profile passes.

For a fitted study, follow [training and resources](training-and-resources.md). If `logs/training_plan.json` exists, link it via `training_evidence.frozen` with its measured `training_evidence.ledger`. Present each replicate as a distinct integer seed. The registered recipe, full comparison, pilot, reload, observed costs and exact output file are checked together. See the diagnostic route below for paired training. Inspect the decision criterion even when the evidence check passes.

- Every dataset names a CSV or JSONL `evidence_path` with one retained row per evaluated unit. Include `dataset` matching the matrix dataset name and a stable `id`, or configure `id_column`. Multiple dataset rows may share the same file. Repeated IDs within a dataset fail. Give related splits the same `benchmark_id` when evaluating the diversity condition. `split_total`, the leakage-check declaration, benchmark identities, and model tier are supplied by the investigator. Use the data collection protocol to independently review those inputs.
- Each generation model names the full-run JSONL `health_evidence_path`. Each record contains `model`, `dataset`, `id`, `output` and Boolean `truncated`, `parse_failed`, `http_filtered`. Use the same unit IDs and types as the dataset evidence. The checker checks the full set of unit IDs, empty outputs, and aggregate failure rates for each model across the declared comparison population. Aggregate repeats per independent evaluation unit before using this profile. For models evaluated on different populations, evaluate the shared comparison separately.
- Method studies name the final evaluator JSON via `proposed_method.score_evidence_path`. It contains `metric`, Boolean `higher_is_better`, `evaluated_n_by_dataset` mapping each dataset name to the evaluated count, and `scores` mapping each method/baseline name to its score. The checker compares matrix values to the saved evaluator output and computes gain against the strongest simple comparator in the declared direction. A zero comparator makes relative gain undefined. `upward_pivot_applied` cannot override a measured loss. For diagnostic or benchmark studies without a method comparison, provide `primary_result` with `metric`, numeric `value`, and `evidence_path` to an evaluator JSON with matching metric, value and population counts.
- When reporting domain interval counts, provide `statistics.interval_evidence_path`. Its JSON contains the measured `metric`, `cluster_unit`, and `intervals`, an object mapping each domain to its pair of ordered 95% confidence limits for the effect. Intervals including either zero endpoint count as crossing zero. Use cluster-aware statistics for dependent observations.
- A completed human audit requires `receipt_path` to its compiled JSON with `n_items`, `by_condition` counts and label `categories`. The checker verifies the declared sample size against the total labeled items. If `double_blind_kappa` is claimed, the receipt must report `double_rated: true`, two distinct operator-supplied rater aliases and the same finite Cohen's kappa. Keep private audit source, key and sheets available in the verification project so the checker can verify their hashes and use the companion annotation compiler to reconstruct the reported counts and agreement. Re-run the gate after source changes. Starter keys or blank labeling sheets cannot satisfy this requirement.

## Focused diagnostic studies

Use `diagnostic_analysis` with a `diagnostic_design` for a controlled exact-label contrast limited to named systems. This explicitly narrows the scope. Record one primary condition, its protective control, different predictions from two accounts, a fixed comparator, a sensitivity comparison for a long paper, fixed factors and an inconclusive outcome. Test and report both sides in every dataset. This profile allows a single family and a single real or constructed population. It returns a scope statement without an empirical rubric score. The common checks on evidence, health, exclusions, independent units and full condition coverage still apply. No universal repair or new method ranking follows. See [worked precedents](award-paper-decisions.md).

## Local thresholds for broad empirical studies

Long studies use two independent benchmarks or paired closed-pool and open-domain settings, a natural or mixed split, at least three model families, and at least one identified pretrained model. A retrieval pipeline needs two downstream reader families. The full-split target is 90% coverage or 2,000 items per dataset. Document an actual compute cap when evaluating a smaller sample. Local long method claims require 2% relative gain over the best simple baseline and fewer than half of the domain-level intervals crossing zero. A mature short diagnostic study can report a scientifically informative null result. This empirical scale check only covers the evidence specified above. Independent review should inspect the scorer, provenance, confounds and relationship between results and claims.

## Running an inference batch

```python
from pathlib import Path
from experiment_runner import ParallelCachedRunner

runner = ParallelCachedRunner(Path("logs/requests.sqlite"), max_workers=8,
                              cache_namespace="model-r2-prompt-v3-decoder-v1-parser-v2")
report = runner.run_batch(items, infer_one, pilot_n=32)
if report["status"] != "COMPLETED":
    raise RuntimeError(report.get("final_health", report["pilot_health"]))
```

Put per-request decoding parameters, seed and inputs in each item. Change the persistent namespace when the model, prompt, parser or preprocessing changes. Without a namespace, reuse is scoped to the same runner and worker function. Healthy duplicate requests in one runner share a result. Separate active processes can both execute an uncached request. The cache keeps successfully completed responses and allows failed outputs to be retried. The final health check reports failures occurring after a clean pilot. `check-pilot --input pilot.jsonl` reports a failing pilot with exit 4. The Python batch API returns a status and preserves input order.

## Formal results and primary qualitative studies

Choose the track in the preflight, based on the contribution. For `formal` or `qualitative` supply `paper_type`, `contribution_track`, `research_question`, `scope`, `validity_criterion` and an `evidence` object in the same matrix. Each role has a project-relative `path` and a substantive `finding`. Formal roles are `statement`, `derivation` and `verification`. Qualitative roles are `sampling`, `observations` and `analysis`. The checker binds those artifacts to the handoff by digest. Reviewers assess proof validity or qualitative design and interpretation. An empirical method claim still needs the empirical comparisons above. The empirical rubric produces no numerical score for these other tracks.

Read a flat or nested release count manifest with `python scripts/check_scientific_scale.py inspect-splits --manifest PROJECT/data/splits.json`. It reports the source digest and original counts, including eligible, official validation and nested language splits. Use item-level records to establish the population actually evaluated. For a long method comparison include a measured closest published or strong nontrivial comparator as well as the simple comparator.
