# ReAct Loops and Mock Review

## 1. Loop Record

For each iteration append to `logs/react_loop.jsonl`:

```json
{
  "phase": "idea|data|experiment|paper|review",
  "round": 1,
  "reason": "current decision and evidence gap",
  "action": "search/edit/run/review action",
  "observation": "actual result or finding",
  "revision": "what changed",
  "gate": "pass|revise|block"
}
```

Do not store hidden chain-of-thought; store concise decision rationale and observable evidence.

## 2. Progress Rule

Every new round must introduce at least one of:

- new literature evidence;
- a data or annotation check;
- a changed method assumption;
- a new experiment or ablation result;
- a reviewer finding tied to a concrete manuscript location.

Stop a loop if a round only repeats the prior critique or changes wording without changing the decision.

## 3. Default Iteration Caps

```text
Idea/data rewrite: 5
Experiment/method correction: 8
Mock-review correction: 4
```

The user may set different caps. Hitting a cap without passing is a blocker, not a reason to lower the standard or fabricate results.

## 4. Experiment Feedback Agent

The agent must:

1. compare the current result table against the claim-evidence matrix;
2. determine whether the weakness is data, metric, baseline, implementation, or Method;
3. revise the smallest sufficient surface;
4. rerun affected experiments;
5. update all affected claims and tables.

If the primary method does not beat the strongest baseline, do not invent SOTA. Reframe as a diagnostic, benchmark, negative result, or analysis paper only if the actual evidence supports that contribution.

## 5. Mock Reviewer

Act as a strict ACL reviewer. For each round:

- list the top three reasons for rejection;
- anchor each reason to a section, table, figure, claim, or experiment;
- classify it as conceptual, evidence, clarity, reproducibility, ethics, or format;
- propose the smallest paper or experiment change that resolves it;
- re-review only changed and dependent surfaces after the fix.

Also check:

- contribution validity;
- novelty overlap;
- data and metric soundness;
- leakage and contamination;
- baseline fairness;
- claim strength;
- page and appendix compliance;
- anonymity and artifact rules.

### Review dimensions

Use a consistent rubric across rounds:

| Dimension | What to inspect |
| --- | --- |
| Significance | Does the problem matter to the stated ACL audience, and is the contribution more than a module rename? |
| Validity | Do the experiments, proofs, or analyses actually support the claims? |
| Novelty | What remains after subtracting the closest prior work, including concurrent work? |
| Evidence completeness | Are baselines, ablations, controls, uncertainty, and error cases sufficient for the contribution type? |
| Clarity | Can a reader reconstruct the task, method, data, metrics, and result from the paper? |
| Reproducibility | Are data, splits, seeds, code, prompts, hyperparameters, and compute recorded? |
| Ethics and release | Are PII, licensing, human subjects, misuse, and artifact restrictions handled? |
| ACL fit | Are topic area, contribution type, page/format rules, anonymity, and Limitations correct? |

Separate review from rewriting. The reviewer returns anchored findings and a
minimal repair direction; the writer or experiment owner performs the repair.
Do not soften a valid finding because the prose is polished.

### Statistical and integrity audit

For every quantitative headline:

- identify the experimental unit and the number of independent observations;
- check seeds, repeated runs, and whether variance is reported;
- distinguish confidence intervals from standard deviations;
- check multiple comparisons, selection of the best run, and post-hoc subgroup
  claims;
- verify that complete-test and subset results are labeled separately;
- confirm that the same parser, token budget, retry policy, and candidate count
  apply to all compared conditions;
- trace every number to a saved JSON/CSV/JSONL artifact.

For every citation used as support:

- verify authors, title, venue, year, pages, DOI/URL;
- read the cited passage, not only the abstract;
- record the claim it supports and the source location;
- remove or replace a citation that does not support the sentence.

### Review independence

Run at least one review round from the frozen PDF and artifacts, without relying
on the author's intended story. A fresh-context reviewer should see the paper,
evidence files, and rubric, not the drafting conversation. Reuse the same rubric
across rounds and compare findings by stable IDs.

## 6. Stop Conditions

Declare complete only when:

- no unresolved top-three rejection issue remains;
- every major claim has evidence;
- method and experiments are consistent;
- citations pass audit;
- PDF and format checks pass;
- statistics are recorded.

If a true blocker remains, write the blocker and the exact missing input to `logs/blockers.md`; do not label the paper complete.
