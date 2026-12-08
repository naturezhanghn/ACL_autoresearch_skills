# ACL Autoresearch Skills

[English](README.en.md) | [中文](README.md)

Five Codex skills for end-to-end ACL/ARR research: validate an idea, build data, run experiments, make figures, write the paper, revise from reviews, and produce an ARR readiness verdict for the author.

![ACL research orchestrator and specialist skills](docs/architecture.png)

## Skills

| Skill | Role | Use it for |
|---|---|---|
| [`acl-autoresearch`](acl-autoresearch/SKILL.md) | Orchestrator | Run the full idea-to-paper pipeline with evidence gates, experiments, citation checks, mock review, and an 8-page ARR readiness report. |
| [`acl-data-collection`](acl-data-collection/SKILL.md) | Data | Build a bounded, licensed, reproducible dataset with snapshots, provenance, splits, deduplication, and leakage checks. |
| [`acl-paper-figures`](acl-paper-figures/SKILL.md) | Figures | Create teaser and framework figures, result plots, qualitative panels, and matching tables from saved evidence. |
| [`acl-paper-writing`](acl-paper-writing/SKILL.md) | Drafting | Draft or rewrite the title, abstract, introduction, method, experiments, and figure captions in ACL LaTeX. |
| [`acl-paper-refinement`](acl-paper-refinement/SKILL.md) | Revision | Triage reviews, align experiments with claims, rewrite sections, regenerate figures, enforce the 8-page body, and produce one final PDF. |

## Workflow

```text
idea
  -> acl-autoresearch
       -> data gate -> pilot -> experiments -> analysis
       -> figures -> writing -> citation audit -> mock review
       -> ARR readiness report

existing paper + reviews
  -> acl-paper-refinement
       -> review triage -> evidence alignment -> rewrite
       -> figures -> page/ARR readiness -> one PDF
```

Figures, drafting, and data collection can also be used independently. The orchestrator hands work to the specialist skill that owns the next artifact.

The pipeline is read-only at the end: it tells the author whether the paper is ready to take to ARR or needs more revision. It does not submit, upload, or contact OpenReview/ARR.

## Install

Requirements: Python 3.10+ and PyYAML. The readiness checks also need Poppler (`pdfinfo`, `pdftotext`). Full dependencies are listed in [`requirements.txt`](requirements.txt).

```bash
python3 -m pip install -r requirements.txt
python3 -B tools/validate_collection.py

skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
cp -R acl-*/ "$skills_dir/"
```

Reload Codex and the skills appear as `acl-autoresearch`, `acl-data-collection`, `acl-paper-figures`, `acl-paper-writing`, and `acl-paper-refinement`.

## Quick Start

```text
Use $acl-autoresearch to turn this idea into a validated 8-page ACL long paper.
Use $acl-data-collection to build a licensed, reproducible dataset from these sources.
Use $acl-paper-figures to draw a teaser, framework, and data/result figures (main results, ablations, distributions, calibration, and so on) from this method and these results.
Use $acl-paper-writing to draft the abstract, introduction, method, and experiments from this evidence.
Use $acl-paper-refinement to revise this paper from the reviews and tell me whether it is ready for ARR.
```

## Quality Gates

- Main body: exactly 8 pages before References for a long paper; exactly 4 for a short paper.
- Limitations before References; one canonical PDF; no duplicate paper PDFs.
- Citation audit, appendix map, and artifact checks.
- ARR readiness: `READY_FOR_ARR_SUBMISSION` or `NEEDS_REVISION`.
- The readiness report never submits the paper.

Run the final readiness check with:

```bash
python3 -B acl-autoresearch/scripts/check_arr_readiness.py \
  --root <paper-project> --paper-type long
```

It writes `logs/arr_readiness.json` and `reviews/arr_readiness.md`.

## Repository Layout

```text
ACL_autoresearch_skills/
├── acl-autoresearch/       # orchestrator, gates, schemas, templates
├── acl-data-collection/    # bounded data acquisition
├── acl-paper-figures/      # concept and result figures
├── acl-paper-writing/      # ACL/ARR prose
├── acl-paper-refinement/   # review-driven revision and packaging
├── docs/                   # architecture and workflow reference
├── tools/                  # collection validator
├── SKILLS.yaml             # skill and readiness-gate manifest
└── requirements.txt
```

See [`docs/workflows.md`](docs/workflows.md) for the stage-by-stage handoff.

## Validation

```bash
python3 -B tools/validate_collection.py
```

The validator checks skill metadata, local links, scripts, naming, and the ARR readiness gate definition. It does not prove scientific quality or acceptance.

## Analysis and plotting system

The figure specialist is the single owner of concept generation, numeric analysis, vector plots, qualitative panels and matching tables. It supports 5 explicit analyses (mean bootstrap, paired bootstrap, reliability, tie-aware risk/coverage, confusion) and 11 plot kinds. See [the function hierarchy](docs/function-map.md), [statistical contract](acl-paper-figures/references/statistical-analysis.md), and [plot commands](acl-paper-figures/references/data-plots.md). Existing research orchestration, evidence gates and CLI entry points remain in place. Schemas and 27 core regression tests were recovered from the legacy workflow.

```bash
python3 tools/build_function_map.py --check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s acl-autoresearch/tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s acl-paper-figures/tests -v
python3 acl-paper-figures/scripts/demo_figures.py --output /tmp/acl-figures-new
```

The demo uses labeled synthetic fixtures, not research results. Paper body length and the teaser/framework pair are project conventions; always check the current venue rules. Appendix length follows the evidence need. The [validation record](docs/validation.md) distinguishes structural checks, executed tests and visual review.

[Architecture generation spec](docs/architecture.spec.json) · [Generation and visual-review receipt](docs/architecture.metadata.json)
