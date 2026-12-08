# ACL Rewrite Playbook

Use this reference when the evidence is settled enough to revise prose. The
rewrite keeps the strongest supported contribution and removes claims that need
evidence the paper does not contain.

## Core Rule

Every paragraph should carry one scientific message:

```text
problem -> operational choice -> comparison -> result -> supported implication
```

Do not spend the rewrite defending the paper against imagined reviewers. Remove
empty caveats, repeated scope reminders, and promises of future work that do not
change the interpretation.

## Abstract

Use four moves:

1. the problem and object;
2. the fixed interface, data, or evaluation scope;
3. the strongest supported result, with its comparison and denominator;
4. the contribution boundary and any material cost.

For a protocol or measurement contribution, lead with what is measured and why
it matters. Keep a small or model-dependent gain as a bounded result rather than
inflating it into uniform superiority.

## Introduction

- Start with a concrete failure, tension, or missing capability, not generic
  field importance.
- Credit the closest prior work before naming the gap.
- Make each contribution map to a specific experiment, table, or analysis.
- State the strongest claim the evidence supports and the scope in which it was
  measured.
- Keep related-work summary short; the full comparison belongs later.

## Method

Write one operational sentence and, when useful, one equation per construct.
For each symbol, state whether it is observed, fitted, selected, or assumed.

- Align terminology with the actual action space.
- State dependence and independence assumptions exactly.
- Keep empirical cost, repair, or coverage observations out of the formal method
  definition unless they enter the decision rule.
- Remove recap sentences when the method is over its word budget.
- Never let a component receive credit that only a baseline or post-hoc
  threshold provides.

## Experiments And Results

Use headings that state a testable question or a result.

For each result paragraph:

1. name the comparison and complete denominator;
2. give the point estimate and paired or cluster interval;
3. state the interpretation;
4. state the strongest alternative explanation or boundary.

Keep separate:

- full-pool and subgroup results;
- release coverage and answer accuracy;
- all-item risk and answered-item risk;
- candidate-retriever shift and external-domain transfer;
- deployable policies and diagnostic manipulations.

If the strongest baseline has better coverage, report the trade-off rather than
changing the comparison.

## Conclusion

Repeat only settled evidence:

- the fixed interface or protocol;
- the complete evaluation scope;
- the main empirical pattern;
- the strongest comparator;
- the material cost or unresolved validation.

Do not add a future-facing sentence that sounds like a demonstrated method.

## Limitations

Cover, in this order:

1. dependence and guarantee assumptions;
2. subgroup risk and coverage cost;
3. model, retriever, or program dependence;
4. extra-call or data cost;
5. dataset and split scope;
6. safety, ethics, or release constraints.

State a limitation when it changes interpretation or is required by the venue.
Do not append a limitation merely to dilute a supported result.

## Claim Calibration

- `significant` only with a stated test or interval;
- `improves` only under a defined matched comparison;
- `uniform` only when every reported model or subset agrees;
- `independent` only when the sampling or statistical assumption holds;
- `guarantees` only for the stated target and assumptions;
- `evaluation layer` or `diagnostic protocol` when annotations or interfaces are
  inherited rather than newly validated.

Common claim repairs:

| Overbroad wording | Evidence-bounded wording |
|---|---|
| causal role | matched diagnostic evidence under the stated interface |
| explains the result | is associated with the result under this measurement |
| benchmark | evaluation layer, when annotations are inherited |
| validated answer distribution | collected clusters under a stated matcher |
| aggregation improves answers | the gate selects a release set; constituent accuracy is comparable |
| equivalent | no statistically significant difference was detected |
| raises accuracy | on naturally covered prompts; reserve `raises` for a matched intervention |

Keep a real technical term when it names an actual property. Repair the claim,
not a word that is already accurate.

## Page-Budget Tactics

When the body is at the page limit:

1. replace, do not add;
2. move detailed tables or repeated analyses to the appendix while keeping one
   headline number in the body;
3. delete recap sentences before deleting evidence;
4. compress model-by-model lists to the pattern and the exceptions;
5. verify page boundaries after every meaningful rewrite.

## Final Read

- The abstract, introduction, results, and conclusion state the same claims with
  the same strength.
- Every headline number has a comparison, denominator, and evidence file.
- No paragraph ends with a generic caution or promise.
- Terminology is fixed after first use.
- The prose is direct, specific, and free of reviewer-facing self-defense.
