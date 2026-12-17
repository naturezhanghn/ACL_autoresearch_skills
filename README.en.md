# ACL Autoresearch Skills

> Develop a testable question and trace the evidence behind the paper's central claims.

[中文](README.md) | [English](README.en.md)

![ACL Autoresearch Skills functional hierarchy](docs/architecture.png)

## How To Invoke

Use the current checkout to retain any local changes. The public repository is also available for released versions.

```text
https://github.com/naturezhanghn/ACL_autoresearch_skills
```

Then say:

```text
Please install and use the ACL Autoresearch Skills from this checkout. From my idea, identify the strongest rival explanation and plan a test that could refute mine. Register budgets, baselines, ablations and stopping rules before the pilot. Recompute results from individual predictions, report losses and unresolved outcomes, and develop the evidence into an ACL paper with a review record and open author decisions.
```

Check the actual Python, model, data and LaTeX dependencies for each task. Supply credentials and local locations through the private runtime environment.

## First decisions

Identify what evidence a system can use. [Freeze the source pool](acl-autoresearch/references/population.md) and audit exclusions. The [20 Newsgroups case](acl-autoresearch/references/feature-controls.md) illustrates equal-length controls and a change in model ranking.

1. Identify the strongest competing explanation and the observation that would separate it from your hypothesis. The [ACL reading index](acl-autoresearch/references/award-paper-decisions.md) links design decisions to published evidence. Distinctions are a selection aid. No individual reviewer scores are inferred.
2. Choose the model, data and trainer by task. Follow the [resource and training guide](acl-autoresearch/references/training-and-resources.md) to bound ablations, intact comparisons, pilots, failures, evaluation and paired seeds. The local TRL example covers a particular two-option experiment. Other frameworks can use the generic matched plan.
3. Reconstruct the result, interval and final sentence from individual records. Try the [offline replay example](acl-autoresearch/references/result-replay.md#run-the-small-offline-example) with no GPU. Its synthetic aggregate hides two opposite changes. A valid record can document a failed hypothesis.
4. [Draft a result statement](acl-paper-writing/references/verified-results.md) and [verify the typeset comparison](acl-paper-refinement/references/evidence-ledger.md#check-the-rendered-result). Even when every number is right, reversing the names of two methods reverses the finding. Inspect the comparison direction and scope in any custom prose.

The two indexes cover 58 distinct ACL papers from 2022–2026. For [label costs, resource choice and human or multimodal evaluation](acl-autoresearch/references/resource-and-evaluation-lessons.md), use the linked primary pages. The [comparison worksheet](acl-autoresearch/references/comparison-budgets.md) checks allocation of training, screening and validation labels, search effort and reserved work against reported costs.

The [eight-arm BANKING77 example](acl-autoresearch/references/label-budget-example.md) traces a ranking reversal to the choice of how to allocate the same clean labels. It includes an intact direct baseline, refitting, a shuffled ablation and an uncertainty analysis.

For selective prediction, [fit on development data and audit ties](acl-autoresearch/references/coverage-match.md). For ordered choices, check a [position-only baseline](acl-autoresearch/references/rank-baseline.md). For shared labels or matchings, test [which conclusions can hold together](acl-autoresearch/references/shared-outcomes.md).

For competing policies, [check paired selection and rank changes](acl-autoresearch/references/paired-selection.md). Replay whole-parent draws, refit within each replicate and distinguish strict reversals from changes involving ties.

For independent binary correctness decisions, [compare evaluation power and cost](acl-paper-figures/references/paired-accuracy-budget.md). Simulate the actual design for clusters, multiple fits and corpus metrics.

## Workflow

```text
idea
  -> acl-autoresearch
       data gate -> pilot -> experiments -> analysis and evidence verification
       figures -> writing -> revise each paragraph, sentence and table against the motivation -> citation audit -> mock review
       review requests changes -> revise method or experiments, rerun affected comparisons, update paper -> mock review again
       critical findings closed and re-review passed -> verify eight full body pages before first delivery -> ARR readiness verdict

existing paper + reviews
  -> acl-paper-refinement
       review triage -> evidence alignment -> rewrite/redraw
       -> 8-page body check -> one final PDF
```

## Quick Start

```text
Use $acl-autoresearch to turn this idea into an 8-page-body ACL long paper.
Use $acl-autoresearch to design a method-level comparison of complete research controllers under matched resources.
Use $acl-data-collection to build a licensed, reproducible dataset from these sources.
Use $acl-paper-figures to draw a teaser, framework, and data/result figures (main results, ablations, distributions, calibration, and so on) from this method and these results.
Use $acl-paper-writing to draft the abstract, introduction, method, and experiments from this evidence.
Use $acl-paper-refinement to revise this paper from the reviews and tell me whether it is ready for ARR.
```

## Method-paper comparison rules

When the contribution is a research controller, agent architecture, or workflow, the main study compares complete methods on the same models, tools, data, validator, and resource vector. Ranking candidates on one fixed menu is a component ablation and cannot establish complete-method superiority. Missing arms and result cells remain empty; a model role does not replace evidence about human attention.

## Repository Layout

```text
ACL_autoresearch_skills/
├── acl-autoresearch/       # orchestrator, gates, schemas, templates
├── acl-data-collection/    # bounded data acquisition
├── acl-paper-figures/      # teaser/framework and data/result figures
├── acl-paper-writing/      # ACL/ARR writing
├── acl-paper-refinement/   # review revision, 8-page check, one final PDF
├── docs/                   # architecture and workflow reference
├── tools/                  # collection checks
├── gates.yaml              # page, evidence and review thresholds
└── SKILLS.yaml             # skill and ARR readiness-gate manifest
```

## Functional Hierarchy

```text
acl-autoresearch (orchestrator)
├── acl-data-collection (data)
├── acl-paper-figures (figures)
├── acl-paper-writing (writing)
└── acl-paper-refinement (revision and packaging)
```

| Skill | Level | Role |
|---|---|---|
| `acl-autoresearch` | Orchestrator | End-to-end idea-to-paper pipeline connecting data, experiments, method-level comparison, figures, writing, citation audit, and mock review; also supports fixed-budget program-driven single-GPU experiments. |
| `acl-data-collection` | Specialist | Build a bounded, licensed, reproducible dataset with provenance, snapshots, splits, and leakage checks. |
| `acl-paper-figures` | Specialist | Draw teaser/framework concept figures plus data/result figures such as main results, ablations, distributions, and calibration. |
| `acl-paper-writing` | Specialist | Draft or rewrite the title, abstract, introduction, method, experiments, and captions in ACL LaTeX. |
| `acl-paper-refinement` | Specialist | Revise from reviews, redraw figures, enforce the 8-page body, and keep exactly one final PDF. |

The five skills cover research and data, figures, and writing and revision. New projects use five mock reviews of the same PDF, with a mean of at least 4/5 and closure of material findings before delivery. The report distinguishes technical readiness, outstanding author declarations and required revision. See the [workflow](docs/workflows.md) and [maintenance history](docs/file-audit.md). Original materials are licensed under [CC BY 4.0](LICENSE). See the skill notices for third-party terms.

Page and evidence thresholds live in `gates.yaml`: the long-paper body target is 8 pages and the short-paper target is 4.
