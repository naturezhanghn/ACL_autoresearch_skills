---
name: acl-autoresearch
description: "Run an end-to-end autoresearch pipeline for a supplied research idea and turn it into a validated exactly-8-page ACL long paper. Use when the user asks to review and optimize an idea, prepare data and metrics before execution, implement experiments, plan available accelerators and co-resident jobs, generate tables and figures, write ACL LaTeX, audit citations, run mock-review ReAct loops, compile a PDF, produce an ARR readiness report for the author, and record token and wall-clock statistics."
---

# ACL Autoresearch

Turn one or more user-supplied ideas into complete, experimentally validated ACL long papers. Optimize the idea, data plan, metrics, and compute plan before writing experiments or running large jobs. Never invent results, citations, or SOTA claims.

## Companion Skills

This package has four ACL-adapted companion skills:

- Use `acl-paper-figures` for concept figures, dataset analyses and measured result plots.
- Use `acl-paper-writing` to develop the argument, draft sections and integrate figure captions from the evidence map.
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

Resolve artifact paths from the working project. Record resource requirements for the chosen experiment.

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

Write one final statistics record per idea under `<STATS_ROOT>/<idea-id>_stats.json`, plus a human-readable `<idea-id>_timeline.log`. Keep each paper’s data, code, logs, tables, figures and working PDF together; record any shared external data or compute dependencies.

## Choose the starting evidence

For a new idea, identify the target population, closest comparison, observable outcome, split unit, metric and evidence that would change the conclusion. Inspect a bounded sample and build the pilot inputs during preflight. Commit to full acquisition or expensive runs after the design, permissions and pilot support that decision. Record a failed pilot and repair the specific prerequisite.

For an existing project, locate its working main file, released data version, result ledger and current PDF. Preserve its build command and release snapshot. Reuse accepted evidence that still applies. A changed split or metric reopens the affected comparisons; a wording edit reopens the sentence, supporting source and affected cross-references. Route a manuscript-only request to the appropriate specialist.

Use `references/portfolio-idea-synthesis.md` when choosing between competing ideas or combining overlapping work. A collection of unrelated manuscripts can be revised one paper at a time.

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

If comparing related ideas in a portfolio, also produce `logs/idea_portfolio.tsv`,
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

For a new manuscript, use the bundled official ACL template in `assets/acl-style-files-master/`; do not
download a replacement unless the user explicitly asks to refresh it. Prepare the
paper directory with:

```bash
python3 scripts/setup_acl_template.py --target <idea-dir>/paper --engine latex
```

Use `--engine lualatex` for LuaLaTeX projects. The script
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

Record the baseline before changing the method. Use development evidence to choose among candidates and keep the budget, split and evaluator comparable. Confirm the frozen candidate against the baseline on held-out units and record differences, uncertainty and failed checks. Hand the confirmed run IDs to figures and writing. See [the bounded experiment protocol](references/experiment-loop.md).

Required before leaving this phase:

- primary metrics computed from real outputs;
- strong and simple baselines;
- ablations that isolate the mechanism;
- at least one decisive test distinguishing the method from the closest alternative;
- error analysis and uncertainty where applicable;
- complete commands, seeds, environment, and run logs.

For experiments that need accelerators, follow `references/gpu-orchestration.md`;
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

Select the comparisons the reader needs to judge the main claim. Use a table for exact values and a plot for patterns or uncertainty. Tables and figures must be derived from the same final result artifacts and must not contradict each other.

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
gap and supported contributions explicit; the Conclusion should summarize
the result and defer detailed limitations to the required Limitations section.

Audit citations by reading each cited work or an authoritative primary record. Verify:

- author list, title, venue, year, pages, DOI/URL;
- claim-to-source support;
- no hallucinated or duplicate reference;
- contemporaneous work and concurrent submissions.

Produce `reviews/citation_audit.csv` and verify the bibliography loaded by the working manuscript. Run
`scripts/check_citation_audit.py` and `scripts/check_claim_map.py` for the
mechanical checks, then verify claim support against primary sources.

### Mandatory before the first idea-to-paper delivery

For every new long paper, return to the approved research motivation after drafting. Apply the [first-delivery revision procedure](references/section-by-section-authoring.md#first-delivery-revision) to the working manuscript: edit every paragraph and sentence for its role in the argument, reconcile every table with its evidence and interpretation, then compile and fill both columns of page eight with substantive content. The first PDF offered to the user, including a draft for author review, must pass `scripts/check_arr_readiness.py --root <idea-dir> --first-delivery`. Until it passes, continue revising or report the specific blocker. Refresh the review after any later mock-review or layout edits.

## Phase 6: Compile, Mock Review, and Page Gate

Compile the working main document with its established build command. Use the bundled template for a new project. Check page count, Limitations, anonymity,
references, appendices, fonts, tables, figures, and artifact links. Run a strict
ACL mock review for at least two rounds; fix the top three rejection risks each
round. Record each decision against the current PDF. A method finding reopens the pilot and affected experiments. Rebuild figures and text from those results, then have the revised paper reviewed again. Continue until the central contribution and evidence withstand review with all material findings closed, or report a concrete blocker. Follow the numbered decision format in [the feedback protocol](references/react-and-review.md).

The page gate is exact. This project targets eight body pages for a long paper and four for a short paper before References. References and appendices are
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
reviews/mock_review_round_<n>.md and matching .json decision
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
complete. It is a manuscript-preserving readiness check, not a prose-polish step and not a
submission action.

1. Read `references/arr-submission-compliance.md` and refresh the live ACL/ARR
   call for the target cycle.
2. Start `reviews/arr_compliance.md` from
   `assets/arr-compliance-template.md`. Complete pass/fail entries for required
   structure, the Responsible NLP Checklist, AI-assistance disclosure, citation
   integrity, anonymity, originality/concurrent submissions, service
   contributors, and resubmission status. Record `Verdict: PASS` only after every applicable item has evidence. Record unresolved author declarations as blocking items.
3. Complete `reviews/responsible_nlp_checklist.md` and keep it consistent with
   the dataset card, splits, logs, and release scope.
4. Run the fail-closed ARR readiness check:

```bash
python3 scripts/check_arr_readiness.py --root <idea-dir> --paper-type long
```

For a long paper the gate enforces 8 body pages before References, a substantive last
body page, Limitations before References, one canonical PDF, the ARR report, the
Responsible NLP checklist, the citation audit, and the active bibliography. It writes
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
canonical stats file. `scripts/check_arr_readiness.py` writes the local page/ARR readiness report. When exact token totals are required, a run that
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
