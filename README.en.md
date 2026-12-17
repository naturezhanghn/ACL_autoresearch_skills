# ACL Autoresearch Skills

> Give your idea and this GitHub link to Codex, and let Codex use these skills to generate an ACL paper.

[中文](README.md) | [English](README.en.md)

![ACL Autoresearch Skills functional hierarchy](docs/architecture.png)

## How To Invoke

Paste this link and your research idea into the Codex conversation:

```text
https://github.com/naturezhanghn/ACL_autoresearch_skills
```

Then say:

```text
Please install and use these ACL Autoresearch Skills. From my idea, handle the data, experiments, figures, writing, and revision, and produce an 8-page-body ACL long paper.
```

Codex handles installation and skill invocation inside the conversation. You do not need to run any other installation steps.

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
