# ACL Idea Lab

Use this reference in Phase 0–1 when the task starts from a direction, a rough
idea, or a portfolio of candidate ideas. It expands the preflight gate into an
evidence-producing lab.

The goal is not to generate many ideas. The goal is to produce a small number of
candidates whose novelty, data route, metric, and first falsification test can be
inspected.

## 1. Four Innovation Types

Record exactly one type for every candidate:

```text
new_problem_new_method
old_problem_new_method
new_problem_old_method
old_problem_new_evidence
```

The last type includes a new analysis, benchmark, measurement, or controlled
evidence for an existing question. Do not label a new module as a new problem.

## 2. Six Gap Lenses

Every gap must have primary-paper evidence and page references.

| Kind | Question |
| --- | --- |
| `knowledge` | What question is still unanswered? |
| `theory` | What phenomenon lacks an explanation or mechanism? |
| `method` | Under which condition does the current method fail? |
| `evidence` | Which claim lacks direct empirical support? |
| `contradiction` | Why do papers report incompatible results? |
| `application` | Where does the method stop working in realistic use? |
| `measurement` | What does the current metric fail to measure? |

Do not ask the model to decide whether a gap is novel. Instead record:

- the closest papers actually read;
- the pages that support the gap;
- two or three check queries the author should run;
- whether the gap is admitted by the authors or inferred.

## 3. Full-Text Evidence Rule

Do not create a gap from abstracts alone.

- Read full text for at least three papers.
- Prefer at least one high- or medium-quality paper per gap.
- If fewer than three full texts are available, or all are low quality, stop
  before proposal generation and record a blocker.
- Classify paper type before quality: `empirical`, `survey`, `position`,
  `resource`, `theory`, `other`.
- Record abstract overclaims and scope gaps separately.

An abstract can be useful for screening, but it is not evidence for the paper's
actual method, result, or limitation.

## 4. Idea Lab Artifacts

Keep the lab under the idea directory:

```text
logs/idea_lab/
├── landscape.md
├── knowledge_matrix.tsv
├── gaps.jsonl
├── candidates.jsonl
├── novelty_review.jsonl
├── scorecard.tsv
├── proposal.md
├── meta_review/
├── decision.md
└── pilot_plan.md
```

The machine-checkable report is `logs/idea_lab/idea-lab.json`. Use
`assets/idea-lab.example.yaml` as the starting shape.

## 5. Candidate Contract

Every candidate needs:

- `problem`;
- `mechanism`;
- one closest-work list with a checkable difference;
- one primary data route;
- one primary metric and one control metric;
- a minimal experiment that can be run before a full campaign;
- a falsification statement: what result would show the idea is wrong;
- the gaps it is based on;
- an honest risk level.

A candidate without a falsification statement is a slogan, not a research plan.

## 6. Novelty Review

The novelty review statuses are:

```text
clear
caution
overlap
blocked
not_reviewed
```

Only `clear` and `caution` can support a pilot decision. `overlap`, `blocked`, or
`not_reviewed` cannot be selected. A positive review needs a verdict id and a
reviewer kind:

```text
cross_family
deterministic
human
same_family (provisional only)
```

Do not use a single model's 1–10 novelty score as a gate. Use inspectable
evidence: paper ids, pages, closest-work distance, and the proposed minimal
difference.

## 7. Review and Chair

For a serious idea, run at least one independent review from a fresh context.
The reviewer sees the proposal and paper excerpts, not the author's private
reasoning or a summary written by the proposing model.

Ask for:

- the closest collision papers;
- the three most likely failure causes;
- feasibility blockers;
- the cheapest falsification experiment;
- questions the author must answer.

If multiple reviewers are available, anonymize them as A/B before synthesis.
The chair merges disagreements, checks claimed collisions against the paper
notes, and selects the first experiment to run. The chair does not decide
"accept" or "reject".

## 8. Gate Command

```bash
python3 scripts/check_idea_report.py check \
  --report logs/idea_lab/idea-lab.json \
  --min-fulltexts 3 \
  --output logs/idea_lab/idea_gate.json
```

`PASS` requires enough full-text evidence, non-empty gaps, reviewed candidates,
a valid selected idea, and `decision.gate: PASS`. `BLOCKED` prevents pilot
execution.

## 9. Run-State Integration

Use this pipeline when the idea is part of a larger run:

```text
idea_landscape
→ gap_analysis
→ idea_candidates
→ novelty_check
→ proposal
→ meta_review
→ chair_review
→ pilot
```

Each phase uses `run_state.py` and `stage_gate.py`. A candidate can enter pilot
only after its novelty review and idea gate are accepted.

## 10. Boundary

The Idea Lab broadens search and makes the first decision auditable. It does not
prove that the final paper will be novel or accepted. Human judgment, current
literature, pilot evidence, and the venue's reviewers remain decisive.
