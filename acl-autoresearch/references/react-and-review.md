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
Mock-review correction: review again after each material repair within the agreed research budget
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

Review the frozen PDF without seeing the other reviews. Check whether reported effects distinguish the proposed explanation from the named rival. Test a contrary slice and the strongest intact comparator. For model-based pairwise judgments, hide method identities, randomize or reverse presentation order, keep both orders and report disagreement and ties. Compare the judgment to independent human evidence when that is the target. Changing the order or opening another session with the same model cannot establish independent human agreement.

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

## 6. Feed the verdict back into the study

Write `reviews/mock_review_round_<n>.md` and a matching `.json` decision for each round, starting at 1. Review the compiled PDF. Record its actual SHA-256 (for example, `sha256sum paper/main.pdf`). Keep earlier rounds, run outputs and versions available. A short decision can look like this template:

```json
{
  "round": 1,
  "pdf_sha256": "<SHA-256 of the reviewed PDF>",
  "assessment": "The baseline comparison uses a different retrieval budget.",
  "verdict": "REVISE",
  "findings": [{
    "id": "R1",
    "target": "experiment",
    "issue": "The compute budget differs across the two methods.",
    "criterion": "Compare both methods at matched budget and inspect query-level coverage.",
    "status": "open"
  }]
}
```

Give each substantive concern a stable ID, a testable closure criterion and the earliest affected target. `data` revisits the data gate. `method` revises the mechanism and returns to the pilot before full experiments. `experiment` reruns affected comparisons. `analysis`, `figures`, `writing` and `citations` reopen those parts of the paper. For multiple open findings, the controller chooses the earliest target and repeats dependent stages through citation audit and independent review.

Run `acl_orchestrator.py record --state logs/orchestrator-state.json --outcome progressed` at the review hop. Initialize the state with `--idea-dir` pointing to the working project. Inspect `review_feedback` in the new handoff. For separate phase-acceptance ledgers, start a new round-specific run-state file using the remaining phases, preserving the previous round’s receipts. Review the exact rebuilt PDF.

In the next decision, use the same ID and criterion. Set `status` to `resolved` and give `evidence` as a project-relative file path. For a resolved method or experiment finding, include the verification `run_id` and point `evidence` to its saved output. State which result satisfied the criterion in the Markdown report. For a narrowed or withdrawn claim, use `scoped` and cite the revised text or supporting analysis. An omitted issue stays open. Use `BLOCKED` with an open finding for unavailable data, resources or judgments. Existing Markdown-only reviews can be archived and a new sequence started against the current manuscript, or their decisions transcribed from inspectable historical reviews and recorded PDF hashes.

## 7. Stop Conditions

Issue `PASS` when an independent reviewer can defend the contribution, closest-work comparison, experimental design and scope of the conclusions from the saved evidence. Record that judgment in `assessment`. A negative result can pass when its design and interpretation support a worthwhile contribution. Declare complete only when:

- no unresolved top-three rejection issue remains;
- every major claim has evidence;
- method and experiments are consistent;
- citations pass audit;
- PDF and format checks pass;
- statistics are recorded.

If a true blocker remains, write the blocker and the exact missing input to `logs/blockers.md`; do not label the paper complete.

## Scored panels

New idea projects initialize `logs/review_policy.json` with five reviewers, a 1–5 scale and a minimum mean of 4. Use the user's requested panel size, scale and threshold when supplied, set them before the first round, and keep them fixed across revisions. Pre-existing projects without a scored-panel contract retain their numbered review workflow. Three complementary lenses cover method/closest work, statistical and data integrity, and task interpretation/writing. The chair reconciles evidence and assigns each material finding to a repair stage. The chair's synthesis is separate from the panel mean.

Each reviewer reads the same frozen PDF and writes a separate report under `reviews/` with the PDF SHA-256, a line such as `Score: 4/5`, supporting evidence and limitations. Add a `panel` list to each numbered JSON decision. Each entry has a distinct `reviewer`, numeric `score`, `report` path relative to reviews/ and `report_sha256` computed on its bytes. For a new project also provide an opaque distinct `session_id` and `source` of `human` or `model`. For a model provide its actual `model_family`. Never invent a session, reviewer or result. A repeated report with a new heading or rating fails the duplicate check. Hashes and IDs alone cannot establish reviewer independence.

The checker compares the evidence against the current PDF, verifies score lines and computes the unrounded arithmetic mean. A passing mean cannot close an unresolved finding. Preserve all reviews. Review a substantive revision afresh on its new digest. If the requested review is unavailable, report outstanding coverage and the reason. Never repeat a round merely to change its mean.
