# Evidence-Gated Review-Score Evolution

Use this reference only when the user explicitly requests an autonomous review
loop, a time-boxed score target, or repeated ACL mock reviews. The loop raises
the paper's evidence level; it does not raise a score by rewriting prose.

## Freeze before each round

Record:

- PDF hash and body/reference/appendix boundaries;
- current review scores and confidence;
- current gates and unresolved findings;
- changed files and result files;
- deadline and stopping condition.

Label role simulation honestly. A single-agent panel is not a set of
independent human reviewers.

## Evidence priority

| Priority | Evidence | What it resolves |
| --- | --- | --- |
| P0 | Claim, table, appendix, and result consistency | Trust in the reported artifact |
| P0 | Fixed-interface scope in title, abstract, and conclusion | Whether the claim is bounded to what was measured |
| P1 | Strongest matched baseline and a mechanism-removing ablation | Whether the method earns the claimed gain |
| P1 | Subgroup, language, domain, or length slices | Whether the effect survives a change of population |
| P1 | Human or expert validation of an automatic measure | Whether the proxy measures the intended behavior |
| P1 | Threshold, budget, and seed stability | Whether a dev choice or unequal budget carries the claim |
| P2 | A new learned component or larger model | Promotion only after lighter baselines show a real gap |

## Five review roles

| Role | Decisive question |
| --- | --- |
| R1 soundness | Are the task, split, metric, denominator, and statistical test correct? |
| R2 novelty and positioning | Is the contribution distinct from the closest ACL work, and is the difference checkable? |
| R3 evidence and analysis | Does the decisive experiment isolate the claimed mechanism, and what alternative explanation remains? |
| R4 reproducibility and artifacts | Are data, prompts, seeds, thresholds, model versions, and results auditable? |
| R5 ACL fit and clarity | Is the contribution a method, resource, measurement, analysis, or position that the target ACL audience can use? |

## Round order

1. **Offline recomputation**: verify counts, denominators, calibration, slices,
   paired outcomes, and any saved-ledger sensitivity.
2. **Complete comparison**: run every reported model or family for the same
   panel; never combine a partial run with a headline.
3. **Method attempt**: predeclare candidates, thresholds, and cost accounting;
   freeze on dev and read test once.
4. **Re-review**: score only the corrected paper and admissible evidence.

## Human validation

When annotation quality could change the conclusion, define the sampling frame and choose a sample size appropriate to the needed precision. Report how many annotators actually worked, their instructions, and how disagreement was assessed. For a reference-based matcher, distinguish missed valid answers, genuinely incorrect answers, answers outside the reference set and unjudgeable items.

Report false-positive and false-negative directions. A blank protocol template
is acceptable when human work is unavailable; an invented kappa or corrected
score is not.

## Robustness

- Run the conditional comparison under a second reasonable model, retriever, or
  prompt only when the claim depends on that interface.
- Keep the main effects scoped to the interface actually evaluated.
- Do not compare model families with different generation budgets without a
  common-budget sensitivity.
- Report complete-test and subset results separately.

## Score movement rule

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

## Stop condition

Stop when the target is reached with no unresolved P0 issue, or when the time or
resource budget expires. If the remaining path needs human labels or an
unavailable endpoint, record the blocker and stop the dependent claim rather than
inventing a result.

## Hard exclusions

User-excluded models, datasets, endpoints, and prior results remain excluded from
the manuscript, tables, figures, captions, claims, and score rationale. Keep old
results, if needed, only under an internal negative-artifact path; they must not
support a publication claim.

## Record

Write the score trajectory, new evidence, claim changes, and unresolved blockers
to the evidence ledger. The five-role mean is a readiness signal, not a
substitute for a decisive comparison.
