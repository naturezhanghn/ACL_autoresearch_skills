---
name: acl-autoresearch
description: "Run an end-to-end autoresearch pipeline for a supplied research idea and turn it into a validated exactly-8-page ACL long paper. Use when the user asks to review and optimize an idea, prepare data and metrics before execution, implement experiments, plan available accelerators and co-resident jobs, generate tables and figures, write ACL LaTeX, audit citations, run mock-review ReAct loops, compile a PDF, produce an ARR readiness report for the author, and record token and wall-clock statistics."
---

# ACL Autoresearch

Turn one or more user-supplied ideas into complete, experimentally validated ACL long papers. Optimize the idea, data plan, metrics, and compute plan before writing experiments or running large jobs. Never invent results, citations, or SOTA claims.

## Companion Skills

This package has four ACL-adapted companion skills:

- Use `acl-paper-figures` for concept figures, dataset analyses and measured result plots.
- Use `../acl-paper-writing/SKILL.md` after the evidence map is ready to draft or
  revise ACL/ARR prose and figures.
- Use `../acl-paper-refinement/SKILL.md` when an existing paper or review packet
  needs triage, claim alignment, gates, and submission packaging.
- Use `../acl-data-collection/SKILL.md` when a bounded web collection is an
  approved data route. It must feed the Phase 0 data gate and must not bypass
  license, provenance, leakage, split, or ethics checks.

When the companion skills are installed separately rather than as sibling
folders, load them by their registered names and keep the same handoff boundary.

## Inputs

Resolve these values from the user request or project manifest:

```text
IDEAS_ROOT          root containing one folder per idea
IDEA_MANIFEST       optional ordered manifest; otherwise discover idea.txt/idea.md
ACL_TEMPLATE_DIR    bundled ACL style files; default: assets/acl-style-files-master
ACL_TEMPLATE_ZIP    optional externally supplied archive override
IMAGE_PROMPT_FILE   image-generation instruction file, when supplied
STYLE_TEASER        optional teaser style reference
STYLE_FRAMEWORK     optional framework style reference
STATS_ROOT          default: IDEAS_ROOT/_auto_research_stats
```

Do not hard-code a topic, number of ideas, research domain, dataset, GPU count, or user-specific absolute path in reusable instructions.

## Deliverable Contract

Process ideas sequentially unless the user explicitly asks for concurrent papers. Keep every idea self-contained:

```text
<IDEAS_ROOT>/<idea-id>/
  paper/
  data/
  code/
  tables/
  figures/
  logs/
  reviews/
  artifacts/
```

Write one final statistics record per idea under `<STATS_ROOT>/<idea-id>_stats.json`, plus a human-readable `<idea-id>_timeline.log`. Every requested paper, dataset, code run, table, figure, review, log, and compiled PDF stays under its idea folder.

## Mandatory Preflight Gate

Do not begin paper drafting, data construction, or large GPU jobs until all items below pass:

1. The idea has a concrete problem, testable claim, closest-work difference, data route, metric definition, baseline plan, and feasible method.
2. A recent literature check covers at least the two most recent years and verifies the closest works through primary sources.
3. The dataset is acquired, scriptable, or explicitly approved as a bounded collection task. Licenses, splits, leakage controls, storage, and sample size are known.
4. Every metric has a gold source, computation rule, and human/automatic validation plan.
5. A pilot establishes that the proposed method and baselines can run under the available hardware.
6. Ethics, PII, human annotation, and model-release constraints are recorded.
7. Available accelerators and co-resident jobs are included in the execution plan, with rules that protect other users' work.

If any gate fails, rewrite the idea/data/metric plan and repeat. Do not compensate with paper prose.

When the project contains prior drafts or ideas from multiple agents, read
`references/portfolio-idea-synthesis.md` before Phase 0. Build the portfolio table,
trace reused assets, remove overlapping claims, and select or rewrite one route per
idea before allocating GPU time. This synthesis layer is required for any number of
candidate ideas and is independent of the folder names.

## ReAct Execution

Run each phase as:

```text
Reason: state the current claim, evidence gap, and next decision.
Act: perform the smallest decisive search, edit, data check, code run, or review.
Observe: inspect the actual artifact, metric, error, or reviewer finding.
Revise: update the idea, method, data, experiment, or claim.
```

Defaults unless the user sets stricter limits:

- idea/data rewrite: at most 5 rounds;
- experiment/method correction: at most 8 rounds;
- mock-review correction: at most 4 rounds.

