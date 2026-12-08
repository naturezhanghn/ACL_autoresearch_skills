# Evidence-Gated Review-Score Evolution

Use this reference only when the user explicitly requests an autonomous review
loop, a time-boxed score target, or repeated ACL mock reviews. The loop raises the
paper's evidence level; it does not raise a score by rewriting prose.

## Freeze Before Each Round

Record:

- PDF hash and body/reference/appendix boundaries;
- current review scores and confidence;
- current gates and unresolved findings;
- changed files and result files;
- deadline and stopping condition.

Label role simulation honestly. A single-agent panel is not a set of independent
human reviewers.

## Evidence Priority

| Priority | Evidence | What it resolves |
|---|---|---|
| P0 | Claim, table, appendix, and result consistency | Trust in the reported artifact |
| P0 | Fixed-interface scope in title, abstract, and conclusion | Whether the claim is bounded to what was measured |
| P1 | Matched-coverage single-model confidence baseline | Whether a multi-view policy earns its extra calls |
| P1 | Risk-targeted, two-view, and fixed-constituent baselines | Release selection versus answer aggregation |
| P1 | Complete second-retriever comparison | Whether the effect survives a change of candidate interface |
| P1 | Stratified human semantic audit | Whether an automatic agreement proxy measures the intended behavior |
| P1 | Threshold and budget stability | Whether a dev choice or unequal budget carries the claim |
| P2 | Learned selector or LoRA | Promotion only after lighter baselines show a real gap |

## Gate Necessity Test

For a coverage/selection or selective-answering paper, compare on the same test
items:

1. the full policy;
2. the strongest constituent with a dev-frozen threshold;
3. a matched-coverage version of that constituent;
4. the best two-view subset;
5. a risk-targeted selector at the same all-item risk;
6. a fixed constituent with release-only gating;
7. accuracy-coverage or risk-coverage curves with AURC.

Report release coverage, accuracy or agreement on released items, wrong-returned
risk, utility, calibration, call count, and paired question-ID or item-level
intervals. If the policy ties its strongest constituent, call the contribution
release-set construction.

## Five Review Roles

| Role | Decisive question |
|---|---|
| R1 retrieval/benchmark scope | Does the claim survive a stronger retriever and a bounded corpus? |
| R2 selective prediction/risk | Is the release rule better than matched-confidence, two-view, risk-controlled, and fixed-constituent alternatives? |
| R3 domain validity/distribution | Does the automatic measure capture the intended behavior, and what happens to subgroup diversity? |
| R4 reproducibility/artifact | Are splits, prompts, thresholds, retries, budgets, and model identities auditable? |
| R5 ACL generalist | Is the contribution a result or a bounded evaluation layer, and is it positioned accordingly? |

## Round Order

1. **Offline recomputation**: calibration, matched coverage, slices, paired
   outcomes, cost, and any saved-ledger sensitivity.
2. **Complete comparison**: run every reported model or family for the same
   panel; never combine a partial run with a headline.
3. **Method attempt**: predeclare candidates, thresholds, and cost accounting;
   freeze on dev and read test once.
4. **Re-review**: score only the corrected paper and admissible evidence.

## Human Semantic Audit

When a full audit is infeasible, use a stratified sample of 150-300 items:

- local versus English;
- covered versus uncovered;
- model family;
- correct versus error;
- gold-absent and ambiguous items oversampled.

Use at least two annotators and report agreement or Cohen's kappa. Separate:

- valid paraphrase missed by the automatic matcher;
- genuinely wrong answer;
- valid answer outside the collected set;
- unjudgeable item.

Report false-positive and false-negative directions. A blank protocol template
is acceptable when human work is unavailable; an invented kappa or corrected
score is not.

## Retrieval Robustness

- Run the conditional panel under the second retriever, not only its coverage.
- A second lexical ranker supports a lexical-interface claim; a multilingual
  dense retriever may support a broader retrieval claim.
- If only coverage was rerun, keep the main effects scoped to the original
  interface.
- Do not compare model families with different generation budgets without a
  common-budget sensitivity.

## Score Movement Rule

A score can move only when one of these is true:

- a complete comparison with a paired or cluster interval is added;
- a measurement error or stale table is corrected;
- a claim is narrowed to the evidence;
- a negative result removes an unsupported mechanism claim.

Do not use a score proxy, an automatic accuracy-to-score mapping, or prose-only
changes as evidence of review progress.

Claim tightening alone moves a borderline paper only modestly. A credible
score-level package normally needs one decisive new comparison, one validity
check, and a reproducible audit trail. Add more tables only after the decisive
gap is identified.

## Stop Condition

Stop when the target is reached with no unresolved P0 issue, or when the time or
resource budget expires. If the remaining path needs human labels or an
unavailable endpoint, record the blocker and stop the dependent claim rather than
inventing a result.

## Hard Exclusions

User-excluded models, datasets, endpoints, and prior results remain excluded from
the manuscript, tables, figures, captions, claims, and score rationale. Keep old
results, if needed, only under an internal negative-artifact path; they must not
support a publication claim.

## Record

Write the score trajectory, new evidence, claim changes, and unresolved blockers
to the evidence ledger. The five-role mean is a readiness signal, not a
substitute for a decisive comparison.
