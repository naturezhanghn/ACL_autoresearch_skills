# Experiment-To-Claim Alignment

For a matched claim, compare the declared [arm budgets](../../acl-autoresearch/references/comparison-budgets.md) with actual data access and job histories. Can a simple baseline use the same validation labels for training? Does a cost ranking survive first use, including data scoring and failed runs? See the [primary ACL examples](../../acl-autoresearch/references/resource-and-evaluation-lessons.md). Narrow conclusions when the relevant controls are absent.

Use this reference before changing a method, adding a baseline, or scheduling a
new run. The goal is to decide which experiment supports which sentence and what
the cheapest decisive check is.

## Required Table

Create this table from the saved artifacts before editing the manuscript:

| Experiment | Method variable or claim | Result location | Status | Action |
|---|---|---|---|---|

Use one status:

- `aligned`: the result and the claim use the same variable, denominator, and
  evaluation unit;
- `partial`: the result exists, but the comparison, scope, or uncertainty is
  incomplete;
- `missing`: no run or no saved artifact;
- `blocked`: an endpoint, human input, or resource is unavailable.

## Four Questions Per Experiment

Start from the original prediction and label files. Use [result replay](../../acl-autoresearch/references/result-replay.md)
for supported metrics. Check the registered run, population, independent unit,
comparator, sign, unit conversion and rounding in that order. A spreadsheet
or an old review agreeing with the prose can still reflect the same upstream
mistake. When a split changes, rerun all affected arms and restore comparable
budgets before regenerating the summary, macros, figures, prose and PDF.
Request fresh review of the revised artifact.

1. Does it test the claimed mechanism or only a correlate?
2. For a paired comparison, are item IDs, folds and measurement protocols matched? For independent groups, what is the sampling unit and estimand?
3. Can it be recomputed offline from saved ledgers?
4. Does it change the headline or only a secondary interpretation?

## P0 / P1 / P2 Staging

### P0: Zero-Cost Integrity

- terminology and action-space mapping;
- stale numbers, tables, or captions;
- scope and denominator consistency;
- independence and dependence assumptions;
- missing disclosures and explicit blocked experiments;
- abstract, introduction, results, and conclusion claim alignment.

### P1: Offline Recomputation

- matched-budget or matched-information baselines;
- threshold and calibration checks when the method uses a decision rule;
- subgroup, language, or source slices;
- cost frontiers and common-budget sensitivity;
- gate-selection stability across dev resamples;
- existing retriever, prompt, or candidate-budget sensitivities when applicable;
- faithful recomputation on the same folds and seed.

### P2: New Runs

- a complete second model, retriever, or prompt family when the claim depends on
  that interface;
- a missing model in a matched manipulation;
- a new external verifier or dataset;
- a human semantic audit;
- a learned selector or LoRA branch.

Run P2 only after P1 shows that the missing evidence can change the claim. Do
not start a larger model or new dataset to repair a weak decision target.

## Diagnostic Patterns

### Concentration

When a full-pool average is diluted, define the subset where the mechanism should
act and report:

- the subset construction rule and sample size;
- item-level wins and losses;
- an exact paired test;
- a group-macro or cluster-level interval.

If the item-level result is significant but the cluster interval crosses zero,
report both.

### Cost

Do not report coverage without the extra calls required to achieve it:

- mean calls per policy;
- coverage per call;
- token or latency cost;
- break-even penalty:

```text
(coverage_full - coverage_baseline) /
(calls_full - calls_baseline)
```

If the ordering reverses at a plausible per-call cost, state the crossover.

### Selective Risk

Keep these quantities separate:

- wrong-returned risk over all items;
- risk among answered items;
- release coverage;
- the strongest matched-coverage constituent;
- fixed-constituent accuracy with gate-only release.

### Hierarchical Calibration

- `max-source`: one threshold; the worst source must meet the target risk.
- `per-source Bonferroni`: one threshold per source; usually very conservative.
- Keep the global protocol as primary unless the hierarchical variant is the
  paper's stated contribution; report its coverage cost.

## Decision Table

| Finding | Method change? | New run? | Action |
|---|---|---|---|
| Subset win, full-pool flat | No | No | Reframe as targeted benefit and add the subset protocol |
| Cost worse than the baseline | No | No | Report the cost and narrow the utility claim |
| Subgroup violation | Optional max-source variant | No | Add a sensitivity; keep the global result primary |
| Two conditions share a checkpoint or source | Wording; optional cross-family check | Only for a cross-family claim | State dependence; schedule the run if the claim requires it |
| No official train split | No | Yes, or narrow scope | Reframe as a held-out calibration study or run train/test |
| Missing external verifier | No | Yes, or narrow scope | Drop the broad claim or schedule P2 |
| A learned component ties its simpler constituent | No | No | Report the simpler component and narrow the claim |

## Fidelity Check Before A New Baseline

1. Rebuild the existing feature matrix and folds from the saved pipeline.
2. Recompute a published metric with the project's own scorer.
3. Require a near-zero delta. For exact arithmetic use a strict tolerance; for
   model-backed scores explain any sampling or endpoint difference.
4. Only then add the new selector or sensitivity.

If fidelity fails, fix the data or scoring path before interpreting the new
baseline.

## Record Format

For every new or recomputed result, save:

- model/provider/version or dated endpoint;
- split and exact item count;
- item IDs or a stable item-level file;
- prompt/candidate/threshold/config hashes;
- parse, retry, truncation, and length failures;
- call, token, latency, and GPU accounting where relevant;
- result JSON and item-level CSV;
- a short decision note: `adopt`, `scope`, `reject`, or `blocked`.

Link the record to the manuscript claim in the evidence ledger.
