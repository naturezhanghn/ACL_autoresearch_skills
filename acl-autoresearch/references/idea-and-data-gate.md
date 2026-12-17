# Idea and Data Preflight Gate

Read before Phase 0 and Phase 1. This gate prevents an attractive but unexecutable idea from consuming GPU time or producing a mechanically complete but scientifically empty paper.

## 1. Normalize the Idea

Write the following in `logs/preflight.md`:

```text
Problem:
Claim:
Why the claim is non-obvious:
Closest work and difference:
Expected contribution type:
Datasets:
Metrics:
Baselines:
Method mechanism:
Minimum decisive experiment:
Compute estimate:
Ethics and release constraints:
```

If any field is undefined, continue reviewing or rewrite the idea. Do not replace missing scientific decisions with extra model components.

## 2. Recent Literature Review

Search at least the two most recent calendar years and the current submission window. Use the ACL Anthology, OpenReview, DBLP, Crossref, Semantic Scholar, arXiv, publisher pages, and the official proceedings of the target venue. Inspect the closest primary source before claiming novelty.

Record each candidate:

```text
id:
title:
authors:
venue/year:
stable URL or DOI:
paper type:
what it already covers:
overlap with current idea:
remaining difference:
claim inspected:
confidence:
```

Reject a novelty claim when the remaining difference is only naming, module stacking, a different dataset name, or an unsupported application.

Use the [Idea Lab report](idea-lab.md) and the current collection thresholds. The default is six distinct full texts, including four from this or the preceding calendar year. A single documented measurement problem can motivate the study. Find the exact source passage, the strongest alternative explanation and an observable result that separates the two accounts. Identify which pattern would be ambiguous even if statistically significant. The [ACL reading index](award-paper-decisions.md) supplies precedents for study design. It cannot replace a search for the closest work on the actual question.

## 3. Idea Review Gate

Evaluate:

| Dimension | Pass condition |
| --- | --- |
| Data acquisition | Public, licensed, scriptable, or bounded collection; no unresolved private dependency |
| Metric clarity | Every headline metric has a formula, gold source, and aggregation rule |
| Method feasibility | Main method and closest baseline can run with available hardware and time |
| Evidence design | At least one experiment can distinguish the proposed mechanism from the closest alternative |
| Contribution | A specific data, method, analysis, theory, or system contribution remains after prior-art subtraction |
| ACL fit | Clear topic area, contribution type, and audience |
| Ethics | PII, human subjects, licensing, and misuse risks are identifiable |

Use `PASS`, `REVISE`, or `BLOCK`. A `REVISE` decision requires a concrete rewrite: narrower problem, different data route, clearer metric, simpler method, stronger baseline, or changed contribution type.

### 3.1 Contribution worthiness gate

Novelty alone is not a reason to run a paper. Before `accept-to-develop`, record:

- `community_decision`: the ACL subcommunity decision that changes if the claim
  is supported or refuted;
- `worthiness`: why that decision matters enough to justify the data, compute,
  and review effort;
- `venue_contract`: the target ACL-family venue and the evidence that venue
  expects for this contribution type;
- `established_belief`: for a null, negative, or measurement headline, the
  specific prior belief, open empirical question or deployed practice the comparison could inform. Record this before observing the result.

A candidate whose support and refutation leave every research or deployment
decision unchanged should be recorded as `silence` and not executed. A null
result on a self-invented proxy task is not a contribution merely because the
pipeline can produce a PDF.

## 4. Dataset Readiness

For empirical studies with row-level labels, [freeze the population](population.md). Recheck the actual split files, declared ancestry, label mapping and exclusions before running a fitted comparison. A Boolean in a matrix cannot establish independence.

Before experiments:

- download or script the data;
- record source URL, version, date, license, and checksum;
- inspect at least 20 raw examples;
- define train/dev/test units and counts;
- check duplicates, leakage, label noise, and class balance;
- identify unavailable features or restricted files;
- create a small end-to-end smoke sample;
- document exclusions and filtering;
- confirm that reported data can be released or reproduced.

