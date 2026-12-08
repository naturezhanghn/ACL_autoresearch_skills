# 功能层次与脚本索引

由 tools/build_function_map.py 生成；每个帮助脚本有唯一分支。统计/渲染归绘图技能，章节归写作，意见处理归精修，研究执行与gate归总控。

阶段输入、输出和返回路径见 [workflows.md](workflows.md)；取舍见 [integration.md](integration.md)。

## acl-autoresearch

入口：[SKILL.md](../acl-autoresearch/SKILL.md)；角色：orchestrator；阶段：idea-to-paper。

### 研究状态与恢复

| 实现 | 具体职责 |
|---|---|
| [acl_orchestrator](../acl-autoresearch/scripts/acl_orchestrator.py) | Stateful ACL research orchestrator. |
| [init_idea_run](../acl-autoresearch/scripts/init_idea_run.py) | Create a reusable autoresearch output skeleton and stats record. |
| [run_state](../acl-autoresearch/scripts/run_state.py) | Manage resumable ACL research phases with explicit acceptance receipts. |
| [stage_gate](../acl-autoresearch/scripts/stage_gate.py) | Validate stage evidence and prevent complete-looking but skipped workflows. |
| [research_agenda](../acl-autoresearch/scripts/research_agenda.py) | Maintain durable research state and arbitrate research actions. |
| [watchdog](../acl-autoresearch/scripts/watchdog.py) | Detect stale research runs without making any quality judgment. |
| [audit_snapshot](../acl-autoresearch/scripts/audit_snapshot.py) | Read-only, fail-closed ACL paper/artifact audit. |

### 问题、数据与形式化

| 实现 | 具体职责 |
|---|---|
| [check_idea_report](../acl-autoresearch/scripts/check_idea_report.py) | Validate an ACL Idea Lab report before a candidate is piloted. |
| [ideascientist_bridge](../acl-autoresearch/scripts/ideascientist_bridge.py) | Resolve a topic or rough idea into an ACL-gated candidate. |
| [check_derivation](../acl-autoresearch/scripts/check_derivation.py) | Validate a mathematical derivation contract before it enters the paper. |
| [check_math_verification](../acl-autoresearch/scripts/check_math_verification.py) | Check the human-readable mathematical verification report. |
| [math_check](../acl-autoresearch/scripts/math_check.py) | Run symbolic, numeric, gradient, boundary, monotonicity, and limit checks. |

### 实验与算力

| 实现 | 具体职责 |
|---|---|
| [experiment_contract](../acl-autoresearch/scripts/experiment_contract.py) | Validate and normalize an ACL autoresearch experiment contract. |
| [contract_lib](../acl-autoresearch/scripts/contract_lib.py) | Shared normalization for ACL autoresearch experiment contracts. |
| [experiment_integrity](../acl-autoresearch/scripts/experiment_integrity.py) | Check ground-truth provenance, metric result existence, and eval wiring. |
| [gpu_status](../acl-autoresearch/scripts/gpu_status.py) | Collect a portable snapshot of NVIDIA GPU and compute-process state. |
| [gpu_plan](../acl-autoresearch/scripts/gpu_plan.py) | Plan a full-utilization multi-GPU launch that coexists with neighbor jobs. |
| [metric_loop](../acl-autoresearch/scripts/metric_loop.py) | Run a bounded, Git-backed metric optimization loop. |
| [worktree_lab](../acl-autoresearch/scripts/worktree_lab.py) | Manage isolated Git-worktree branches for fork-and-flush research rounds. |
| [evals_analyzer](../acl-autoresearch/scripts/evals_analyzer.py) | Analyze an ACL metric-loop results TSV for plateaus and failure patterns. |
| [scientific_regression](../acl-autoresearch/scripts/scientific_regression.py) | Compare a candidate against a baseline for scientific regressions. |

### 论文证据与就绪

| 实现 | 具体职责 |
|---|---|
| [check_figure_spec](../acl-autoresearch/scripts/check_figure_spec.py) | Validate a paper figure plan before drawing or placing figures. |
| [check_claim_map](../acl-autoresearch/scripts/check_claim_map.py) | Validate a paper claim map against saved evidence. |
| [check_citation_audit](../acl-autoresearch/scripts/check_citation_audit.py) | Check citation-to-source coverage and manuscript/BibTeX consistency. |
| [check_appendix](../acl-autoresearch/scripts/check_appendix.py) | Validate the appendix plan and its link to body claims. |
| [check_acl_quality](../acl-autoresearch/scripts/check_acl_quality.py) | Strict, evidence-oriented ACL artifact gate. |
| [check_arr_readiness](../acl-autoresearch/scripts/check_arr_readiness.py) | Fail-closed ARR readiness check for ACL long and short papers. |
| [check_draft_style](../acl-autoresearch/scripts/check_draft_style.py) | Report AI-like and defensive prose patterns in Markdown or LaTeX drafts. |
| [setup_acl_template](../acl-autoresearch/scripts/setup_acl_template.py) | Copy the bundled official ACL style files into a paper directory. |