Stop a loop when its gate passes or when no new observation can change the decision. Save the blocker and current artifacts instead of looping without progress.

## Phase 0: Pre-execution Optimization

Reconcile the idea with its likely data, metrics, baselines, compute, and venue. Write `logs/preflight.md` containing:

- final problem statement and claim;
- closest work and novelty boundary;
- dataset sources, license, expected size, split unit, leakage risks;
- metric formulas, gold source, and failure modes;
- baseline matrix and minimum decisive experiment;
- GPU and storage plan;
- ethics and artifact-release plan;
- pass/revise/block decision.

Read `references/idea-and-data-gate.md` before this phase.

If sibling idea folders exist, also produce `logs/idea_portfolio.tsv`,
`logs/idea_lineage.jsonl`, and `logs/portfolio_decision.md`. A prior draft is an
input to review, not evidence. Reuse data, metrics, or baselines only after checking
their source, license, and claim fit.

## Phase 1: Idea Review Agent

Run a strict idea review rather than an encouraging summary. Search recent top-venue literature with public-safe queries. Inspect primary sources before asserting overlap. Rewrite the idea when data acquisition, metric clarity, method feasibility, or contribution validity fails.

Produce:

```text
logs/idea_review_round_<n>.md
logs/literature_evidence.jsonl
idea_optimized.md
```

The idea is not ready for paper execution until the review says
`accept-to-develop` or an equivalent explicit pass. Use
`references/idea-lab.md` for the review criteria and
`references/idea-and-data-gate.md` for the pass condition. Literature evidence
must come from primary sources.

## Phase 2: ACL Draft and Data Construction

Use the bundled official ACL template in `assets/acl-style-files-master/`; do not
download a replacement unless the user explicitly asks to refresh it. Prepare the
paper directory with:

```bash
python3 scripts/setup_acl_template.py --target <idea-dir>/paper --engine latex
```

Use `--engine lualatex` only when the paper needs XeLaTeX/LuaLaTeX. The script
copies the style dependencies and creates `paper/main.tex`; it refuses to overwrite
existing files unless `--force` is explicit. In review mode, write Related Work and
Method only after the preflight gate passes. In parallel, implement deterministic
data preparation with:

- source manifest and licenses;
- train/dev/test split code and actual split counts;
- leakage checks;
- annotation protocol and audit samples;
- dataset card and checksum;
- a small smoke sample that proves the pipeline runs end to end.

Produce the relevant LaTeX files, `data/dataset_card.md`,
`data/splits.json`, and `logs/data_build.log`. Use
`../acl-paper-writing/SKILL.md` for manuscript prose and
`references/experiment-loop.md` for the dataset/metric protocol.

Before drafting, allocate section-level word budgets from
`references/acl-paper-contract.md` section 2.1: Abstract 150-250, Introduction
800-1,000, Related Work 500-700, Method 1,000-1,500, Experiments 1,000-1,500,
and Conclusion 150-200, with roughly 30-50 verified references. Treat these as
drafting targets for an 8-page ACL long paper, not as replacements for the live
official page and template rules.

## Phase 3: Feedback Iteration and GPU Execution

Implement baselines, ablations, robustness checks, and the proposed method. Run real experiments, not fabricated placeholders. Compare complete configurations only. If results contradict the Method, revise the Method and rerun affected experiments; if results contradict the claimed contribution, narrow or reframe the claim.

Required before leaving this phase:

- primary metrics computed from real outputs;
- strong and simple baselines;
- ablations that isolate the mechanism;
- at least one decisive test distinguishing the method from the closest alternative;
- error analysis and uncertainty where applicable;
- complete commands, seeds, environment, and run logs.

Use the available accelerators and follow `references/gpu-orchestration.md`;
plan launches with `scripts/gpu_plan.py`. Never terminate another user's
process. If a co-resident job yields at launch, account for that behavior
explicitly; cap allocation only against a fixed occupant.

### Optional program-driven fixed-budget mode

For a single-GPU model-training loop with one editable file and a fixed
wall-clock budget, read `references/program-driven-research.md`, start the
human-owned program from `assets/program.md.template`, and use
`assets/program-driven-contract.example.yaml`. The contract adds
`program_file`, `editable_paths`, `readonly_paths`, `fixed_budget_seconds`, and
`budget_tolerance_seconds`; `scripts/metric_loop.py` rejects read-only edits
and reverts runs outside the budget window. This is an optional model-research
accelerator, not a replacement for the normal ACL experiment design.

Write the experiments section only after the results and Method agree.

## Phase 4: Tables and Figures

