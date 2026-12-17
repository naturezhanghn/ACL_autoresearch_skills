# Claim and Style Gate

Use this reference before drafting Abstract, Introduction, Method, Experiments,
or a substantial revision. It separates two questions:

```text
What is the strongest claim the evidence supports?
How should that claim read in ACL prose?
```

`prose-quality.md` owns the prose voice. This file owns claim calibration,
numeric roles, and the evidence map.

## 1. Claim Wording Ladder

Choose the highest rung that the saved evidence supports:

| Evidence | Wording |
| --- | --- |
| proof | `We prove that ...` |
| consistent results across benchmarks/settings | `We show / demonstrate that ...` |
| controlled experiment or ablation | `Removing X reduces Y by Z`; `X is responsible for ...` |
| single setting or correlation | `We observe that ...`; `This indicates ...` |
| untested explanation | `likely because ...`; use sparingly |

Do not use a higher rung because the result is interesting. Do not use a lower
rung to sound modest when the evidence supports a stronger claim.

### 1.1 Venue-calibrated claim strength

Before choosing the rung, read `references/venue-patterns.md` and declare the
venue target.

- Main-conference claims should identify the new construct, task, capability,
  analysis, or deployment advance that another paper can reuse or contest.
- Findings/resource claims should identify coverage, annotation quality,
  reproducibility, and the bounded population or task; they should not borrow a
  main-conference generality claim from a single domain or model.
- Industry claims need operational evidence such as time saved, false-positive
  cost, oversight, or throughput.
- A position claim needs a clear conceptual distinction and a testable
  implication; domain concern alone is not enough.

Choose the claim that matters to the target audience. Keep its scientific strength fixed by the evidence.

## 2. Claim Map

Create `logs/claim_map.yaml` before drafting:

```yaml
paper: "..."
claims:
  - id: C1
    text: "..."
    type: headline
    wording_strength: controlled_experiment
    scope: "..."
    status: supported
    evidence:
      - path: results/main.json
        json_path: macro_f1
        metric: macro_f1
        run_id: run_017
```

Allowed types:

- `headline`: the one or two claims that carry the paper;
- `supporting`: a claim used in the introduction or analysis;
- `table_only`: a result that stays in a table and is not promoted in prose.

Every claim must point to a saved artifact. A `metric` evidence item should
carry a `run_id`.

Check it:

```bash
python3 scripts/check_claim_map.py check \
  --spec logs/claim_map.yaml \
  --root . \
  --strict
```

For a verified empirical comparison, [draft a short checked result](../../acl-paper-writing/references/verified-results.md). A `result_sentence` binds names and comparison direction as well as values. Keep tagged statements intact and inspect their scope against the active experiment. For authored prose, check every `manual_semantic_review` entry and its placement in the final PDF.

## 3. Number Roles

Assign every number one role:

- **headline**: the one or two numbers that support the title/abstract claim;
- **supporting**: a small number in the introduction or result narrative;
- **table_only**: ablation, secondary metric, per-dataset detail, or diagnostic.

Do not fill a paragraph with table values. A result sentence should carry a
claim and, when useful, one or two numbers with the benchmark and comparison.

## 4. Abstract and Introduction

### Abstract

Default arc:

```text
setting → gap with reason → method/insight → one or two validated results
```

State the strongest supported result and its scope. A decrease, failure or unresolved comparison belongs in the abstract when it answers the research question. Give the comparator and conditions, and explain what the estimate allows a reader to conclude. Record missing evidence in the working brief.

### Introduction

Use four units:

1. problem and setting;
2. concrete gap and why it persists;
3. proposed insight and mechanism;
4. evidence-backed contributions.

Every contribution points to a later table, figure, experiment, proof, or
analysis. Name the closest work and one checkable difference.

## 5. Wording Conditions

Use these words only with a concrete follow-up:

| Word | Required follow-up |
| --- | --- |
| novel/new | what is new, compared with what |
| efficient/fast | time, FLOPs, memory, or cost |
| robust/general/scalable | tested range or condition |
| significant | statistical test or exact delta |
| state-of-the-art | named baselines and benchmark |
| first | precise scope supported by related work |

Do not write a bare `has attracted increasing attention`, `extensive
experiments demonstrate`, or `plays an important role`.

## 6. Defensive Boundary

Start with the strongest supported claim, not with a disclaimer. Put genuine
limitations in the required Limitations section. Do not put a small disclaimer
at the end of every paragraph, table caption, or abstract.

Integrity warnings and provisional reviewer verdicts belong in logs, not in
paper prose.

## 7. Style Check

Run:

```bash
python3 scripts/check_draft_style.py check \
  paper/sections/abstract.tex paper/sections/introduction.tex \
  --output logs/draft_style.json
```

The checker reports:

- em/en dashes and common LaTeX dash forms;
- `not X but Y` patterns;
- `key insight is` formulas;
- boilerplate attention/experiment phrases;
- empty role phrases;
- defensive disclaimers;
- trailing participial clauses (`..., making ...`);
- unusually short or long mean sentence length.

This is a candidate list for a human read, not a publication score. Inspect
each warning in context. Do not zero every metric if doing so produces choppy or
robotic prose.

## 8. ACL Style Reference

Use ACL/ARR section conventions: an explicit task and data unit, dense
related-work positioning, resource and multilingual evaluation where relevant,
and a Limitations section before References. Do not import non-ACL template
conventions or percentage thresholds. Treat any style checker as a
warning system, not as an acceptance score.

## 9. Derivation Claims

For a theorem, lemma, approximation, bound, or complexity result:

- use `proof` only for a complete proof under stated assumptions;
- use `approximately`, `under the assumption`, or `in the tested regime` for an
  approximation;
- state the scope and the failure condition;
- point to `logs/derivation/derivation.yaml` and the generated checks;
- include a saved experiment-level verification of the derived quantity
  (`references/math-derivation.md` §7.1);
- keep the full derivation in the Appendix when the main paper only needs the
  result and a proof sketch.

Read `references/math-derivation.md` and run `check_derivation.py` and
`math_check.py` before promotion.

## 10. Final Gate

- Every headline claim has an artifact.
- Every numeric claim has a direction, dataset, and comparison.
- No unsupported SOTA/first/significant wording.
- Abstract and Introduction have no defensive limitations.
- `[TODO]` items are listed in `report.md`.
- `check_claim_map.py check --spec logs/claim_map.yaml --root . --strict` passes.
- Derivation claims have a derivation contract, executable checks, and a paper
  location.
- The draft has been read aloud and edited for paragraph-level logic, not only
  phrase-level warnings.

Start a new claim ledger from the [claim-map example](../assets/paper-claim-map.example.yaml).
