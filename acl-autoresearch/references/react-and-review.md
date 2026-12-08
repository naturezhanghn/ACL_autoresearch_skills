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

Run at least two rounds for a full manuscript. A single round is appropriate
only for a targeted section revision.

## 6. Stop Conditions

Declare complete only when:

- no unresolved top-three rejection issue remains;
- every major claim has evidence;
- method and experiments are consistent;
- citations pass audit;
- PDF and format checks pass;
- statistics are recorded.

If a true blocker remains, write the blocker and the exact missing input to `logs/blockers.md`; do not label the paper complete.
