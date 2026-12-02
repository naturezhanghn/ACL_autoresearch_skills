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
Community decision affected:
Venue evidence contract (target + decisive evidence):
Established belief or practice this changes (required for a negative-result/measurement claim):
Datasets:
Metrics:
Baselines:
Method mechanism:
Formalization (formula/derivation the method instantiates and experiments verify):
Minimum decisive experiment:
Compute estimate:
Ethics and release constraints:
```

If any field is undefined, continue reviewing or rewrite the idea. Do not replace missing scientific decisions with extra model components.

The `Claim` must be a positive, falsifiable contribution thesis. Do not
pre-commit to a negative-result or "diagnostic" framing as the contribution
before any experiment has run. A negative result earns a contribution only when
it overturns a citable, widely-held belief or invalidates a deployed practice
(§3.1). Run the falsification test first; let the evidence decide the framing.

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
| Contribution worthiness | A named community decision or capability changes if the claim is true; the candidate satisfies a venue evidence contract; a negative-result claim overturns a citable belief or practice (§3.1) |
| ACL fit | Clear topic area, contribution type, and audience |
| Ethics | PII, human subjects, licensing, and misuse risks are identifiable |

Use `PASS`, `REVISE`, or `BLOCK`. A `REVISE` decision requires a concrete rewrite: narrower problem, different data route, clearer metric, simpler method, stronger baseline, or changed contribution type.

This prose review supplements the mandatory machine-checkable
`logs/idea_lab/idea-lab.json`; it cannot replace it. Without the Idea Lab report
and its passing receipt, `accept-to-develop` is invalid.

### 3.1 Contribution worthiness gate (ACL acceptance bar)

Novelty, feasibility, and a clean artifact are necessary but not sufficient. An
idea passes only if the field gains something it can use or must reconsider.
Apply `references/venue-patterns.md` §5 and §7 before `accept-to-develop`.

Required for every candidate:

- `community_decision`: the research, evaluation, or deployment decision that
  changes if the claim is true. "The authors have a paper" is not a decision.
- `worthiness`: what the field gains if the paper disappears from the literature
  (a reusable object, capability, framing, measurement, or operational advance).
- `venue_contract`: the target venue evidence contract (main / Findings /
  Industry / regional) and the decisive evidence that is feasible to produce.
- `decision_if_supported` and `decision_if_refuted` must name different,
  executable research actions. "Publish a benchmark" versus "publish a negative
  result" is the same empty decision and fails the gate.

Negative-result and measurement candidates (`old_problem_new_evidence`, or any
candidate whose headline is a null):

- require `established_belief`: a citable, widely-held belief or a deployed
  practice that the result would overturn or invalidate, with primary sources;
- a null on a self-invented proxy task that no community decision depends on is
  NOT a contribution. BLOCK it regardless of novelty or artifact quality;
- do not select a negative-result framing before evidence exists.

Kill criterion (`silence`): if both the supported and the refuted outcome leave
the field's decisions unchanged, reject the idea. Record `silence` rather than
converting it into a paper. This is the idea-stage application of the
research-action warrant (§4.1) and retrospective F15/F18.

Idea anti-patterns (BLOCK or rewrite):

- self-invented proxy task with no community demand (e.g. predicting venue or
  acceptance from a signal that cannot carry it);
- "we tried X and it barely works" with no overturned belief;
- a benchmark of a distinction nobody uses or measures;
- pre-committing to a negative-result/diagnostic framing before any experiment;
- module stacking, dataset renaming, or an unsupported application as the only
  difference from prior work.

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

Acquisition and structuring (crawler bar):

- Crawl lawfully: respect robots.txt and terms of use, rate-limit requests,
  identify the client, and retry with backoff. Record acquisition date, endpoint,
  and license for every source. Prefer an official dump or API over scraping.
- Keep raw responses immutable and versioned; derive structured records through
  a scriptable pipeline, never by hand-editing the raw layer.
- Define the structured schema explicitly: stable id, source provenance
  (URL/DOI/version), raw locator, parsed fields, label, and label source. Every
  derived field must be reproducible from the raw layer.
- Deduplicate on a leakage-safe key and record duplicates removed; normalize
  units, encodings, and labels; log every exclusion and filter with counts.
- Checksum the raw and structured layers; store the build command and config so
  the dataset can be rebuilt from source.
- Record the concrete request policy in `data/acquisition.yaml`: endpoint,
  retrieval date, client identity, requests-per-second/backoff, robots/terms
  decision, timeout, retry budget, and redirect/error handling. Do not enable an
  unrestricted crawler by default.

Split rigor (ACL data-credibility bar):

- Split by a leakage-safe unit (family / document / event / entity / formula template /
  rule section), not by random item; the same unit never crosses train/test.
- Keep every paired variant (base + relevant/irrelevant perturbation, counterfactual,
  attribution swap, appeal) in the SAME split as its base item.
- Prefer gold that is programmatic or extractable from public text structure over fresh
  subjective expert adjudication; bound any expert annotation and report agreement.
- Draw the human-audit subset from dev or a dedicated audit pool, never from test.
- Hold out unseen units for generalization (e.g. >=20% unseen era/entity/template).
- Give a sample-size or power rationale for the headline comparison. A fixed
  test set must include a paired bootstrap or another suitable uncertainty
  estimate; small slices cannot support the main conclusion.
- Define a kill-switch: if a label type cannot reach the agreement threshold, drop it or
  shrink the task to a programmatic-gold core instead of forcing subjective labels.

Do not accept "the dataset will be collected later" as an execution plan. If collection is necessary, bound the number of items, annotator hours, recruitment route, and quality target.

### 4.1 Research-action warrant

Before running an experiment, building a new dataset, or spending external
budget, record why this action is worth doing now:

- the exact question it resolves;
- the closest work already checked;
- the evidence gain if the result is positive or negative;
- the data, metric, baseline, and pilot readiness;
- the cost in GPU, money, time, and human review;
- the stop condition and authority level.

If both a positive and a negative result would leave the research decision
unchanged, do not run the experiment. `research_agenda.py arbitrate` may return
`silence`; record it rather than converting it into make-work.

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
- the formal object (objective/estimator/bound/metric) the method instantiates and
  the saved experiment that verifies it (mathematics is mandatory);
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
- at least one evaluation on a second task family, model family, or meaningful
  external condition when the headline claims a reusable or general mechanism.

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
- every visible GPU is visible under the intended launch plan;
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