Create 3-4 result tables and 2-3 result figures sized to the ACL column or full width. Tables and figures must be derived from the same final result artifacts and must not contradict each other.

Send the method description and verified tables to [acl-paper-figures](../acl-paper-figures/SKILL.md). For a full manuscript place a distinct teaser near the Introduction and framework near the Method. Choose result plots by the research question. If a redraw of all figures is requested, include the existing pair.

Adapt [the figure plan](assets/figure-spec.example.yaml) and [the claim map](assets/paper-claim-map.example.yaml) to this run. Replace example claims and paths with actual evidence. Run the figure-spec and claim-map checks described in the figure and claim references. Return supported claims, final figure paths, captions and run IDs to writing.

Store:

```text
tables/source/*.csv
tables/final/*.tex
figures/source/*
figures/final/*.pdf
```

## Phase 5: Paper Completion and Citation Audit

Reverse-update Related Work from the final Method and results. Then write Introduction, Abstract, and Conclusion in that order. Incorporate only the strongest supported contribution.

Reconcile the section word budgets before final polishing. The Abstract should
state context, method, and validated result; the Introduction should make the
gap and roughly three contributions explicit; the Conclusion should summarize
the result and defer detailed limitations to the required Limitations section.

Audit citations by reading each cited work or an authoritative primary record. Verify:

- author list, title, venue, year, pages, DOI/URL;
- claim-to-source support;
- no hallucinated or duplicate reference;
- contemporaneous work and concurrent submissions.

Produce `reviews/citation_audit.csv` and a verified `paper/refs.bib`. Run
`scripts/check_citation_audit.py` and `scripts/check_claim_map.py` for the
mechanical checks, then verify claim support against primary sources.

## Phase 6: Compile, Mock Review, and Page Gate

Compile the ACL PDF from the bundled template's `main.tex` (initially copied from
`acl_latex.tex` or `acl_lualatex.tex`). Check page count, Limitations, anonymity,
references, appendices, fonts, tables, figures, and artifact links. Run a strict
ACL mock review for at least two rounds; fix the top three rejection risks each
round and stop when the manuscript passes or a genuine blocker remains.

The page gate is exact. An ACL long paper has exactly 8 pages of main content
before References; an ACL short paper has exactly 4. References and appendices are
excluded from this count. A 6- or 7-page body is under-developed for this project
and must gain substantive related work, method, results, or analysis rather than
padding. A 9-page body must be compressed without removing required evidence. The
last body page must contain real text or a figure/table, not an orphaned line.

If the system TeX installation lacks a bundled package, `tectonic -X compile
main.tex` can resolve it from the Tectonic bundle. Record the engine and package
resolution in the build log.

Final artifacts must include:

```text
paper/main.pdf
paper/source archive
code archive
data artifact or reproducible acquisition scripts
figures and tables
reviews/mock_review_round_<n>.md
reviews/arr_compliance.md
reviews/responsible_nlp_checklist.md
logs/arr_readiness.json
reviews/arr_readiness.md
artifacts/README.md
stats JSON and timeline
```

Read `references/acl-paper-contract.md` and `references/react-and-review.md`
before final review. Use `../acl-paper-refinement/SKILL.md` for the final
evidence-and-package pass.

## Phase 7: ARR Readiness Report

This phase is mandatory after the page gate and before declaring the paper
complete. It is a read-only readiness check, not a prose-polish step and not a
submission action.

1. Read `references/arr-submission-compliance.md` and refresh the live ACL/ARR
   call for the target cycle.
2. Start `reviews/arr_compliance.md` from
   `assets/arr-compliance-template.md`. Complete pass/fail entries for required
   structure, the Responsible NLP Checklist, AI-assistance disclosure, citation
   integrity, anonymity, originality/concurrent submissions, service
   contributors, and resubmission status. The file must end with `Verdict: PASS`.
3. Complete `reviews/responsible_nlp_checklist.md` and keep it consistent with
   the dataset card, splits, logs, and release scope.
4. Run the fail-closed ARR readiness check:

```bash
python3 scripts/check_arr_readiness.py --root <idea-dir> --paper-type long
```

The gate enforces exactly 8 body pages before References, a substantive last
body page, Limitations before References, one canonical PDF, the ARR report, the
Responsible NLP checklist, the citation audit, and `paper/refs.bib`. It writes
`logs/arr_readiness.json` and `reviews/arr_readiness.md`. The verdict is either
`READY_FOR_ARR_SUBMISSION` (tell the author: you can take it to ARR) or
`NEEDS_REVISION` (tell the author: continue revising). A non-ready verdict
blocks the run.