### 预算、接口和统计记录

| 实现 | 具体职责 |
|---|---|
| [provider_probe](../acl-autoresearch/scripts/provider_probe.py) | Probe provider configuration and optional chat/JSON capability before use. |
| [budget_guard](../acl-autoresearch/scripts/budget_guard.py) | Check token, cost, GPU-hour, and reviewer-call budgets. |
| [token_ledger](../acl-autoresearch/scripts/token_ledger.py) | Provider-agnostic token usage ledger for an autoresearch idea run. |
| [record_stats](../acl-autoresearch/scripts/record_stats.py) | Atomically update an autoresearch statistics record. |

### 按需参考分支

- [acl-orchestrator.md](../acl-autoresearch/references/acl-orchestrator.md)
- [acl-paper-contract.md](../acl-autoresearch/references/acl-paper-contract.md)
- [appendix-contract.md](../acl-autoresearch/references/appendix-contract.md)
- [arr-submission-compliance.md](../acl-autoresearch/references/arr-submission-compliance.md)
- [autoresearch-retrospective.md](../acl-autoresearch/references/autoresearch-retrospective.md)
- [claim-and-style.md](../acl-autoresearch/references/claim-and-style.md)
- [experiment-loop.md](../acl-autoresearch/references/experiment-loop.md)
- [figure-contract.md](../acl-autoresearch/references/figure-contract.md)
- [gpu-orchestration.md](../acl-autoresearch/references/gpu-orchestration.md)
- [idea-and-data-gate.md](../acl-autoresearch/references/idea-and-data-gate.md)
- [idea-lab.md](../acl-autoresearch/references/idea-lab.md)
- [ideascientist-integration.md](../acl-autoresearch/references/ideascientist-integration.md)
- [math-derivation.md](../acl-autoresearch/references/math-derivation.md)
- [portfolio-idea-synthesis.md](../acl-autoresearch/references/portfolio-idea-synthesis.md)
- [proactive-research.md](../acl-autoresearch/references/proactive-research.md)
- [prose-quality.md](../acl-autoresearch/references/prose-quality.md)
- [react-and-review.md](../acl-autoresearch/references/react-and-review.md)
- [run-control.md](../acl-autoresearch/references/run-control.md)
- [scientific-control-plane.md](../acl-autoresearch/references/scientific-control-plane.md)
- [section-by-section-authoring.md](../acl-autoresearch/references/section-by-section-authoring.md)
- [stats-and-logging.md](../acl-autoresearch/references/stats-and-logging.md)
- [venue-patterns.md](../acl-autoresearch/references/venue-patterns.md)
- [worktree-lab.md](../acl-autoresearch/references/worktree-lab.md)

### 机器可读协议

- [acl_orchestrator_state.schema.json](../acl-autoresearch/schemas/acl_orchestrator_state.schema.json)
- [budget_guard.schema.json](../acl-autoresearch/schemas/budget_guard.schema.json)
- [claim_map.schema.json](../acl-autoresearch/schemas/claim_map.schema.json)
- [derivation_spec.schema.json](../acl-autoresearch/schemas/derivation_spec.schema.json)
- [evals_report.schema.json](../acl-autoresearch/schemas/evals_report.schema.json)
- [experiment_contract.schema.json](../acl-autoresearch/schemas/experiment_contract.schema.json)
- [experiment_integrity.schema.json](../acl-autoresearch/schemas/experiment_integrity.schema.json)
- [experiment_loop.schema.json](../acl-autoresearch/schemas/experiment_loop.schema.json)
- [figure_spec.schema.json](../acl-autoresearch/schemas/figure_spec.schema.json)
- [idea_report.schema.json](../acl-autoresearch/schemas/idea_report.schema.json)
- [math_checks.schema.json](../acl-autoresearch/schemas/math_checks.schema.json)
- [math_verification.schema.json](../acl-autoresearch/schemas/math_verification.schema.json)
- [provider_probe.schema.json](../acl-autoresearch/schemas/provider_probe.schema.json)
- [research_agenda.schema.json](../acl-autoresearch/schemas/research_agenda.schema.json)
- [run_state.schema.json](../acl-autoresearch/schemas/run_state.schema.json)
- [scientific_regression.schema.json](../acl-autoresearch/schemas/scientific_regression.schema.json)
- [stage_evidence.schema.json](../acl-autoresearch/schemas/stage_evidence.schema.json)
- [worktree_lab_manifest.schema.json](../acl-autoresearch/schemas/worktree_lab_manifest.schema.json)

## acl-paper-writing

入口：[SKILL.md](../acl-paper-writing/SKILL.md)；角色：specialist；阶段：drafting。

### 材料、范例与写作检查

