---
name: run-autoresearch-paper
description: "Run, repair, and audit self-contained autoresearch pipelines for ACL long papers. Use for a complete idea, a rough or unfinished idea, a topic with no idea, or a read-only artifact audit. Covers IdeaScientist-assisted ideation, literature and data provenance, mathematical derivation, real experiments, figures, citation audit, mock review, PDF/artifact compliance, and exact token/time statistics."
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
RESEARCH_STATE      optional durable agenda; default: <idea-dir>/logs/research_state.json
IDEA_RESOLVER       optional IdeaScientist checkout or local ideation adapter
MODEL_ROUTING       optional provider/checkpoint routing YAML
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
During manuscript construction, keep `logs/section_authoring.jsonl` as the section/subsection ledger required by the section-by-section authoring contract.

## Input resolution before Phase 0

Classify the input as a complete idea, a rough or unfinished idea, or a topic.
Write `logs/idea_resolution/input_classification.json` before literature search.
For a rough idea, preserve its intended problem and repair missing gap,
mechanism, data, metric, formalization, and falsification fields. For a topic,
run `scripts/ideascientist_bridge.py` with
`references/ideascientist-integration.md` and
`assets/ideascientist-config.example.yaml`. Keep all candidates and rejection
reasons, select one candidate only after the ACL Idea Lab gate, and then rerun
the full-text novelty review. IdeaScientist's score or `survive` label is a
routing signal, never an acceptance decision.

If an upstream checkout is unavailable, use the local Idea Lab with the same
staged gap-finder, mechanism proposer, report writer, and adversarial review
roles. A topic run cannot enter pilot with an empty or merely descriptive idea.

Resolve chat, review, embedding, reranking, and image providers at runtime from
`MODEL_ROUTING` and environment variables. A local checkpoint must be served by
an OpenAI-compatible endpoint before it can be used for chat or embeddings.
Never log credentials. Read `references/ideascientist-integration.md` before
choosing an upstream or local route.

## Automation Layers and Control Plane

Use the three layers for different scopes; never collapse them into one
paper-quality score.

1. **Experiment metric loop** — `scripts/metric_loop.py`. Use only for a
   measurable experimental sub-goal (implementation, metric, error count).
   It enforces Scope, commits before Verify, runs Guard, keeps a real
   improvement, reverts everything else, and logs TSV. Read
   `references/experiment-loop.md`.
2. **ACL research orchestrator** — `scripts/acl_orchestrator.py`. Use to route
   idea/data/pilot/experiment/paper/citation/review/submission gates and track
   `units_remaining`. It proposes the next gate; it does not edit code, papers,
   or citations. Read `references/acl-orchestrator.md`.
3. **Worktree lab** — `scripts/worktree_lab.py`. Use when a metric loop
   plateaus and several genuinely different experiments can run under the same
   frozen protocol. It prepares Git worktrees and branch briefs; it does not
   spawn agents, merge winners, push, or delete branches. Read
   `references/worktree-lab.md`.

Across those layers, use one **scientific control plane**:

- `assets/experiment-contract.example.yaml` and `schemas/experiment_contract.schema.json`
  define the shared contract;
- `scripts/experiment_contract.py` validates or normalizes it;
- `scripts/scientific_regression.py` blocks candidate regressions and changed
  split/evaluator invariants;
- `scripts/evals_analyzer.py` reads the loop TSV for plateau, velocity, and
  failure patterns;
- `acl_orchestrator.py` and `metric_loop.py` write `handoff.json` for the next
  stage.

Read `references/scientific-control-plane.md` before changing any contract or
schedule. The search metric and acceptance metric remain separate. `STABLE`,
`DONE`, and a zero `units_remaining` count are evidence-routing states, not
permission to submit.
When a `success_predicate` exists, `DONE` also requires
`predicate_status: met`; `pending` or `not_met` routes back to `verify`.

The scientific acceptance chain is:

```text
Verify signal -> Guard -> independent holdout/adversarial check -> regression ->
claim audit -> independent review -> human release decision
```

An improved search metric is not a result claim. A green Guard is not proof of
behavior preservation. `units_remaining = 0` is not permission to submit.

## Optional Proactive Research Profile

For multi-session or multi-candidate work, add the optional research-agenda
layer above the metric loop. It decides whether an experiment, dataset, or
claim is worth pursuing before resources are spent. Read
`references/proactive-research.md`.

Keep four questions explicit:

