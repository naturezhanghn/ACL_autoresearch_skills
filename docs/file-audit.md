# README 与实现的逐文件核对

核对范围为此版本的 187 个仓库文件。以中英文首页的两条工作流为依据，分别核对研究总控、采集、图表、写作、精修及支撑材料。第三方 LaTeX 文件与上游归档逐项比较。测试夹具只用于验证程序行为。

| 文件 | 所属环节 | 对应职责 | 核对内容 |
|---|---|---|---|
| .gitignore | 集合 | 代码、凭证和生成文件边界 | 核对文本内容及用途 |
| README.en.md | 集合 | 英文调用契约 | 核对正文与工作流职责，含 How To Invoke / Workflow |
| README.md | 集合 | 中文调用契约 | 核对正文与工作流职责，含 如何调用 / 工作流 |
| SKILLS.yaml | 集合 | 一总控、四分支和就绪门清单 | 解析数据结构并核对使用位置 |
| acl-autoresearch/NOTICE.md | 研究总控 | 作者归属、许可和素材边界 | 核对正文与工作流职责 |
| acl-autoresearch/SKILL.md | 研究总控 | 研究总控分支的触发、交接和交付 | 核对正文与工作流职责，含 Companion Skills / Inputs |
| acl-autoresearch/agents/openai.yaml | 研究总控 | 研究总控分支的会话入口 | 解析数据结构并核对使用位置 |
| acl-autoresearch/assets/ACL_TEMPLATE_PROVENANCE.md | 研究总控 | 官方排版模板来源与归档校验值 | 核对正文与工作流职责 |
| acl-autoresearch/assets/acl-style-files-master/.github/workflows/tests.yml | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/README.md | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/acl.sty | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/acl_latex.tex | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/acl_lualatex.tex | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/acl_natbib.bst | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/anthology.bib.txt | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/custom.bib | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/formatting.md | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master/tests/regression/run_tests.py | 研究总控 | 官方 ACL 模板组成文件 | 与上游归档相应条目逐字节一致 |
| acl-autoresearch/assets/acl-style-files-master.zip | 研究总控 | 官方 ACL LaTeX 模板压缩包 | 核对 SHA-256、CRC 和每个解压文件 |
| acl-autoresearch/assets/arr-compliance-template.md | 研究总控 | 引用审计或作者交付前的 ARR 就绪判断 | 核对正文与工作流职责，含 Required Structure / Responsible NLP Checklist |
| acl-autoresearch/assets/derivation-spec.example.yaml | 研究总控 | 方法主张、公式、代码及其验证 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/experiment-contract.example.yaml | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/figure-spec.example.yaml | 研究总控 | 图表来源、排版和最终图件检查 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/idea-lab.example.yaml | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/ideas-manifest.example.yaml | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 解析数据结构并核对使用位置 |
| acl-autoresearch/assets/paper-claim-map.example.yaml | 研究总控 | 主张的来源、强度和适用范围 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/program-driven-contract.example.yaml | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/assets/program.md.template | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 核对文本内容及用途 |
| acl-autoresearch/references/acl-orchestrator.md | 研究总控 | 阶段顺序、断点、证据和复审回路 | 核对正文与工作流职责，含 ACL Archetypes / Commands |
| acl-autoresearch/references/acl-paper-contract.md | 研究总控 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 1. Template and Review Mode / 2. Paper Structure |
| acl-autoresearch/references/appendix-contract.md | 研究总控 | 附录中的支持证据 | 核对正文与工作流职责，含 1. Claim-linked blueprint / 2. How it supports novelty, method, and conclusion |
| acl-autoresearch/references/arr-submission-compliance.md | 研究总控 | 引用审计或作者交付前的 ARR 就绪判断 | 核对正文与工作流职责，含 Manuscript and package / Cycle-specific and author checks |
| acl-autoresearch/references/autoresearch-retrospective.md | 研究总控 | 进入审稿前的稿件质量与收尾检查 | 核对正文与工作流职责，含 1. What works / 2. Failure catalogue |
| acl-autoresearch/references/claim-and-style.md | 研究总控 | 主张的来源、强度和适用范围 | 核对正文与工作流职责，含 1. Claim Wording Ladder / 2. Claim Map |
| acl-autoresearch/references/experiment-loop.md | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 核对正文与工作流职责，含 From a search result to a paper comparison / Required Configuration |
| acl-autoresearch/references/figure-contract.md | 研究总控 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责，含 1. Plan the figure against a claim / 2. One Claim per Figure |
| acl-autoresearch/references/gpu-orchestration.md | 研究总控 | 实验所需算力、成本和运行记录 | 核对正文与工作流职责，含 1. Inspect Before Launch / 2. Co-Resident Policy |
| acl-autoresearch/references/idea-and-data-gate.md | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 核对正文与工作流职责，含 1. Normalize the Idea / 2. Recent Literature Review |
| acl-autoresearch/references/idea-lab.md | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 核对正文与工作流职责，含 1. Four Innovation Types / 2. Six Gap Lenses |
| acl-autoresearch/references/ideascientist-integration.md | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 核对正文与工作流职责，含 Input resolution / What is borrowed from IdeaScientist |
| acl-autoresearch/references/math-derivation.md | 研究总控 | 方法主张、公式、代码及其验证 | 核对正文与工作流职责，含 1. Derivation Artifacts / 2. Required Contract |
| acl-autoresearch/references/portfolio-idea-synthesis.md | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 核对正文与工作流职责，含 1. Discover candidates / 2. Compare before selecting |
| acl-autoresearch/references/proactive-research.md | 研究总控 | 阶段顺序、断点、证据和复审回路 | 核对正文与工作流职责，含 Principle / Four Arbitration Questions |
| acl-autoresearch/references/program-driven-research.md | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 核对正文与工作流职责，含 1. Source audit and integration decisions / 2. When to use it |
| acl-autoresearch/references/prose-quality.md | 研究总控 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 1. Organize Around the Strongest Verified Contribution / 2. Anti-Defensive Decisions |
| acl-autoresearch/references/react-and-review.md | 研究总控 | 阶段顺序、断点、证据和复审回路 | 核对正文与工作流职责，含 1. Loop Record / 2. Progress Rule |
| acl-autoresearch/references/run-control.md | 研究总控 | 阶段顺序、断点、证据和复审回路 | 核对正文与工作流职责，含 1. Two Different Completion States / 2. Resumable State |
| acl-autoresearch/references/scientific-control-plane.md | 研究总控 | 实验判据与可复现的对照 | 核对正文与工作流职责，含 Non-Negotiable Separation / Optional Proactive Research Layer |
| acl-autoresearch/references/section-by-section-authoring.md | 研究总控 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 1. Long-paper planning outline / 2. Never Write the Whole Paper in One Pass |
| acl-autoresearch/references/stats-and-logging.md | 研究总控 | 实验所需算力、成本和运行记录 | 核对正文与工作流职责，含 Canonical Stats File / Token Accounting |
| acl-autoresearch/references/venue-patterns.md | 研究总控 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 1. Venue families / 2. Contribution types |
| acl-autoresearch/references/worktree-lab.md | 研究总控 | 实验判据与可复现的对照 | 核对正文与工作流职责，含 When to Use / Create a Round |
| acl-autoresearch/schemas/acl_orchestrator_state.schema.json | 研究总控 | 阶段顺序、断点、证据和复审回路 | JSON Schema 元验证 |
| acl-autoresearch/schemas/budget_guard.schema.json | 研究总控 | 实验所需算力、成本和运行记录 | JSON Schema 元验证 |
| acl-autoresearch/schemas/claim_map.schema.json | 研究总控 | 主张的来源、强度和适用范围 | JSON Schema 元验证 |
| acl-autoresearch/schemas/derivation_spec.schema.json | 研究总控 | 方法主张、公式、代码及其验证 | JSON Schema 元验证 |
| acl-autoresearch/schemas/evals_report.schema.json | 研究总控 | 实验判据与可复现的对照 | JSON Schema 元验证 |
| acl-autoresearch/schemas/experiment_contract.schema.json | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | JSON Schema 元验证 |
| acl-autoresearch/schemas/experiment_integrity.schema.json | 研究总控 | 实验判据与可复现的对照 | JSON Schema 元验证 |
| acl-autoresearch/schemas/experiment_loop.schema.json | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | JSON Schema 元验证 |
| acl-autoresearch/schemas/figure_spec.schema.json | 研究总控 | 图表来源、排版和最终图件检查 | JSON Schema 元验证 |
| acl-autoresearch/schemas/idea_report.schema.json | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | JSON Schema 元验证 |
| acl-autoresearch/schemas/math_checks.schema.json | 研究总控 | 方法主张、公式、代码及其验证 | JSON Schema 元验证 |
| acl-autoresearch/schemas/math_verification.schema.json | 研究总控 | 方法主张、公式、代码及其验证 | JSON Schema 元验证 |
| acl-autoresearch/schemas/provider_probe.schema.json | 研究总控 | 实验所需算力、成本和运行记录 | JSON Schema 元验证 |
| acl-autoresearch/schemas/research_agenda.schema.json | 研究总控 | 阶段顺序、断点、证据和复审回路 | JSON Schema 元验证 |
| acl-autoresearch/schemas/run_state.schema.json | 研究总控 | 阶段顺序、断点、证据和复审回路 | JSON Schema 元验证 |
| acl-autoresearch/schemas/scientific_regression.schema.json | 研究总控 | 实验判据与可复现的对照 | JSON Schema 元验证 |
| acl-autoresearch/schemas/stage_evidence.schema.json | 研究总控 | 阶段顺序、断点、证据和复审回路 | JSON Schema 元验证 |
| acl-autoresearch/schemas/worktree_lab_manifest.schema.json | 研究总控 | 实验判据与可复现的对照 | JSON Schema 元验证 |
| acl-autoresearch/scripts/acl_orchestrator.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/audit_snapshot.py | 研究总控 | 进入审稿前的稿件质量与收尾检查 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/budget_guard.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_acl_quality.py | 研究总控 | 进入审稿前的稿件质量与收尾检查 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_appendix.py | 研究总控 | 附录中的支持证据 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_arr_readiness.py | 研究总控 | 引用审计或作者交付前的 ARR 就绪判断 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_citation_audit.py | 研究总控 | 引用审计或作者交付前的 ARR 就绪判断 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_claim_map.py | 研究总控 | 主张的来源、强度和适用范围 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_derivation.py | 研究总控 | 方法主张、公式、代码及其验证 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_draft_style.py | 研究总控 | 论文章节、引文及 LaTeX 交付 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_figure_spec.py | 研究总控 | 图表来源、排版和最终图件检查 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_idea_report.py | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/check_math_verification.py | 研究总控 | 方法主张、公式、代码及其验证 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/contract_lib.py | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 解析 Python 实现和调用职责 |
| acl-autoresearch/scripts/evals_analyzer.py | 研究总控 | 实验判据与可复现的对照 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/experiment_contract.py | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/experiment_integrity.py | 研究总控 | 实验判据与可复现的对照 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/gpu_plan.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/gpu_status.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/ideascientist_bridge.py | 研究总控 | 研究问题、对照、可证伪观察和选题可行性 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/init_idea_run.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/manuscript.py | 研究总控 | 引用审计或作者交付前的 ARR 就绪判断 | 解析 Python 实现和调用职责 |
| acl-autoresearch/scripts/math_check.py | 研究总控 | 方法主张、公式、代码及其验证 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/metric_loop.py | 研究总控 | 基线、搜索预算、开发集选择和独立确认 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/provider_probe.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/record_stats.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/research_agenda.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/review_feedback.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析 Python 实现和调用职责 |
| acl-autoresearch/scripts/run_state.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/scientific_regression.py | 研究总控 | 实验判据与可复现的对照 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/setup_acl_template.py | 研究总控 | 论文章节、引文及 LaTeX 交付 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/stage_gate.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/token_ledger.py | 研究总控 | 实验所需算力、成本和运行记录 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/watchdog.py | 研究总控 | 阶段顺序、断点、证据和复审回路 | 解析源码并执行命令行帮助 |
| acl-autoresearch/scripts/worktree_lab.py | 研究总控 | 实验判据与可复现的对照 | 解析源码并执行命令行帮助 |
| acl-autoresearch/tests/fixtures/assets/appendix-map.example.yaml | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 解析数据结构并核对使用位置 |
| acl-autoresearch/tests/fixtures/assets/derivation-code.example.py | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 解析 Python 实现和调用职责 |
| acl-autoresearch/tests/fixtures/assets/derivation-report.example.md | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 核对正文与工作流职责，含 Problem / Assumptions |
| acl-autoresearch/tests/fixtures/assets/derivation-spec.example.yaml | 研究总控 | 测试夹具，验证 方法主张、公式、代码及其验证 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/tests/fixtures/assets/idea-lab.example.yaml | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/tests/fixtures/assets/math-check-results.example.json | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 解析数据结构并核对使用位置 |
| acl-autoresearch/tests/fixtures/assets/math-checks.example.yaml | 研究总控 | 测试夹具，验证 方法主张、公式、代码及其验证 | 按消费方输入 schema 验证字段 |
| acl-autoresearch/tests/fixtures/assets/math-experiment-verification.example.json | 研究总控 | 测试夹具，验证 方法、数学或附录的检查逻辑 | 解析数据结构并核对使用位置 |
| acl-autoresearch/tests/fixtures/assets/math-verification.example.md | 研究总控 | 测试夹具，验证 方法主张、公式、代码及其验证 | 核对正文与工作流职责，含 Symbols / Assumptions |
| acl-autoresearch/tests/test_automation.py | 研究总控 | 总控行为、实验或审稿修订的回归验证 | 解析测试并运行所属测试集 |
| acl-autoresearch/tests/test_manuscript_handoff.py | 研究总控 | 总控行为、实验或审稿修订的回归验证 | 解析测试并运行所属测试集 |
| acl-data-collection/SKILL.md | 数据 | 数据分支的触发、交接和交付 | 核对正文与工作流职责，含 Scope And Handoff / Non-Negotiables |
| acl-data-collection/agents/openai.yaml | 数据 | 数据分支的会话入口 | 解析数据结构并核对使用位置 |
| acl-data-collection/references/acl-dataset-protocol.md | 数据 | 数据许可、版本、快照、采样单位和分割去重 | 核对正文与工作流职责，含 Construct And Unit / Rights And Access |
| acl-data-collection/references/apify/actor-index.md | 数据 | 数据许可、版本、快照、采样单位和分割去重 | 核对正文与工作流职责，含 Instagram / Facebook |
| acl-data-collection/references/apify/gotchas.md | 数据 | 数据许可、版本、快照、采样单位和分割去重 | 核对正文与工作流职责，含 Pricing models / Cost estimation protocol |
| acl-data-collection/references/collection-patterns.md | 数据 | 数据许可、版本、快照、采样单位和分割去重 | 核对正文与工作流职责，含 Public Social Discourse / Review And Feedback Corpora |
| acl-paper-figures/SKILL.md | 图表 | 图表分支的触发、交接和交付 | 核对正文与工作流职责，含 Choose a Branch / Shared Contract |
| acl-paper-figures/agents/openai.yaml | 图表 | 图表分支的会话入口 | 解析数据结构并核对使用位置 |
| acl-paper-figures/assets/style/framework_reference.png | 图表 | 概念图样式与素材溯源 | 图像解码、散列与视觉检查，1730 × 1008 |
| acl-paper-figures/assets/style/provenance.json | 图表 | 概念图样式与素材溯源 | 解析数据结构并核对使用位置 |
| acl-paper-figures/assets/style/teaser_reference.png | 图表 | 概念图样式与素材溯源 | 图像解码、散列与视觉检查，1834 × 912 |
| acl-paper-figures/references/concept-workflow.md | 图表 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责 |
| acl-paper-figures/references/data-plots.md | 图表 | 实验数据到统计量、图和配套表格 | 核对正文与工作流职责，含 Offline Demo |
| acl-paper-figures/references/figure-delivery.md | 图表 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责 |
| acl-paper-figures/references/qualitative-panels.md | 图表 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责 |
| acl-paper-figures/references/statistical-analysis.md | 图表 | 实验数据到统计量、图和配套表格 | 核对正文与工作流职责，含 Estimators and Independent Units / Reproducible Commands |
| acl-paper-figures/references/visual-style.md | 图表 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责，含 Source and Scope / Shared Visual Language |
| acl-paper-figures/scripts/analyze_results.py | 图表 | 实验数据到统计量、图和配套表格 | 解析源码并执行命令行帮助 |
| acl-paper-figures/scripts/demo_figures.py | 图表 | 实验数据到统计量、图和配套表格 | 解析源码并执行命令行帮助 |
| acl-paper-figures/scripts/export_table.py | 图表 | 实验数据到统计量、图和配套表格 | 解析源码并执行命令行帮助 |
| acl-paper-figures/scripts/render_concept.py | 图表 | 方法图和 teaser 的生成或可编辑模板 | 解析源码并执行命令行帮助 |
| acl-paper-figures/scripts/render_data.py | 图表 | 实验数据到统计量、图和配套表格 | 解析源码并执行命令行帮助 |
| acl-paper-figures/tests/test_analysis.py | 图表 | 实验数据到统计量、图和配套表格 | 解析测试并运行所属测试集 |
| acl-paper-refinement/SKILL.md | 精修 | 精修分支的触发、交接和交付 | 核对正文与工作流职责，含 Scope And Routing / Non-Negotiables |
| acl-paper-refinement/agents/openai.yaml | 精修 | 精修分支的会话入口 | 解析数据结构并核对使用位置 |
| acl-paper-refinement/references/arr-readiness-gate.md | 精修 | 引用审计或作者交付前的 ARR 就绪判断 | 核对正文与工作流职责，含 Hard Page Rule / Required ARR Evidence |
| acl-paper-refinement/references/domains/cultural-qa.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 What belongs in the paper / Coverage and score definitions |
| acl-paper-refinement/references/domains/selective-answering.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 Baseline Order / Learned-Selector Protocol |
| acl-paper-refinement/references/evidence-ledger.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 One row per claim / Round table |
| acl-paper-refinement/references/experiment-alignment.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 Required Table / Four Questions Per Experiment |
| acl-paper-refinement/references/figures.md | 精修 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责，含 Captions / Verification |
| acl-paper-refinement/references/gates-and-packaging.md | 精修 | 引用审计或作者交付前的 ARR 就绪判断 | 核对正文与工作流职责，含 Build / Word And Page Budget |
| acl-paper-refinement/references/review-score-evolution.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 Freeze before each round / Evidence priority |
| acl-paper-refinement/references/review-triage.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 Goal / Step 1: Extract testable claims |
| acl-paper-refinement/references/rewrite-playbook.md | 精修 | 审稿问题定位、验证、重跑与正文修订 | 核对正文与工作流职责，含 Whole-paper pass before line edits / Core Rule |
| acl-paper-refinement/scripts/check_paper_smoke.py | 精修 | 进入审稿前的稿件质量与收尾检查 | 解析源码并执行命令行帮助 |
| acl-paper-refinement/scripts/check_single_pdf.py | 精修 | 引用审计或作者交付前的 ARR 就绪判断 | 解析源码并执行命令行帮助 |
| acl-paper-refinement/scripts/wrap_gptimage_figure.py | 精修 | 方法图和 teaser 的生成或可编辑模板 | 解析源码并执行命令行帮助 |
| acl-paper-writing/LICENSE-base-skill | 写作 | 作者归属、许可和素材边界 | 核对文本内容及用途 |
| acl-paper-writing/NOTICE.md | 写作 | 作者归属、许可和素材边界 | 核对正文与工作流职责，含 Base skill / This skill |
| acl-paper-writing/SKILL.md | 写作 | 写作分支的触发、交接和交付 | 核对正文与工作流职责，含 Required Context / Workflow |
| acl-paper-writing/agents/openai.yaml | 写作 | 写作分支的会话入口 | 解析数据结构并核对使用位置 |
| acl-paper-writing/assets/figures/acl-paper.mplstyle | 写作 | 方法图和 teaser 的生成或可编辑模板 | 核对文本内容及用途 |
| acl-paper-writing/assets/figures/figures_preamble.tex | 写作 | 方法图和 teaser 的生成或可编辑模板 | 核对可编辑模板、图注与占位内容 |
| acl-paper-writing/assets/figures/overview_tikz.tex | 写作 | 方法图和 teaser 的生成或可编辑模板 | 核对可编辑模板、图注与占位内容 |
| acl-paper-writing/assets/figures/plot_style.py | 写作 | 方法图和 teaser 的生成或可编辑模板 | 解析 Python 实现和调用职责 |
| acl-paper-writing/assets/figures/qualitative_grid.tex | 写作 | 方法图和 teaser 的生成或可编辑模板 | 核对可编辑模板、图注与占位内容 |
| acl-paper-writing/assets/figures/teaser_strip.tex | 写作 | 方法图和 teaser 的生成或可编辑模板 | 核对可编辑模板、图注与占位内容 |
| acl-paper-writing/assets/intake_form.html | 写作 | 写作材料、事实输入与研究简报 | 核对浏览器输入及导出的写作材料 |
| acl-paper-writing/references/abstract.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Default Arc / Sentence Jobs |
| acl-paper-writing/references/claim-calibration.md | 写作 | 主张的来源、强度和适用范围 | 核对正文与工作流职责，含 Claim Classes / Rules |
| acl-paper-writing/references/experiments.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Shape / Table Contract |
| acl-paper-writing/references/figures.md | 写作 | 图表来源、排版和最终图件检查 | 核对正文与工作流职责 |
| acl-paper-writing/references/intake-form.md | 写作 | 写作材料、事实输入与研究简报 | 核对正文与工作流职责，含 Required / Strongly recommended (these make the writing memorable) |
| acl-paper-writing/references/introduction.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Four Movements / Paragraph Plan |
| acl-paper-writing/references/latex-output.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Prepare the Project / Main File |
| acl-paper-writing/references/method.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Shape / Writing Rules |
| acl-paper-writing/references/routing.md | 写作 | 主张的来源、强度和适用范围 | 核对正文与工作流职责，含 Tension Type / Default Arcs |
| acl-paper-writing/references/style-rules.md | 写作 | 论文章节、引文及 LaTeX 交付 | 核对正文与工作流职责，含 Voice / Paragraphs |
| acl-paper-writing/scripts/check_draft.py | 写作 | 论文章节、引文及 LaTeX 交付 | 解析源码并执行命令行帮助 |
| acl-paper-writing/scripts/check_figures.py | 写作 | 图表来源、排版和最终图件检查 | 解析源码并执行命令行帮助 |
| acl-paper-writing/scripts/intake_to_brief.py | 写作 | 写作材料、事实输入与研究简报 | 解析源码并执行命令行帮助 |
| acl-paper-writing/scripts/style_metrics.py | 写作 | 论文章节、引文及 LaTeX 交付 | 解析源码并执行命令行帮助 |
| docs/README.md | 工作流说明 | 技术文档导航 | 核对正文与工作流职责 |
| docs/architecture.metadata.json | 工作流说明 | 架构图、提示和风格参考的生成记录 | 解析数据结构并核对使用位置 |
| docs/architecture.png | 工作流说明 | 总控、四个分支及模拟审稿反馈箭头 | 图像解码、散列与视觉检查，2304 × 1536 |
| docs/architecture.spec.json | 工作流说明 | 架构图布局和修订回路绘图规格 | 解析数据结构并核对使用位置 |
| docs/file-audit.md | 工作流说明 | 本次逐文件核对记录 | 核对正文与工作流职责 |
| docs/workflows.md | 工作流说明 | README 两条路径及分支的输入输出 | 核对正文与工作流职责，含 Choose the entry from the README / Orchestrator Stages |
| requirements.txt | 集合 | 数据分析、绘图和校验的运行依赖 | 核对文本内容及用途 |
| tools/validate_collection.py | 维护 | 入口、互引、语法、schema 和示例校验 | 解析 Python 实现和调用职责 |
