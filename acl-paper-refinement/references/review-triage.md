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

Examples:

- "The repair counts are inconsistent." → compare repair calls, gate candidates,
  by-type sums, and `results.jsonl` row counts.
- "The harm metric is undefined for GPT." → recompute pot1/pot2 harms; check the
  union definition.
- "The token-cap exclusion is 920 rows." → recompute cap hits per condition from
  per-row `max_tokens` and `finish_reason`.
- "The requested baseline is missing." → search the code for an equivalent
  selector before building a duplicate.

## Step 2: Classify

| Class | Evidence test | Action |
|---|---|---|
| Confirmed defect | Reproducible mismatch against the ledger | Fix the artifact; re-run the affected metric |
| Real limitation | True, but needs new data/API/human work | Scope it explicitly; add a sensitivity if cheap |
| Misreading | Claim contradicted by the artifact | Rebut with the exact check; keep the claim |
| Framing issue | Evidence supports a narrower claim | Rewrite the claim, not the result |

## Step 3: Map to score-change conditions

Reviewers often state what would raise their score. Turn each into a checklist:

- +soundness: official train/test, hierarchical/subgroup calibration, corrected
  statistics.
- +excitement: a stronger mechanism, a new dataset, a clear repair net gain.
- +reproducibility: public artifact, immutable model revisions, retry
  disclosure.
- +framing: lead with the protocol/measurement, not an unsupported uniform gain.

## Step 4: Prefer the cheapest decisive check

Order by cost:

1. read the ledger/JSON/log;
2. recompute a metric from saved rows on the same folds/seed;
3. add a subgroup/cost/selective-risk sensitivity;
4. new API/GPU/data run.

## Step 5: Do not build a duplicate baseline

Before implementing a "missing" baseline, search for algebraic identities:

- max-action-head + CRC may equal the no-repair ablation;
- random-abstention + CRC may already be in the metrics JSON;
- a "single-model confidence selector" may sit in an appendix table.

If the baseline already exists under another name, **expose and rename it**
rather than adding a duplicate row.

## Step 6: Rebuttal discipline

For a misreading, cite the exact artifact:

- file path + row count;
- metric definition;
- recomputed value;
- why the reviewer's interpretation differs.

Do not change a correct result to satisfy an incorrect objection.

## Worked examples from FinDecouple

- A formula wording bug ("three binary signals all pairwise disagree") was a
  **confirmed defect in prose**, not in the implementation. Fix the sentence;
  do not re-run the acceptance rule.
- GPT repair 605 vs 504 was a **stale-candidate** defect. Re-generate repair on
  the final initial outputs; then calls = gate = by-type sum = 504.
- The `cap_excluded` 920-row artifact was a **per-row cap bug**. Use per-row
  `max_tokens` + `finish_reason`; the GPT N returns to 2,637.
- The "missing CIC/COIN-style continuous-score baseline" was already the
  **no-repair selector**. Rename it "max head + CRC" and report 86.2/17.5.