1. Is the gap real and is the closest work checked?
2. Will the result change a research decision enough to justify its cost?
3. Are the data, metric, baseline, and pilot ready now?
4. Is the action licensed, safe, budgeted, and within the granted authority?

Use `scripts/research_agenda.py`:

```bash
python3 scripts/research_agenda.py init \
  --state logs/research_state.json \
  --config assets/research-agenda.example.yaml \
  --goal "<standing research goal>"
python3 scripts/research_agenda.py propose --state logs/research_state.json ...
python3 scripts/research_agenda.py arbitrate --state logs/research_state.json --id Q1
python3 scripts/research_agenda.py record --state logs/research_state.json --id Q1 ...
python3 scripts/research_agenda.py status --state logs/research_state.json
```

The state contract is `assets/research-agenda.example.yaml` plus
`schemas/research_agenda.schema.json`.

The decision vocabulary is `act / prepare / ask / defer / silence / abort`.
`silence` is valid when expected evidence gain is too low. A ranked agenda item
is not permission to act. A0–A2 actions may auto-proceed only inside approved
scope and budget; A3 external effects require explicit approval and an approval
reference; A4 irreversible/public/submission actions remain hard human gates.

This profile adds durable research state, experiment-worthiness arbitration,
action authority, and belief updates. It does not duplicate the metric loop,
orchestrator, or paper pipeline, and it does not implement a general six-capacity
proactive agent.

## Research Run Control

Long runs use `scripts/run_state.py` to separate execution from acceptance:

```text
pending → running → done
                    ├─→ accepted
                    └─→ failed / blocked
skipped
```

`done` means the artifact exists. `accepted` means an independent deterministic,
cross-family, or human gate recorded a verdict and trace. A same-family review
may guide revision, but it is provisional and cannot mark a phase accepted.
`done`-but-unaccepted phases are audited again on resume.

```bash
python3 scripts/run_state.py start \
  --state logs/runs/run-001.json --root . --run-id run-001 \
  --phases "idea_review,data_gate,pilot,experiment,analysis,paper_gate,citation_audit,independent_review,submission_prep"
python3 scripts/run_state.py resume --state logs/runs/run-001.json
```

Record stage evidence with `scripts/stage_gate.py`; missing evidence or a
missing artifact blocks the run. Validate GT provenance and metric result files
with `scripts/experiment_integrity.py` before using results as paper evidence.
Use `provider_probe.py`, `budget_guard.py`, and `watchdog.py` to fail closed on
provider drift, budget overruns, and stale runs.

The default `auto_proceed: true` makes ordinary checkpoints non-blocking:
report, record, and continue in the same turn. Only explicit cost, ethics,
irreversible-action, or user-requested checkpoints may block. Do not implement
auto-proceed as “ask and continue if the user is silent.”

Keep the workflow as one owning ACL skill. Stage logic stays in local scripts
and references; do not split every stage into an implicitly discoverable skill.
Integrity warnings and provisional verdicts stay in logs and gate artifacts;
they do not become defensive prose in the paper.

## Operating Modes

Select the mode from the request before taking action:

- **run**: build one or more papers from ideas. This is the only mode that may
  construct data or launch GPU experiments.
- **audit**: inspect existing artifacts read-only. Validate PDF readability,
  section/page budgets, tables/figures, citation audit, reviews, stats, and
  archives. Never run a new experiment just because a metric is missing.
- **compare**: freeze one `audit_snapshot.json`, compare completed artifacts on
  the same fields, and keep `draft`, `pilot`, `artifact-pass`, and `submission-ready`
  distinct. Do not edit the compared papers.
- **report**: read audit/compare JSON and produce a report. Every number must cite
  a snapshot path and field; missing token or price data is `unavailable`, never zero.

Before an audit or cross-paper comparison, create a read-only snapshot:

```bash
python3 scripts/audit_snapshot.py --root <IDEAS_ROOT> --output <AUDIT_SNAPSHOT>
```

## Scope Boundary

This skill is an independent ACL AutoResearch workflow. Its local references
define idea review, experiment design, prose quality, citation integrity, mock
review, and ARR compliance; do not require an external CCF or Nature skill for
those stages. Keep ACL venue and template rules authoritative, and keep the
paper's claims tied to the artifacts produced by this pipeline.

Read `references/autoresearch-retrospective.md` before auditing a portfolio,
recovering a failed run, or changing a gate after observing a failure. It records
the successful patterns and concrete failure modes from the three supplied reports
and the five-paper local run.