5. Resolve every desk-reject risk, then return the readiness report to the
   author. The skill never submits, uploads, or contacts OpenReview/ARR; the
   author makes the submission decision.

## Statistics and Logging

When exact token totals are a required deliverable, establish a usage-aware model wrapper or exported provider logs before Phase 0. Do not start a run that cannot satisfy this requirement. Record prompt and completion usage for every lifecycle call. If the host cannot expose usage, mark the run blocked rather than fabricating counts. Record wall-clock time, stage durations, GPU utilization, memory, commands, run IDs, and artifact paths.

Use `scripts/init_idea_run.py` to create the output skeleton,
`scripts/setup_acl_template.py` to install the bundled ACL template into the paper
directory, `scripts/gpu_status.py` to inspect devices, `scripts/gpu_plan.py` to plan
full-utilization co-resident launches, `scripts/token_ledger.py` to record per-call
usage and aggregate exact token totals, and `scripts/record_stats.py` to update the
canonical stats file. `scripts/check_arr_readiness.py` is the read-only
page/ARR readiness report. When exact token totals are required, a run that
cannot account for them is blocked, not estimated. Read
`references/stats-and-logging.md`.

`scripts/check_acl_quality.py` is the broader artifact gate: it checks the
compiled PDF, body-page target, literature evidence, claim map, data and figure
provenance, and appendix linkage. Add `--require-derivation` when the paper
makes a formal or mathematical claim.

## Reference Map

Read only the group needed by the current phase.

Control and recovery:

- `references/acl-orchestrator.md`: deterministic phase state and next-hop routing.
- `references/scientific-control-plane.md`: goal/scope/metric/verify/guard control loop.
- `references/run-control.md`: long-run start, resume, heartbeat, budget, and acceptance.
- `references/proactive-research.md`: multi-session agenda and proactive continuation.
- `references/worktree-lab.md`: isolated fork-and-flush experiments.
- `references/autoresearch-retrospective.md`: failure modes and recovery lessons.

Idea and data:

- `references/idea-and-data-gate.md`: preflight, data readiness, metric, and pilot gate.
- `references/idea-lab.md`: gap analysis, candidates, novelty, and worthiness.
- `references/portfolio-idea-synthesis.md`: multi-idea comparison and lineage.
- `references/ideascientist-integration.md`: underspecified-input to researchable-idea bridge.

Execution and evidence:

- `references/experiment-loop.md`: bounded metric-improvement loop.
- `references/program-driven-research.md`: optional single-GPU,
  program-driven, fixed-budget experiment mode adapted from
  `karpathy/autoresearch`.
- `references/gpu-orchestration.md`: accelerator scheduling, co-residency, and telemetry.
- `references/stats-and-logging.md`: canonical statistics and provenance.
- `references/math-derivation.md`: formal derivation and executable math checks.

Writing:

- `references/acl-paper-contract.md`: ACL/ARR structure, tables, figures, and artifacts.
- `references/claim-and-style.md`: claim calibration and style gate.
- `references/section-by-section-authoring.md`: section order and evidence mapping.
- `references/prose-quality.md`: local prose standard.
- `references/venue-patterns.md`: venue and section patterns.
- `references/appendix-contract.md`: appendix coverage and body linkage.
- `references/figure-contract.md`: figure plan, source, and verification contract.

Review and submission:

- `references/react-and-review.md`: ReAct iteration and mock-review protocol.
- `references/arr-submission-compliance.md`: ARR desk-reject, exactly-8-page
  long-paper readiness, checklist, disclosure, and service-contributor rules.

Companions and assets:

- `../acl-paper-writing/SKILL.md`: ACL/ARR drafting and draft checks.
- `../acl-paper-refinement/SKILL.md`: review triage, claim alignment, gates, and package.
- `../acl-data-collection/SKILL.md`: bounded Apify collection for ACL datasets.
- `assets/acl-style-files-master/`: bundled official ACL LaTeX style files.
- `assets/experiment-contract.example.yaml`: experiment search/acceptance contract.
- `assets/program-driven-contract.example.yaml`: fixed-budget program contract.
- `assets/program.md.template`: human-owned research-org template.
- `assets/derivation-spec.example.yaml`: derivation, assumptions, checks, and paper map.
- `assets/idea-lab.example.yaml`: Idea Lab report schema.
- `assets/ideas-manifest.example.yaml`: optional ordered idea manifest.