Split rigor (ACL data-credibility bar):

- Split by a leakage-safe unit (for example family, document, event, entity,
  template, or thread), not by random item; the same unit never crosses
  train/test.
- Keep every paired variant (base + relevant/irrelevant perturbation, counterfactual,
  attribution swap, appeal) in the SAME split as its base item.
- Prefer gold that is programmatic or extractable from public text structure over fresh
  subjective expert adjudication; bound any expert annotation and report agreement.
- Draw the human-audit subset from dev or a dedicated audit pool, never from test.
- Hold out unseen units for generalization (e.g. >=20% unseen era/entity/template).
- Define a kill-switch: if a label type cannot reach the agreement threshold, drop it or
  shrink the task to a programmatic-gold core instead of forcing subjective labels.

Do not accept "the dataset will be collected later" as an execution plan. If collection is necessary, bound the number of items, annotator hours, recruitment route, and quality target.

## 5. Metric Readiness

For every metric specify:

```text
Name:
Formula:
Gold source:
Range and direction:
Aggregation:
Confidence interval or uncertainty plan:
Human validation:
Failure mode:
```

For new metrics, provide a control that can fail: random baseline, irrelevant perturbation, human correlation, or adversarial construction. A composite score must be reported with all components and cannot hide a degenerate strategy.

## 6. Method and Baseline Readiness

Select resources in the active environment and use the [training protocol](training-and-resources.md) for any fitted arm. Freeze the primary population, exact comparison, protected behavior, margin, matched budget, failure policy and stop rule. Include a usable unmodified comparator and test one factor at a time. A full project needs the approved idea and data receipts even if stand-alone software probes already ran.

List every source of supervision, including information spent on validation, hand inspection and model selection. State how an intact alternative could use the same labels and search budget. If this affects the decision, run the [resource comparison](comparison-budgets.md) and include the remaining differences with the rival prediction.

Define:

- main mechanism and why it changes an observable intermediate result;
- closest strong baseline;
- simple sanity baseline;
- ablation that removes the mechanism;
- at least one stress or failure analysis when it resolves a claim;
- expected runtime and memory;
- implementation dependencies and fallback.

If the method cannot run before paper drafting, change the method or compute plan. Do not write confidence into the paper in place of a runnable experiment.

## 7. Pilot Gate

Run a small real pilot that proves:

- data loader works;
- the proposed evaluation and comparison finish on a pilot sample;
- metrics compute from real outputs;
- outputs and logs persist, including checkpoints for training jobs;
- the intended CPU or accelerator environment supports the workload;
- a control with a known error is detected or a realistic failure case is characterized.

A pilot is not headline evidence. It only establishes execution readiness.

## 8. Gate Output

Create:

```text
logs/preflight.md
logs/literature_evidence.jsonl
logs/pilot.log
idea_optimized.md
```

Only a `PASS` allows the workflow to proceed to paper drafting or large experiments.

When the proposed mechanism is already present in the closest paper, identify a new testable question. Compare against the strongest relevant published approach, including a matched-cost control for multi-call systems. Preserve a replicated null result as a diagnostic finding when it informs the question. Freeze the contribution and prospective comparison before re-examining held-out outcomes.

## Contribution-preservation checklist

Before a prior-art collision changes the paper, check each item:

- [ ] State the strongest new observation that remains after subtracting the closest work.
- [ ] Name the measured comparison that can distinguish it from the strongest simple and published baselines.
- [ ] Check whether the proposed contribution improves a real downstream outcome, a mechanism-level explanation, or only bookkeeping.
- [ ] If the result is only an accounting identity or a null audit, mark the paper as a short diagnostic and do not stretch it to a long paper.
- [ ] If the evidence cannot support the stronger claim, record the missing experiment and route back to the pilot; do not shrink the contribution merely to pass a wording check.
- [ ] Require the final long-paper claim to survive a paragraph-level motivation check and a fresh review of the same PDF.
