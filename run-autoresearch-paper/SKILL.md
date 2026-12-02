---
name: run-autoresearch-paper
description: "Run an end-to-end autoresearch pipeline for any supplied research idea and turn it into a validated ACL long paper. Use when the user asks to review and optimize an idea, prepare data and metrics before execution, implement experiments, saturate all available GPUs including a co-resident gpu_busy.py job, generate tables and figures, write ACL LaTeX, audit citations, run mock-review ReAct loops, compile a PDF, and record token and wall-clock statistics."
metadata:
  ccf_skill_controls:
    handoff_question_mode: partial
    respect_session_denylists: true
    protect_idea_scope_in_writing: true
    private_material_safety: moderate
    shared_controls: ../ccf-common/references/
---

# Run Autoresearch Paper

Turn one or more user-supplied ideas into complete, experimentally validated ACL long papers. Optimize the idea, data plan, metrics, and compute plan before writing experiments or running large jobs. Never invent results, citations, or SOTA claims.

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
7. Both available GPUs are included in the execution plan, with coexistence rules for existing jobs.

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

The idea is not ready for paper execution until the review says `accept-to-develop` or an equivalent explicit pass. Use `ccf-idea-reviewer` for idea judgment and `ccf-literature-searcher` or `ccf-literature-monitor` for evidence.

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

Produce the relevant LaTeX files, `data/dataset_card.md`, `data/splits.json`, and `logs/data_build.log`. Use `ccf-paper-writer` for manuscript prose and `ccf-experiment-designer` for dataset/metric protocol.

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

Use both available GPUs and follow `references/gpu-orchestration.md`; plan launches with `scripts/gpu_plan.py`. Never terminate another user's process. A yielding neighbor such as `gpu_busy.py` releases its CUDA context when our job starts, so plan near-full capacity there and let it back off; cap our allocation only against a fixed occupant.

Write the experiments section only after the results and Method agree.

## Phase 4: Tables and Figures

Create 3-4 single-column result tables and 2-3 single-column result figures unless the venue or page budget requires fewer. Tables and figures must be derived from the same final result artifacts and must not contradict each other.

Generate a teaser and a method framework figure when the user supplies an image prompt and style references. Route to the supplied prompt file's API or the available `imagegen` skill. The prompt file may contain API keys: read them at runtime only and never persist credentials into the skill, logs, or artifacts. Read the prompt file before invoking the image tool. Verify all labels, arrows, entities, and numbers against the Method; the figures are explanatory artifacts, not invented evidence.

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

Produce `reviews/citation_audit.csv` and a verified `paper/refs.bib`. Use `ccf-integrity-auditor` for citation/claim checks.

## Phase 6: Compile, Mock Review, and Final Gate

Compile the ACL PDF from the bundled template's `main.tex` (initially copied from
`acl_latex.tex` or `acl_lualatex.tex`). Check page count, Limitations, anonymity,
references, appendices, fonts, tables, figures, and artifact links. Run a strict
ACL mock review; fix the top three rejection risks and repeat until the manuscript
passes or a genuine blocker remains.

Final artifacts must include:

```text
paper/main.pdf
paper/source archive
code archive
data artifact or reproducible acquisition scripts
figures and tables
reviews/mock_review_round_<n>.md
artifacts/README.md
stats JSON and timeline
```

Read `references/acl-paper-contract.md` and `references/react-and-review.md` before final review. Use `ccf-paper-reviewer` and `ccf-submission-checker`. Complete `references/arr-submission-compliance.md` and write `reviews/arr_compliance.md` (Responsible NLP Checklist, AI-assistance disclosure, citation integrity, anonymity, topic area/contribution type, and service-contributor plan); clear every desk-reject risk before declaring completion.

## Statistics and Logging

When exact token totals are a required deliverable, establish a usage-aware model wrapper or exported provider logs before Phase 0. Do not start a run that cannot satisfy this requirement. Record prompt and completion usage for every lifecycle call. If the host cannot expose usage, mark the run blocked rather than fabricating counts. Record wall-clock time, stage durations, GPU utilization, memory, commands, run IDs, and artifact paths.

Use `scripts/init_idea_run.py` to create the output skeleton,
`scripts/setup_acl_template.py` to install the bundled ACL template into the paper
directory, `scripts/gpu_status.py` to inspect devices, `scripts/gpu_plan.py` to plan
full-utilization co-resident launches, `scripts/token_ledger.py` to record per-call
usage and aggregate exact token totals, and `scripts/record_stats.py` to update the
canonical stats file. A run that cannot account tokens is blocked, not estimated.
Read `references/stats-and-logging.md`.

## References

- `references/idea-and-data-gate.md`: preflight, idea review, dataset readiness, and metric gate.
- `references/gpu-orchestration.md`: both-GPU scheduling, co-resident jobs, saturation, and telemetry.
- `references/acl-paper-contract.md`: ACL/ARR paper structure, limitations, tables, figures, and artifacts.
- `references/react-and-review.md`: iteration limits, mock-review protocol, and stopping rules.
- `references/stats-and-logging.md`: statistics schema and provenance.
- `references/arr-submission-compliance.md`: ARR desk-reject avoidance, checklist, AI disclosure, service contributor, and resubmission rules.
- `assets/acl-style-files-master/`: bundled official ACL LaTeX style files and examples.
- `assets/ideas-manifest.example.yaml`: optional ordered manifest.