For idea discovery, always use `references/idea-lab.md`: build a knowledge matrix,
classify gaps, generate bounded candidates, verify novelty from full text, and
run an independent proposal review before pilot. This is required for a supplied
idea, a broad direction, or a portfolio, not only for an explicit idea-discovery
request. `check_idea_report.py` blocks
proposals built from fewer than three full-text papers or missing novelty
evidence.

## Mandatory Preflight Gate

Do not begin paper drafting, data construction, or large GPU jobs until all items below pass:

1. The idea has a concrete problem, testable claim, closest-work difference, data route, metric definition, baseline plan, and feasible method. State the search metric and acceptance metric separately, and write a bounded experiment contract when a metric-driven loop is used.
   The idea must also pass the contribution worthiness gate
   (`references/idea-and-data-gate.md` §3.1): a named community decision changes
   if the claim is true, and a negative-result claim overturns a citable belief or
   deployed practice. A self-invented proxy task with no community demand is blocked.
2. A recent literature check covers at least the two most recent years and verifies the closest works through primary sources.
3. The dataset is acquired, scriptable, or explicitly approved as a bounded collection task. Licenses, splits, leakage controls, storage, and sample size are known.
4. Every metric has a gold source, computation rule, and human/automatic validation plan.
5. A pilot establishes that the proposed method and baselines can run under the available hardware.
6. Ethics, PII, human annotation, and model-release constraints are recorded.
7. Every visible GPU is included in the execution plan, with automatic detection of
   co-resident processes, a safe coexistence policy, and a utilization plan that avoids
   leaving available devices idle. The plan must support one or many GPUs; do not assume
   a fixed two-GPU topology.
8. In proactive-profile runs, every new experiment or external action has a recorded
   evidence gain, readiness state, stop condition, authority level, and approval
   reference when required. Both positive and negative outcomes must change an explicit
   research decision.
9. The mathematics is load-bearing and non-decorative. The derivation has a
   non-triviality claim, assumptions, a counterexample or falsifier, a
   formula-to-code map, and an experiment that tests a numerical prediction.
10. The related-work matrix contains at least six full-text records, recent
    coverage, closest-work page evidence, and an independent collision review.
11. The compiled PDF has a measured 7-8 page body and at least 12 measured
    appendix pages. A declared page budget or handwritten validation note cannot
    substitute for PDF measurement.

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

Resolve the input route first. For a topic or rough idea, run the IdeaScientist
bridge or its local staged fallback and write the input-classification,
candidate, provider, and selection artifacts. For a complete idea, still write
the classification and normalized idea, then continue through the same gates.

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

The idea is not ready for paper execution until the review says `accept-to-develop` or an equivalent explicit pass. Run the local review dimensions and evidence record in `references/idea-and-data-gate.md`; do not outsource the judgment to an external skill.

Apply the contribution worthiness gate (`references/idea-and-data-gate.md` §3.1)
before `accept-to-develop`. Require `community_decision`, `worthiness`, and
`venue_contract` on the selected idea; a negative-result/measurement headline also
requires `established_belief` (a citable belief or practice the null overturns).
Do not pre-commit to a negative-result framing before evidence exists, and record
`silence` when neither outcome changes a research decision. `check_idea_report.py`
enforces these fields.

Every new-paper run must write `logs/idea_lab/idea-lab.json` and run
`python3 scripts/check_idea_report.py check --report ... --min-fulltexts 6`.
The candidate cannot enter pilot while the gate is `BLOCKED`.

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

Produce the relevant LaTeX files, `data/dataset_card.md`, `data/splits.json`, and `logs/data_build.log`. Draft prose only through `references/prose-quality.md` and `references/section-by-section-authoring.md`; design the dataset/metric protocol through `references/idea-and-data-gate.md`.

Before drafting, write `logs/claim_map.yaml` from
`assets/paper-claim-map.example.yaml` and read `references/claim-and-style.md`.
Every headline claim points to a saved table, figure, experiment, proof, or
analysis. Run `python3 scripts/check_claim_map.py check --spec logs/claim_map.yaml --root . --strict`.

Every paper must formalize its task and at least one load-bearing quantity
(objective, estimator, bound, mechanism, or metric). Create
`logs/derivation/derivation.yaml` from `assets/derivation-spec.example.yaml` and
read `references/math-derivation.md`. The Method must instantiate the formula and
the Experiments must verify it empirically (§7.1). Run:

