# ACL Rewrite Playbook

Use this reference when the evidence is settled enough to revise prose. The
rewrite keeps the strongest supported contribution and removes claims that need
evidence the paper does not contain.

## Whole-paper pass before line edits

Lead with the finding the evidence can support. A formal result can state its
conclusion and conditions directly. A controlled failure can lead with the
comparison that reveals it and the behavior that must be protected. No extra
percentage is required for either. Review punctuation and length when they
affect clarity. Resolve a missing baseline, citation mismatch, wrong denominator
or unverified numerical claim before adjusting style.

Start with a one-sentence answer to the paper’s question. Name the comparison, unit and setting that support it. Trace that answer from the abstract to the result, the design that produced it, the figure or table that displays it and the conclusion. A broken link determines which file to edit first.

Within each active section, read every sentence with the preceding and following sentences. A definition fixes a term; a motivation identifies a gap; a method sentence specifies an operation; a result reports an observation; an interpretation states what follows under the measured conditions. Keep transitions that make the inference possible. Move a true sentence when it answers another section’s question. Remove repetitions and unsupported inferences. Preserve useful negative findings, denominators, uncertainty, citation keys and labels.

After a material edit, re-read the claim wherever it appears. For example, if a paired interval spans zero, report the estimate and unresolved direction wherever the comparison is summarized. An equivalence claim requires evidence for an explicit equivalence margin.

## Core Rule

Give each paragraph one job. Across the paper, the reader should be able to reconstruct this argument.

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

Describe each construct precisely enough to implement or reproduce it. Add an equation when it clarifies the operation or a claim depends on it.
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

For a quantitative comparison, identify the conditions, evaluation unit, denominator and metric. State the estimate and, where the design supports inference, its uncertainty. Match the analysis to the sampling unit and pairing. For a census or exact count, give the population and count. For a qualitative result, identify the source cases, selection rule and observed pattern.

Explain what follows from the observation. Mention an alternative explanation when it changes that inference. Preserve distinctions the design actually makes, such as full-pool versus subgroup results or all-item versus answered-item risk.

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

Lead with the condition that most changes how a reader should interpret the main result. Trace it to the study design. For example, a split drawn from one domain bounds a transfer claim, and shared annotators can affect independence. Cover cost, subgroup coverage, safety or release constraints when they matter to this study or the venue requires them.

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
| equivalent | give the estimate and interval; use equivalence only with an explicit margin and a suitable test |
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
- Every headline number has a source and a defined unit or denominator. A comparative claim also names its comparator.
- No paragraph ends with a generic caution or promise.
- Terminology is fixed after first use.
- The prose is direct, specific, and free of reviewer-facing self-defense.
