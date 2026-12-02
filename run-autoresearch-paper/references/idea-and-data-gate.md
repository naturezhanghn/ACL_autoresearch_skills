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

Search at least the two most recent calendar years and the current submission window. Use official proceedings, ACL Anthology, OpenReview, PMLR, CVF, ACM, IEEE, DBLP, Crossref, arXiv, or project pages. Inspect the closest primary source before claiming novelty.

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

## 4. Dataset Readiness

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

- Split by a leakage-safe unit (family / document / event / entity / formula template /
  rule section), not by random item; the same unit never crosses train/test.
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

Define:

- main mechanism and why it changes an observable intermediate result;
- closest strong baseline;
- simple sanity baseline;
- ablation that removes the mechanism;
- at least one stress or failure analysis when it resolves a claim;
- expected runtime and memory;
- implementation dependencies and fallback.

If the method cannot run before paper drafting, change the method or compute plan. Do not write confidence into the paper in place of a runnable experiment.

### 6.1 Claim-evidence matrix

Before full experiments, map every major claim to evidence:

| Claim | Contribution type | Decisive evidence | Strongest alternative | Metric / artifact |
| --- | --- | --- | --- | --- |
| C1 | method / resource / analysis / theory | main comparison or proof | closest baseline or shortcut | run ID, table, figure |

A claim with no evidence row is not ready for the paper. A row with only a
plausible story is a hypothesis, not a result.

### 6.2 Smallest sufficient experiment package

Add an experiment only when it answers a claim or rules out a plausible
alternative. The package is usually:

- main comparison against strong and simple baselines;
- a mechanism ablation that removes the claimed contribution;
- a matched-information, matched-budget, or candidate-control comparison;
- one robustness, failure, or efficiency analysis tied to the claim;
- human validation only when the question is subjective and the protocol is
  bounded and auditable.

Do not pad the paper with defensive tests that do not change the decision.
Smoke tests establish executability; they are not headline evidence.

### 6.3 Result-table evidence

Use saved real values only. Preserve:

- dataset/version and split;
- metric direction and aggregation;
- seed count and uncertainty;
- candidate count, prompt budget, retry policy, and other matched settings;
- missing-value markers;
- the run ID for every row.

Never fill a missing value with a simplified run, a guess, or a number inferred
from prose.

## 7. Pilot Gate

Run a small real pilot that proves:

- data loader works;
- model and baseline start and finish;
- metrics compute from real outputs;
- checkpoints and logs persist;
- both GPUs are visible under the intended launch plan;
- one realistic failure mode is observed and understood.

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