```bash
python3 scripts/check_derivation.py check \
  --spec logs/derivation/derivation.yaml --root . --strict
python3 scripts/math_check.py check \
  --spec logs/derivation/checks.yaml \
  --output logs/derivation/checks.json
python3 scripts/check_math_verification.py check \
  --report reviews/math_verification.md --strict
```

The mathematical claim cannot enter the Abstract or Introduction until both
checks are recorded, the derivation has body and Experiments locations, and an
experiment-level verification is saved.

Before drafting, allocate section-level word budgets from
`references/acl-paper-contract.md` section 2.1: Abstract 150-250, Introduction
800-1,000, Related Work 500-700, Method 1,000-1,500, Experiments 1,000-1,500,
and Conclusion 150-200, with roughly 30-50 verified references. Write the main
body to approximately 8 pages, excluding References and Appendix. Treat the
official page limit as the ceiling, not as a target to undershoot. These are
drafting targets for an approximately 8-page ACL long paper, not replacements
for the live official page and template rules.

Ship a substantive appendix of at least 12 pages supporting the body (full
derivations, extended experiments, prompts, data/annotation detail, reproduction);
see `references/acl-paper-contract.md` §2.3. The body must remain self-contained;
the appendix supplements it and never hides an essential claim or method.

Write `logs/appendix_map.json` from `assets/appendix-map.example.yaml` before
drafting the appendix, linking every section to a body claim and real artifacts
(`references/appendix-contract.md`). Validate the plan:

```bash
python3 scripts/check_appendix.py check --map logs/appendix_map.json \
  --claim-map logs/claim_map.yaml --root . --output logs/appendix_gate.json
```

Before setting those targets, read `references/venue-patterns.md` and record
whether the paper targets a main conference, Findings, Industry, or a regional
venue. A main-conference paper needs a reusable construct/task/capability or a
decisive deployment advance; a Findings/resource paper needs honest coverage,
annotation, and bounded-analysis claims. Do not pad a Findings-scoped resource
into a general-method narrative.

Read `references/section-by-section-authoring.md` and `references/prose-quality.md`
before drafting. Write one section or subsection at a time; never emit the whole paper
in one pass and then retrofit evidence.
For each unit: outline the claim and evidence pointers, draft only that unit, run the
numeric/citation checks, count words, apply the prose pass, integrate, and compile the
affected pages. Keep a section ledger and start the next unit only after the current
unit passes or records a concrete blocker.

## Phase 3: Feedback Iteration and GPU Execution

Implement baselines, ablations, robustness checks, and the proposed method. Run real experiments, not fabricated placeholders. Compare complete configurations only. If results contradict the Method, revise the Method and rerun affected experiments; if results contradict the claimed contribution, narrow or reframe the claim.
Use the claim-evidence matrix and smallest sufficient experiment package in
`references/idea-and-data-gate.md`; do not add defensive tests that do not
change a claim or rule out a plausible alternative.

For a metric-bearing implementation or tuning sub-goal, initialize
`scripts/metric_loop.py` after the baseline. The agent makes one scoped change
and calls `run-iteration`; the helper commits, verifies, guards, keeps or
reverts, and logs. Run `finalize` on a held-out set before using the result as
paper evidence. Keep the loop run directory under the idea folder or an
explicit external run root.

Validate the contract first:

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-contract.yaml --require-holdout
python3 scripts/metric_loop.py init \
  --config experiment-contract.yaml --run-dir logs/metric-loop-001
