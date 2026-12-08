# Workflows

This page expands the five skills into executable stages. Each skill's `SKILL.md` is the entry point; scripts live in that skill's `scripts/` directory. Use `python3 -B <script> --help` for exact options.

## Choose the entry from the README

Start a new ACL long paper with `acl-autoresearch`. Give Codex the repository link and the idea. The orchestrator carries the project from the data gate and pilot through experiments, analysis, figures and writing, then audits citations, runs mock review and reports ARR readiness for the 8-page body.

Start an existing paper with review comments in `acl-paper-refinement`. Triage each comment against the active LaTeX sources and saved evidence. Align the claims, revise the affected text or figures, rebuild the manuscript and check its 8-page body. Deliver one final PDF and keep the prior version in the working archive. For a request limited to one specialist task, use the corresponding quick-start command in the [README](../README.md).

## Orchestrator Stages

| Stage | Input from the previous step | Entry point and decision | Output and next step |
|---|---|---|---|
| Intake and recovery | Idea, project directory, or prior receipt | `init_idea_run` initializes; `acl_orchestrator` selects the phase; `run_state` restores progress; `stage_gate` checks evidence | Current phase and missing evidence -> next action |
| Idea and scope | Topic, candidates, or prior plan | `ideascientist_bridge` expands when needed; compare closest work, data access, and falsifiable experiments; `check_idea_report` checks the review | Accepted idea -> data and experiment design; otherwise revise |
| Data preparation | Research object, sources, and split unit | Check licenses, deduplication, and leakage; switch to `acl-data-collection` when new collection is needed | Dataset card, split manifest, and pilot sample -> experiment contract |
| Formalization (when applicable) | Task and metric definitions, assumptions, equations, and implementation | `check_derivation` checks the derivation contract when the paper makes a mathematical claim; `math_check` checks domains, boundaries, and numerics; `check_math_verification` checks the report | Formula-to-code-to-experiment map, or a precise task/metric definition -> method and experiment design |
| Experiment definition | Question, data, metrics, and budget | `experiment_contract` validates the contract; `experiment_integrity` checks gold sources and evaluation wiring; for a single-GPU fixed-budget run use `program-driven-contract.example.yaml` | Runnable pilot; return to data/evaluation on leakage or metric error |
| Scheduling and execution | Pilot, candidate config, and device state | `gpu_status` reads state; `gpu_plan` schedules; `worktree_lab` isolates candidates; `metric_loop` iterates under contract | Config, logs, predictions, and metrics per run -> analysis |
| Program-driven fixed-budget loop | `program.md`, one editable file, read-only evaluation harness, fixed wall-clock budget | `experiment_contract` validates the program contract; `metric_loop` enforces read-only paths and budget tolerance; `evals_analyzer` reads the ledger | Baseline -> keep/discard ledger -> holdout -> analysis |
| Result interpretation | Multiple runs and reference config | `evals_analyzer` finds stalls or failure modes; `scientific_regression` compares candidate and baseline; read with ablations and slices | Keep, rerun, or narrow the claim -> figures and paper |
| Evidence archive | Verified runs, method, and figure plan | `check_figure_spec` checks the figure plan; `check_claim_map` checks claim-to-evidence paths; `acl-paper-figures` renders results | One version of tables, figures, and evidence map -> writing/refinement |
| Writing and citation audit | Figures, evidence map and verified sources | Draft the active sections with `acl-paper-writing`, compile them, and audit each cited claim against its source. Use `check_citation_audit` to verify the audit records. | Compiled draft and citation audit -> mock review |
| Mock review and revision | Compiled draft, citation audit and experiment artifacts | Follow the [mock-review protocol](../acl-autoresearch/references/react-and-review.md). Address the strongest concerns, update affected text or figures and rebuild. | REVISE -> earliest affected method/pilot, experiment or manuscript stage -> independent review again. PASS on the current PDF with findings closed -> final page and ARR checks |
| First delivery from an idea (long paper) | Approved motivation, active manuscript and current PDF | Follow the [editorial pass](../acl-autoresearch/references/section-by-section-authoring.md#first-delivery-revision); revise each passage, sentence and table, then run `check_arr_readiness.py --first-delivery` on the eight-page body. Refresh after edits. | Passed first-delivery check on the reviewed PDF |
| Delivery | Compiled body, review records, and checklist | `check_acl_quality` checks the research artifact; `check_arr_readiness` returns the ARR readiness verdict | Fix list or one final PDF plus the author-facing report |

## Cross-Stage Support

| Trigger | Support | Return to the main flow |
|---|---|---|
| Multiple sessions, candidates, or interruption | `research_agenda` maintains next actions; `watchdog` finds stale heartbeats; `audit_snapshot` records state | Read stage receipts and current artifacts on resume |
| External service or limited budget | `provider_probe` checks availability; `budget_guard` checks budget; `token_ledger` records actual usage | Adjust the run plan when capacity is insufficient |
| End of an iteration | `record_stats` writes statistics; shared `contract_lib` reads and normalizes contracts | Keep the timeline for the next round or closeout |

## Specialist Branches

| Branch | Input -> operation -> output | Reference |
|---|---|---|
| Collection: contract and sources | Research scope -> sources, licenses, release scope, and budget -> collection contract | [Data protocol](../acl-data-collection/references/acl-dataset-protocol.md) |
| Collection: platform execution | Contract -> mode and Actor, small-batch schema/pagination check -> raw snapshot and run ID | [Patterns](../acl-data-collection/references/collection-patterns.md), [Actor index](../acl-data-collection/references/apify/actor-index.md), [Execution notes](../acl-data-collection/references/apify/gotchas.md) |
| Collection: delivery | Snapshot -> normalize, deduplicate, split, leakage check -> dataset card and isolation records | [Collection steps 5-7](../acl-data-collection/SKILL.md) |
| Figures: concept | Phenomenon/contrast -> teaser; method/equations -> framework; `render_concept` creates candidates -> visual check and caption | [Concept workflow](../acl-paper-figures/references/concept-workflow.md) |
| Figures: analysis/results | Data rows, predictions, or metrics -> choose plot by variable and comparison -> `render_data` returns vector output and receipt; qualitative panels use sample IDs | [Plot contract](../acl-paper-figures/references/data-plots.md) |
| Writing: intake and route | Intake form or existing material -> `intake_to_brief` -> contribution, narrative route, and evidence strength | [Intake](../acl-paper-writing/references/intake-form.md), [Routing](../acl-paper-writing/references/routing.md), [Claim calibration](../acl-paper-writing/references/claim-calibration.md) |
| Writing: sections | Evidence map -> outline -> section guide -> sections and captions | [Abstract](../acl-paper-writing/references/abstract.md), [Introduction](../acl-paper-writing/references/introduction.md), [Method](../acl-paper-writing/references/method.md), [Experiments](../acl-paper-writing/references/experiments.md) |
| Writing: checks | Draft and real figures -> `check_draft`, `style_metrics`, `check_figures` -> revise text and figure references | [Writing skill](../acl-paper-writing/SKILL.md) |
| Refinement: triage | Reviews and current paper -> verify each concern, record score changes, bind evidence -> claim/experiment list | [Triage](../acl-paper-refinement/references/review-triage.md), [Evidence ledger](../acl-paper-refinement/references/evidence-ledger.md), [Experiment alignment](../acl-paper-refinement/references/experiment-alignment.md) |
| Refinement: revision | Verified concerns -> rewrite, regenerate, or replace -> compile and check labels/page count; `check_single_pdf` verifies one PDF | [Rewrite](../acl-paper-refinement/references/rewrite-playbook.md), [Figures](../acl-paper-refinement/references/figures.md), [Packaging](../acl-paper-refinement/references/gates-and-packaging.md) |
| Refinement: ARR readiness | Final paper and artifacts -> `check_arr_readiness` -> author-facing verdict | [ARR readiness](../acl-paper-refinement/references/arr-readiness-gate.md) |

## How the experimental loop fits the five skills

The Codex edition of `uditgoenka/autoresearch` provides a bounded software experiment loop. The following mappings apply its checks to an ACL study. [Reviewed upstream edition](https://github.com/uditgoenka/autoresearch/tree/3b18f5e030bb55a46ba4bab3b397e2bf49465cb0/.agents/skills/autoresearch)

| Upstream commands | ACL application |
|---|---|
| `plan`, `autoresearch` | Define one falsifiable comparison, run the baseline, vary one factor, record the guard and keep/discard decision on development data. |
| `probe`, `scenario` | Identify ambiguous sampling rules and plausible failure slices during design. Freeze units and splits at the data gate. |
| `debug`, `fix`, `regression` | Reproduce a suspected failure on the same inputs, repair it in isolation and rerun both sides if the evaluator changed. Record whether larger or smaller is better for each metric. |
| `evals` | Use the ledger to interpret search behavior. Figures and writing take paper-level estimates from the frozen candidate and matched comparison on independent data. |
| `predict`, `reason` | Use alternative explanations to plan a discriminating experiment or review. A reviewer prediction is a hypothesis requiring evidence. |
| `learn`, `ship` | Trace claims to working files and rebuild the delivery package. ACL delivery ends at one final PDF and the author-facing ARR verdict. |
| `improve`, `security` | Product planning and application security have no role in estimating a paper result. The five ACL skills retain their research-specific scope. |

## Example Handoff

A reviewer asks for results by language. Refinement first links the concern to the affected claims. The orchestrator confirms that predictions contain language, gold, model version, and split, then computes per-language metrics with the same inclusion rule and reports each language’s denominator. Figures uses that table and interval definition to choose a comparison plot or slice heatmap. Writing updates the caption and Experiments section. Refinement checks the numbers against the original table and rebuilds the PDF. If a slice lacks real records, the table and caption state the coverage limit.
