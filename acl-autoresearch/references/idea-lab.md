# ACL Idea Lab

Use this reference in Phase 0–1 for every new-paper run, including a supplied
idea, a broad direction, or a portfolio of candidates. It expands the preflight
gate into an evidence-producing lab. A user-supplied idea is an untrusted input
to review, not a waiver of the literature, worthiness, or falsification gates.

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

- Read full text for at least six papers covering the problem, closest method,
  and evaluation/measurement tradition.
- Prefer at least one high- or medium-quality paper per gap.
- If fewer than six full texts are available, or all are low quality, stop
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

Every knowledge-matrix entry must include a stable `url` or `doi`, venue, year,
and an evidence-backed full-text reading record. The default gate requires six
papers from the two most recent calendar years; foundational older work belongs
in Related Work but cannot substitute for recent coverage. The gate checks the
presence and traceability of these fields, not whether an assertion is true.
Human or independent-source inspection remains necessary.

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
- `community_decision` and `worthiness`: what changes if the paper disappears;
- `venue_contract`: target venue evidence contract and feasible decisive evidence;
- `decision_if_supported` and `decision_if_refuted`: concrete, different research
  actions after the minimal experiment;
- `formalization`: the task, objective, estimator, bound, or metric definition the
  method will instantiate and the experiments will verify. A formal task or
  metric definition is mandatory; a derivation is required when the paper makes
  a mathematical claim;
- for a negative-result/measurement candidate, `established_belief` with primary
  sources (see `references/idea-and-data-gate.md` §3.1).

A candidate without a falsification statement is a slogan, not a research plan.
A candidate that cannot name a community decision it changes is a curiosity, not
an ACL idea; block it before scoring novelty.

### 5.1 Agenda warrant

Before a candidate is selected for execution, record (mandatory):

- `why_now`: the missing evidence, deadline, or newly available resource;
- `expected_evidence_gain`: what belief would change after support or refutation;
- `decision_if_supported` and `decision_if_refuted`;
- `estimated_cost_usd` and `estimated_gpu_hours`;
- `readiness`: ready, partial, or blocked;
- `oracle`: the independent evaluator or measurement source;
- `stop_condition`.

This is the bridge from the Idea Lab to `research_agenda.py`. A high novelty
score cannot replace feasibility, evidence gain, or resource justification.
`decision_if_refuted` must be a real change in a research decision; if both
outcomes leave the field unchanged, record `silence` and do not execute.

### 5.2 Worthiness gate

Apply the contribution worthiness gate in
`references/idea-and-data-gate.md` §3.1 before `accept-to-develop`. The gate
command (§8) enforces the worthiness fields on the selected idea. Novelty status
`clear` does not override a missing `community_decision`, `worthiness`,
`venue_contract`, or (for a null headline) `established_belief`.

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
  --min-fulltexts 6 \
  --output logs/idea_lab/idea_gate.json
```

`PASS` requires enough full-text evidence, non-empty gaps, reviewed candidates,
a valid selected idea, `decision.gate: PASS`, and the contribution worthiness
fields (`community_decision`, `worthiness`, `venue_contract`, and
`established_belief` for a negative-result/measurement candidate) on the selected
idea. `BLOCKED` prevents pilot execution.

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