```

After the loop, run `scripts/evals_analyzer.py analyze --tsv
logs/metric-loop-001/results.tsv` and `scripts/scientific_regression.py compare
--spec logs/scientific-regression.yaml`. Use
`scripts/worktree_lab.py schedule` before creating fork branches; record split
and evaluator hashes in the worktree manifest.
Before results enter the paper, run
`scripts/experiment_integrity.py check --spec experiment-integrity.yaml`.

Required before leaving this phase:

- primary metrics computed from real outputs;
- strong and simple baselines;
- ablations that isolate the mechanism;
- at least one decisive test distinguishing the method from the closest alternative;
- error analysis and uncertainty where applicable;
- complete commands, seeds, environment, and run logs.
- at least three training seeds when training variance can change the paper's
  ranking or headline claim; if compute makes this impossible, narrow the claim
  and report the limitation instead of presenting a single run as stable.

Use every available GPU and follow `references/gpu-orchestration.md`; plan launches with
`scripts/gpu_plan.py`. Never terminate another user's process. If a co-resident process
is yielding (for example a monitor that releases its CUDA context), plan near-full
capacity and confirm it backs off in telemetry. If it is fixed, reserve its memory and
run our work alongside it. Keep a queue of shards, baselines, ablations, or evaluation
jobs so GPU capacity is not left idle merely because one job finished. Do not assume a
fixed two-GPU topology.

Write the experiments section only after the results and Method agree.

## Phase 4: Tables and Figures

Create 3-4 single-column result tables and 2-3 single-column result figures, plus
a teaser and a method overview. An intentional full-width `figure*`/`table*` must
be declared in the figure plan; do not label a two-column float single-column.

Read `references/figure-contract.md` before drawing. Write a figure plan with a
brief, facts, and spec; one claim per figure; result figures remain placeholders
until real data exists. Validate the plan with
`python3 scripts/check_figure_spec.py check --spec docs/figure/spec.yaml --root .`.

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
Apply `references/prose-quality.md` to each of these units; do not add a new result or a defensive limitation paragraph while integrating.
Use `references/claim-and-style.md` to keep the Abstract/Introduction at the
strongest supported wording and to assign headline, supporting, and table-only
numbers. Run `python3 scripts/check_draft_style.py check <files>` as a warning
system, not a quality score.

Use the same section-by-section loop for the reverse update: write and verify one
subsection at a time, then recompile and check cross-section terminology and counts.
Do not regenerate the entire manuscript as a single response.

Reconcile the section word budgets before final polishing. The Abstract should
state context, method, and validated result; the Introduction should make the
gap and roughly three contributions explicit; the Conclusion should summarize
the result and defer detailed limitations to the required Limitations section.

Audit citations by reading each cited work or an authoritative primary record. Verify:

- author list, title, venue, year, pages, DOI/URL;
- claim-to-source support;
- no hallucinated or duplicate reference;
- contemporaneous work and concurrent submissions.

Produce `reviews/citation_audit.csv` and a verified `paper/refs.bib`. Run the local claim-to-source and metadata audit in `references/acl-paper-contract.md` section 6.

## Phase 6: Compile, Mock Review, and Final Gate

Compile the ACL PDF from the bundled template's `main.tex` (initially copied from
`acl_latex.tex` or `acl_lualatex.tex`). Check page count, Limitations, anonymity,
references, appendices, fonts, tables, figures, and artifact links. Run a strict
ACL mock review; fix the top three rejection risks and repeat until the manuscript
passes or a genuine blocker remains.

Use the review dimensions, statistical audit, and independence rules in
`references/react-and-review.md`. The review is not a prose-polishing pass: it
returns anchored findings and a minimal repair direction.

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

Before declaring `READY_FOR_SUPERVISOR_AUDIT`:

- run `scripts/audit_snapshot.py --root <IDEAS_ROOT> --strict` and resolve every
  `MISSING`, `UNREADABLE`, `INVALID_JSON`, `REVISE`, or inconsistent count;
- verify that the PDF is readable by `pdfinfo` and `pdftotext`;
- verify that abstract, tables, dataset card, stats, and result macros use the same
  final data version;
- separate the method from any oracle, executor, prior, or constructor shortcut;
- record the exact source-license/redistribution decision in the data artifact.
- record `paper/main.tex` hashes in every gate receipt after its last edit; a
  pre-edit PASS cannot validate a changed manuscript.
- run `python3 scripts/check_citation_audit.py check --audit reviews/citation_audit.csv --bib paper/refs.bib --tex paper/main.tex --root .` and require `PASS`.
- run `python3 scripts/check_appendix.py check --map logs/appendix_map.json --claim-map logs/claim_map.yaml --root . --pdf paper/main.pdf --output logs/appendix_gate.json` and require `PASS`.
- run `python3 scripts/check_acl_quality.py --idea-dir . --output logs/acl_quality_gate.json` and require `PASS`.

The strict ACL quality gate is the final scientific stop. It checks full-text
literature evidence, non-decorative theory fields, body/experiment formula
links, acquisition and split manifests, figure audit, claim-linked appendix
coverage, and measured PDF pages. If it fails, the run remains `BLOCKED` or
`REVISE`; it may not emit `READY_FOR_SUPERVISOR_AUDIT`.
- run `python3 scripts/check_appendix.py check --map logs/appendix_map.json --claim-map logs/claim_map.yaml --root . --actual-pages <compiled appendix pages> --output logs/appendix_gate.json` and require `PASS`.

Read `references/acl-paper-contract.md`, `references/prose-quality.md`, and `references/react-and-review.md` before final review. Run the local mock review and ARR checks; complete `references/arr-submission-compliance.md` and write `reviews/arr_compliance.md` (Responsible NLP Checklist, AI-assistance disclosure, citation integrity, anonymity, topic area/contribution type, and service-contributor plan); clear every desk-reject risk before declaring completion.

## Statistics and Logging

When exact token totals are a required deliverable, establish a usage-aware model wrapper or exported provider logs before Phase 0. Do not start a run that cannot satisfy this requirement. Record prompt and completion usage for every lifecycle call. If the host cannot expose usage, mark the run blocked rather than fabricating counts. Record wall-clock time, stage durations, GPU utilization, memory, commands, run IDs, and artifact paths.

Use `scripts/init_idea_run.py` to create the output skeleton,
`scripts/setup_acl_template.py` to install the bundled ACL template into the paper
directory, `scripts/gpu_status.py` to inspect devices, `scripts/gpu_plan.py` to plan
full-utilization co-resident launches, `scripts/token_ledger.py` to record per-call
usage and aggregate exact token totals, and `scripts/record_stats.py` to update the
canonical stats file. A run that cannot account tokens is blocked, not estimated.
Read `references/stats-and-logging.md`.

For routed ACL research phases, use `scripts/acl_orchestrator.py` and persist
`orchestrator-state.json` plus its `handoff.json`. The state tracks the success
predicate, units, pending verification, checkpoints, and blockers. For
plateau-triggered parallel rounds, use `scripts/worktree_lab.py` and require
identical data, seeds, evaluation, Guard, and budgets across branches.
For long runs, `run_state.py` plus `stage_gate.py` is the authoritative
done/accepted ledger. A phase that is only `done` is not submission evidence.

## References

- `references/idea-and-data-gate.md`: preflight, idea review, dataset readiness, and metric gate.
- `references/gpu-orchestration.md`: both-GPU scheduling, co-resident jobs, saturation, and telemetry.
- `references/acl-paper-contract.md`: ACL/ARR paper structure, limitations, tables, figures, and artifacts.
- `references/section-by-section-authoring.md`: eight-part ACL authoring, per-section evidence/citation/word-count loop, and integration gates.
- `references/venue-patterns.md`: 30-paper main/Findings/Industry corpus analysis and section-level venue calibration.
- `references/prose-quality.md`: self-contained ACL prose standard covering claim-first narrative, anti-defensive writing, de-AI editing, and section-specific style.
- `references/react-and-review.md`: iteration limits, mock-review protocol, and stopping rules.
- `references/stats-and-logging.md`: statistics schema and provenance.
- `references/experiment-loop.md`: bounded metric loop, Git keep/revert, Guard, holdout.
- `references/acl-orchestrator.md`: ACL archetypes, units, plateau, and state routing.
- `references/worktree-lab.md`: fresh-context worktrees and fork selection rules.
- `references/scientific-control-plane.md`: unified contract, search/acceptance separation, handoff, regression, evals, and fork scheduling.
- `references/proactive-research.md`: optional research agenda, action authority, experiment-worthiness arbitration, and belief updates.
- `references/run-control.md`: resumable done/accepted states, stage evidence, integrity/provider/budget/watchdog gates, and checkpoint semantics.
- `references/autoresearch-retrospective.md`: observed successes, failure catalogue, anti-oracle/prior gates, and audit repair order.
- `references/idea-lab.md`: knowledge matrix, gap taxonomy, candidate evidence, novelty review, meta-review, and pilot gate.
- `references/claim-and-style.md`: claim ladder, number roles, Abstract/Introduction discipline, and ACL-aware style checks.
- `references/figure-contract.md`: brief/facts/spec, figure types, placeholders, captions, and vector output.
- `references/math-derivation.md`: symbols, assumptions, derivation steps, symbolic/numeric checks, and paper placement.
- `references/appendix-contract.md`: claim-linked >=12-page appendix blueprint, pipeline integration, and fail-closed gate.
- `references/ideascientist-integration.md`: topic/rough-idea resolution, upstream bridge, evidence handoff, and provider routing.
- `references/arr-submission-compliance.md`: ARR desk-reject avoidance, checklist, AI disclosure, service contributor, and resubmission rules.
- `assets/acl-style-files-master/`: bundled official ACL LaTeX style files and examples.
- `assets/ideas-manifest.example.yaml`: optional ordered manifest.