| 实现 | 具体职责 |
|---|---|
| [intake_to_brief](../acl-paper-writing/scripts/intake_to_brief.py) | Convert an intake JSON (exported from assets/intake_form.html) into a writing brief. |
| [check_draft](../acl-paper-writing/scripts/check_draft.py) | Mechanical checks for ACL abstract/introduction drafts. |
| [style_metrics](../acl-paper-writing/scripts/style_metrics.py) | Describe basic style metrics for ACL abstract/introduction drafts. |
| [check_figures](../acl-paper-writing/scripts/check_figures.py) | Check ACL LaTeX figures and tables for basic structural defects. |

### 按需参考分支

- [abstract.md](../acl-paper-writing/references/abstract.md)
- [claim-calibration.md](../acl-paper-writing/references/claim-calibration.md)
- [experiments.md](../acl-paper-writing/references/experiments.md)
- [figures.md](../acl-paper-writing/references/figures.md)
- [intake-form.md](../acl-paper-writing/references/intake-form.md)
- [introduction.md](../acl-paper-writing/references/introduction.md)
- [latex-output.md](../acl-paper-writing/references/latex-output.md)
- [method.md](../acl-paper-writing/references/method.md)
- [routing.md](../acl-paper-writing/references/routing.md)
- [style-rules.md](../acl-paper-writing/references/style-rules.md)

## acl-paper-refinement

入口：[SKILL.md](../acl-paper-refinement/SKILL.md)；角色：specialist；阶段：revision-to-submission。

### 领域与交付检查

| 实现 | 具体职责 |
|---|---|
| [check_paper_smoke](../acl-paper-refinement/scripts/check_paper_smoke.py) | Lightweight ACL paper smoke check. |
| [check_single_pdf](../acl-paper-refinement/scripts/check_single_pdf.py) | Report the canonical paper PDF, its pages/SHA, and duplicate paper PDFs. |

### 兼容旧版图片封装

| 实现 | 具体职责 |
|---|---|
| [wrap_gptimage_figure](../acl-paper-refinement/scripts/wrap_gptimage_figure.py) | Crop a 1536x1024 generated image to a 3:1 band and wrap it as a PDF. |

### 按需参考分支

- [arr-readiness-gate.md](../acl-paper-refinement/references/arr-readiness-gate.md)
- [domains/cultural-qa.md](../acl-paper-refinement/references/domains/cultural-qa.md)
- [domains/selective-answering.md](../acl-paper-refinement/references/domains/selective-answering.md)
- [evidence-ledger.md](../acl-paper-refinement/references/evidence-ledger.md)
- [experiment-alignment.md](../acl-paper-refinement/references/experiment-alignment.md)
- [figures.md](../acl-paper-refinement/references/figures.md)
- [gates-and-packaging.md](../acl-paper-refinement/references/gates-and-packaging.md)
- [review-score-evolution.md](../acl-paper-refinement/references/review-score-evolution.md)
- [review-triage.md](../acl-paper-refinement/references/review-triage.md)
- [rewrite-playbook.md](../acl-paper-refinement/references/rewrite-playbook.md)

## acl-data-collection

入口：[SKILL.md](../acl-data-collection/SKILL.md)；角色：specialist；阶段：data-acquisition。

采集合同 → 来源/Actor选择 → 小批schema与分页检查 → 全量快照 → 规范化/去重 → 划分与泄漏检查 → 数据卡。工具由已配置Apify环境提供，不内置商业采集流程。

### 按需参考分支

- [acl-dataset-protocol.md](../acl-data-collection/references/acl-dataset-protocol.md)
- [apify/actor-index.md](../acl-data-collection/references/apify/actor-index.md)
- [apify/gotchas.md](../acl-data-collection/references/apify/gotchas.md)
- [collection-patterns.md](../acl-data-collection/references/collection-patterns.md)

## acl-paper-figures

入口：[SKILL.md](../acl-paper-figures/SKILL.md)；角色：specialist；阶段：figures。

### 统计与结果展示

| 实现 | 具体职责 |
|---|---|
| [analyze_results](../acl-paper-figures/scripts/analyze_results.py) | Explicit, reproducible aggregation for figure and table inputs (no model calls). |
| [render_data](../acl-paper-figures/scripts/render_data.py) | Render one measured table as a print-sized vector figure. |
| [export_table](../acl-paper-figures/scripts/export_table.py) | Export the exact plotted summary records as a booktabs LaTeX table. |

### 概念插图与端到端演示

| 实现 | 具体职责 |
|---|---|
| [render_concept](../acl-paper-figures/scripts/render_concept.py) | Generate one concept candidate from a fact-checked spec and style reference. |
| [demo_figures](../acl-paper-figures/scripts/demo_figures.py) | Run all figure branches on labeled synthetic fixtures; never paper evidence. |

### 按需参考分支

- [concept-workflow.md](../acl-paper-figures/references/concept-workflow.md)
- [data-plots.md](../acl-paper-figures/references/data-plots.md)
- [figure-delivery.md](../acl-paper-figures/references/figure-delivery.md)
- [qualitative-panels.md](../acl-paper-figures/references/qualitative-panels.md)
- [statistical-analysis.md](../acl-paper-figures/references/statistical-analysis.md)
- [visual-style.md](../acl-paper-figures/references/visual-style.md)

