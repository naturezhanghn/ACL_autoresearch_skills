# Review Triage

## Goal

Convert a review packet into a small set of evidence-backed actions. Do not
adopt every suggestion; do not dismiss a real defect because the reviewer's
wording is imprecise.

When a review loop or score target is requested, use
[review-score-evolution.md](review-score-evolution.md) for score movement rules
and [evidence-ledger.md](evidence-ledger.md) for claim provenance.

## Step 1: Extract testable claims

For each major concern, write one sentence of the form:

> "The reviewer says X; the artifact should show Y; I can check Z."

Generic examples:

- "The reported count is inconsistent." -> compare the table, the result JSON,
  the split manifest, and the row count in the saved predictions.
- "The metric is undefined for one baseline." -> locate the metric definition,
  the evaluation script, and the denominator for that condition.
- "Rows were silently excluded." -> recompute the inclusion rule and its count
  from the raw result file.
- "The requested baseline is missing." -> search the code and saved runs for an
  equivalent baseline before building a duplicate.

## Step 2: Classify

| Class | Evidence test | Action |
| --- | --- | --- |
| Confirmed defect | Reproducible mismatch against the ledger | Fix the artifact; rerun the affected metric |
| Real limitation | True, but needs new data, API, human work, or compute | Scope it explicitly; add a sensitivity if cheap |
| Misreading | Claim contradicted by the artifact | Rebut with the exact check; keep the claim |
| Framing issue | Evidence supports a narrower claim | Rewrite the claim, not the result |

## Step 3: Map to score-change conditions

Reviewers often state what would raise their score. Turn each into a checklist:

- soundness: correct split, metric, denominator, and statistical test;
- excitement: a stronger mechanism, a new object, or a decisive comparison;
- reproducibility: public artifact, pinned versions, retry disclosure;
- framing: a contribution stated at the strength the evidence supports.

## Step 4: Prefer the cheapest decisive check

Order by cost:

1. read the ledger, JSON, or log;
2. recompute a metric from saved rows on the same folds and seed;
3. add a subgroup, cost, or sensitivity analysis;
4. run a new API, GPU, or human evaluation.

## Step 5: Do not build a duplicate baseline

Before implementing a "missing" baseline, search for algebraic identities and
saved variants:

- is the requested baseline an existing ablation under another name?
- is it already in a saved run that was not promoted to the table?
- is a simpler baseline a special case of the proposed method?

If the baseline already exists, expose and rename it rather than adding a
duplicate row.

## Step 6: Rebuttal discipline

For a misreading, cite the exact artifact:

- file path and row count;
- metric definition;
- recomputed value;
- why the reviewer's interpretation differs.

Do not change a correct result to satisfy an incorrect objection.

## Step 7: Record the decision

For every concern record: reviewer concern, evidence checked, classification,
action, owner, and status (`fixed`, `scoped`, `rejected`, `blocked`). The final
revision report must account for every substantive concern.
