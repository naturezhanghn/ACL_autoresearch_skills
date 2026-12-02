---
name: run-autoresearch-paper-cn
description: "独立运行和审计 ACL 长论文 AutoResearch 流水线：Idea 与数据审核、实验契约、Git 指标循环、GPU 调度、逐节 ACL 写作、图表、引用审计、模拟审稿、PDF/工件合规，以及精确 token/耗时统计。适用于端到端 ACL 研究与已有产物只读审计；全部阶段规则都在本 skill 本地。"
---

# ACL AutoResearch 论文流水线

把一个或多个用户给定的研究想法推进为经过真实实验验证的 ACL 长论文。先优化研究问题、数据方案、指标和算力计划，再开始写作或大规模训练。不得伪造结果、引用或 SOTA 声明。

本 skill 是独立的 ACL AutoResearch 工作流，不依赖外部 CCF 或 Nature skill。需要写作、实验设计、审稿或格式检查时，读取本目录下的本地 references。

## 输入

从用户请求或项目 manifest 解析：

```text
IDEAS_ROOT          包含多个 idea 文件夹的根目录
IDEA_MANIFEST       可选的 idea 顺序清单；没有时查找 idea.txt/idea.md
ACL_TEMPLATE_DIR    内置 ACL 模板目录，默认 assets/acl-style-files-master
ACL_TEMPLATE_ZIP    可选的外部模板归档
IMAGE_PROMPT_FILE   可选的图像生成说明文件
STYLE_TEASER        可选的 teaser 风格参考
STYLE_FRAMEWORK     可选的 framework 风格参考
STATS_ROOT          默认 IDEAS_ROOT/_auto_research_stats
```

不要在可复用说明中写死主题、idea 数量、研究领域、数据集、GPU 数量或用户本机绝对路径。

## 交付契约

除非用户明确要求并行，否则按顺序逐篇处理。每个 idea 使用独立目录：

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

每个 idea 在 `<STATS_ROOT>/<idea-id>_stats.json` 写统计记录，并写可读的 `<idea-id>_timeline.log`。论文、数据、代码、图表、审稿、日志和 PDF 都必须保存在对应 idea 目录下。

写作期间维护 `logs/section_authoring.jsonl`，记录每个 section/subsection 的 claim、证据、词数、修改和状态。

## 自动化三层与科学控制面

三层分别负责不同粒度，不能合并成一个论文总分。

1. **实验指标循环**：`scripts/metric_loop.py`。用于可量化子目标，例如实现一个模块、提高 dev 指标、减少错误数。它检查 Scope、提交后运行 Verify、运行 Guard、保留真实提升，其余全部 revert，并写 TSV。先读 `references/experiment-loop.md`。
2. **ACL 研究编排器**：`scripts/acl_orchestrator.py`。管理 idea/data/pilot/experiment/paper/citation/review/submission 阶段，记录 `units_remaining`、`success_predicate`、`pending_verify`、checkpoint 和 `handoff.json`。它只提出下一步，不直接改代码、论文或引用。先读 `references/acl-orchestrator.md`。
3. **Worktree Lab**：`scripts/worktree_lab.py`。当指标循环进入平台期，或确有多个不同实验可以在同一冻结协议下并行时，创建 fresh-context Git worktree 分支。它只创建 worktree、brief 和 manifest，不启动 agent、不合并、不推送、不删除分支。先读 `references/worktree-lab.md`。

三层共享一个**科学控制面**：

- `assets/experiment-contract.example.yaml` 和 `schemas/experiment_contract.schema.json` 定义统一契约；
- `scripts/experiment_contract.py` 校验和规范化契约；
- `scripts/scientific_regression.py` 检查指标回归和 split/evaluator 不变量；
- `scripts/evals_analyzer.py` 分析 TSV 平台期、速度和失败模式；
- `metric_loop.py` 与 `acl_orchestrator.py` 都写 `handoff.json`。

先读 `references/scientific-control-plane.md`。`search_metric` 只用于选择下一次改动，`acceptance_metric` 只用于最终验收，二者不能混用。`STABLE`、`DONE` 和 `units_remaining=0` 只是路由状态，不等于可以投稿。

如果存在 `success_predicate`，`DONE` 还要求 `predicate_status: met`；`pending` 或 `not_met` 必须回到 `verify`。

科学验收链：

```text
Verify 搜索信号
→ Guard
→ 独立 holdout/对抗检查
→ 科学回归
→ claim 审计
→ 独立模拟审稿
→ 人工投稿决定
```

指标改善不是论文结论，Guard 通过不是行为完全保持，`units_remaining=0` 也不是投稿许可。

## 研究运行控制

长任务用 `scripts/run_state.py` 区分执行与接受：

```text
pending → running → done
                    ├─→ accepted
                    └─→ failed / blocked
skipped
```

`done` 只表示 artifact 写完；`accepted` 必须有确定性、跨家族或人工 verdict 和 trace。同家族 review 只能指导修改，不能接受阶段。`done` 但未 accepted 的阶段恢复时必须重新审计。

```bash
python3 scripts/run_state.py start \
  --state logs/runs/run-001.json --root . --run-id run-001 \
  --phases "idea_review,data_gate,pilot,experiment,analysis,paper_gate,citation_audit,independent_review,submission_prep"
python3 scripts/run_state.py resume --state logs/runs/run-001.json
```

用 `scripts/stage_gate.py` 记录/检查阶段 evidence；结果进入论文前用 `scripts/experiment_integrity.py` 检查 GT provenance、结果文件和 eval wiring；用 `provider_probe.py`、`budget_guard.py`、`watchdog.py` 处理 provider 能力、预算和停滞。

默认 `auto_proceed: true`：普通 checkpoint 报告、记录、同一 turn 继续；只有成本、伦理、不可逆操作或用户明确要求时才阻塞。不要把自动继续实现成“问一下，用户沉默就继续”。

保持一个 owning ACL skill。阶段逻辑放在本地 scripts/references；不要为了模仿大目录把每个阶段都拆成隐式 skill。完整性警告和 provisional verdict 留在日志/gate artifact，不写成论文中的防御性 prose。

## 运行模式

- **run**：从 idea 构建一篇或多篇论文。只有该模式可以构建数据或启动 GPU 实验。
- **audit**：只读检查已有产物，验证 PDF、页数、表格、图、引用审计、审稿、统计和归档。不要因为缺少某个指标就擅自新跑实验。
- **compare**：冻结 `audit_snapshot.json`，在相同字段上比较已完成产物，并区分 `draft`、`pilot`、`artifact-pass`、`submission-ready`。不要修改被比较的论文。
- **report**：读取 audit/compare JSON 生成报告。每个数字都要有快照路径和字段；缺失 token 或价格写 `unavailable`，不能写 0。

审计或跨论文比较前先运行：

```bash
python3 scripts/audit_snapshot.py --root <IDEAS_ROOT> --output <AUDIT_SNAPSHOT>
```

## 适用范围

本 skill 拥有完整的多阶段 ACL AutoResearch 流程及其只读工件审计。写作、实验设计、引用检查和模拟审稿都使用本地 references；不要为同一任务再启动外部 CCF/Nature skill。非 ACL 的通用论文写作可以交给通用写作工具。

审计已有组合、恢复失败运行或改变 gate 之前，先读 `references/autoresearch-retrospective.md`。

Idea 发现使用 `references/idea-lab.md`：知识矩阵、六类 gap、候选、full-text novelty review、proposal 和 meta-review。`check_idea_report.py` 会阻止全文不足 3 篇或 novelty 证据缺失的候选进入 pilot。

## 强制预检门

在写作、构建数据或启动大规模 GPU 任务之前，以下全部通过：

1. Idea 有具体问题、可检验 claim、最近工作差异、数据路线、指标定义、基线方案和可实现方法。搜索指标与验收指标分别写明；指标驱动循环要写有界实验契约。
2. 最近文献检查覆盖至少最近两个日历年，并通过原始来源核对最近工作。
3. 数据已获得、可脚本化，或明确批准为有界收集任务；许可、split、泄漏控制、存储和样本量已知。
4. 每个指标都有 gold 来源、计算规则和人工/自动验证方案。
5. 小规模 pilot 证明方法和基线能在当前硬件运行。
6. 伦理、PII、人工标注和模型发布约束已记录。
7. 执行计划覆盖所有可见 GPU，自动识别共驻进程，并给出安全共存和利用率方案；支持一张或多张 GPU，不能假设固定的两张卡。

任一门失败，就重写 idea/数据/指标方案，不能用论文 prose 掩盖缺口。

如果项目中有多个 agent 的旧草稿或多个 idea，先读 `references/portfolio-idea-synthesis.md`，建立组合表、谱系和路线选择，再分配 GPU 时间。

## ReAct 执行

每轮按以下格式工作：

```text
Reason: 当前 claim、证据缺口和下一个决定。
Act: 做一个最小的搜索、编辑、数据检查、代码运行或审稿动作。
Observe: 读取真实 artifact、指标、错误或审稿意见。
Revise: 据此修改 idea、方法、数据、实验或 claim。
```

默认上限：

- idea/data 重写最多 5 轮；
- 实验/方法修正最多 8 轮；
- 模拟审稿修正最多 4 轮。

门通过，或新观察已不能改变决定时停止。保存 blocker 和当前产物，不要空转。

## 阶段 0：执行前优化

将 idea 与可能的数据、指标、基线、算力和 venue 对齐。写 `logs/preflight.md`：

- 最终问题与 claim；
- 最近工作和新颖性边界；
- 数据来源、许可、预期规模、split 单位、泄漏风险；
- 指标公式、gold 来源、失败模式；
- 基线矩阵和最小决定性实验；
- GPU 与存储计划；
- 伦理和 artifact 发布计划；
- `pass / revise / block` 决定。

先读 `references/idea-and-data-gate.md`。

如果存在兄弟 idea 目录，还要写 `logs/idea_portfolio.tsv`、`logs/idea_lineage.jsonl` 和 `logs/portfolio_decision.md`。旧草稿只是输入，不是证据；复用数据、指标或基线前必须检查来源、许可和 claim 适配性。

## 阶段 1：Idea 审核 Agent

运行严格审核，不写鼓励式总结。检索最近顶会文献，检查最近工作边界；数据获取、指标清晰度、方法可行性或贡献有效性不通过时重写。

产出：

```text
logs/idea_review_round_<n>.md
logs/literature_evidence.jsonl
idea_optimized.md
```

只有审核明确给出 `accept-to-develop` 或等价通过，才进入论文执行。审核维度和证据记录使用 `references/idea-and-data-gate.md`。

如果使用 Idea Lab，写 `logs/idea_lab/idea-lab.json` 并运行：

```bash
python3 scripts/check_idea_report.py check \
  --report logs/idea_lab/idea-lab.json --min-fulltexts 3
```

`BLOCKED` 的候选不能进入 pilot。

## 阶段 2：ACL 草稿与数据构建

使用内置官方 ACL 模板：

```bash
python3 scripts/setup_acl_template.py --target <idea-dir>/paper --engine latex
```

只有论文确实需要 XeLaTeX/LuaLaTeX 时才用 `--engine lualatex`。脚本复制样式依赖并生成 `paper/main.tex`；除非显式 `--force`，否则拒绝覆盖已有文件。

数据构建必须可复现：

- source manifest 和许可证；
- train/dev/test 划分代码及真实计数；
- 泄漏检查；
- 标注协议和审计样例；
- dataset card 和 checksum；
- 能证明端到端可运行的小样本 smoke sample。

产出 `data/dataset_card.md`、`data/splits.json` 和 `logs/data_build.log`。数据/指标协议参考 `references/idea-and-data-gate.md`。

写作前用 `assets/paper-claim-map.example.yaml` 建 `logs/claim_map.yaml`，读 `references/claim-and-style.md`。每个 headline claim 必须指向保存的表、图、实验、证明或分析。运行：

```bash
python3 scripts/check_claim_map.py check \
  --spec logs/claim_map.yaml --root . --strict
```

论文包含数学 task definition、objective、proof、bound、approximation 或 complexity claim 时，按 `assets/derivation-spec.example.yaml` 建 `logs/derivation/derivation.yaml`，读 `references/math-derivation.md`，并运行：

```bash
python3 scripts/check_derivation.py check \
  --spec logs/derivation/derivation.yaml --root . --strict
python3 scripts/math_check.py check \
  --spec logs/derivation/checks.yaml \
  --output logs/derivation/checks.json
python3 scripts/check_math_verification.py check \
  --report reviews/math_verification.md --strict
```

两项检查记录前，数学 claim 不能进入 Abstract 或 Introduction。

写作预算来自 `references/acl-paper-contract.md`：Abstract 150-250、Introduction 800-1,000、Related Work 500-700、Method 1,000-1,500、Experiments 1,000-1,500、Conclusion 150-200，参考文献约 30-50 篇。这些是 8 页 ACL 长文的规划目标，不替代官方页数和模板规则。

写作前读 `references/section-by-section-authoring.md` 和 `references/prose-quality.md`。每次只写一个 section 或 subsection；不要一次生成整篇论文后再补证据。每个单元按“提纲 → 单节草稿 → 数字/引用核对 → 词数/范围检查 → prose/claim 修正 → 整合编译 → 下一节”执行，并保留 section ledger。

## 阶段 3：反馈迭代与 GPU 实验

实现基线、消融、鲁棒性检查和提出的方法。只运行真实实验，不填占位符。比较完整配置；结果与方法冲突时修改 Method 并重跑受影响实验；结果与贡献冲突时收窄或重构 claim。

使用 `references/idea-and-data-gate.md` 的 claim-evidence matrix 和最小充分实验包；不要为了凑数增加无法改变判断的防御性实验。

指标驱动的实现/调参子任务，在基线后用 `scripts/metric_loop.py`：

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-contract.yaml --require-holdout
python3 scripts/metric_loop.py init \
  --config experiment-contract.yaml --run-dir logs/metric-loop-001
```

agent 每次只做一个 scope 内改动，然后调用 `run-iteration`。helper 负责 commit、Verify、Guard、keep/revert 和 TSV。循环结束后运行 `finalize` 做 held-out 验收。循环目录放在 idea 目录或明确的外部 run root。

循环后运行：

```bash
python3 scripts/evals_analyzer.py analyze \
  --tsv logs/metric-loop-001/results.tsv \
  --output logs/metric-loop-001/evals.json
python3 scripts/scientific_regression.py compare \
  --spec logs/scientific-regression.yaml
```

创建 fork 分支前先运行 `scripts/worktree_lab.py schedule`；在 manifest 记录 split/evaluator 哈希。

离开本阶段前必须有：

- 从真实输出计算的主指标；
- 强基线和简单基线；
- 隔离机制的消融；
- 至少一个能区分方法与最近替代方案的决定性实验；
- 错误分析和不确定性（适用时）；
- 完整命令、seed、环境和运行日志。

使用所有可用 GPU，遵循 `references/gpu-orchestration.md`，用 `scripts/gpu_plan.py` 规划。绝不终止他人进程。共驻任务若是 yielding，按接近满容量规划并确认 telemetry 中它确实退让；若是 fixed，预留其显存并与它共跑。准备 shard、基线、消融或评估队列，避免单个任务结束后设备空闲。不要假设固定两张卡。

结果与 Method 一致后再写 Experiments。结果进入论文前运行：

```bash
python3 scripts/experiment_integrity.py check \
  --spec experiment-integrity.yaml \
  --root .
```

## 阶段 4：表格与图

除非 venue 或页数预算要求更少，否则制作 3-4 张单栏结果表和 2-3 张单栏结果图。表格和图必须来自同一最终结果 artifact，不能互相矛盾。

画图前读 `references/figure-contract.md`，写 brief/facts/spec；每张图只承担一个 claim，结果图没有真实数据时保持 placeholder。运行：

```bash
python3 scripts/check_figure_spec.py check \
  --spec docs/figure/spec.yaml --root .
```

当用户提供图像生成说明和风格参考时，生成 teaser 和方法框架图。路由到指定说明文件的 API 或 `imagegen` skill。prompt 文件可能包含 API key：只在运行时读取，不写入 skill、日志或 artifact。调用前读完整说明；生成后逐项核对标签、箭头、实体和数字。图是解释工件，不能承担不存在的证据。

保存：

```text
tables/source/*.csv
tables/final/*.tex
figures/source/*
figures/final/*.pdf
```

## 阶段 5：论文补全与引用审计

根据最终 Method 和结果反向修订 Related Work，然后依次写 Introduction、Abstract 和 Conclusion。只保留最强的有证据贡献。

同样按 section-by-section 循环处理：每次写一个 subsection，随后编译并检查跨 section 术语和计数。不要用一次响应重写整篇论文。

对 Introduction、Abstract 和 Conclusion 应用 `references/prose-quality.md`；整合时不得加入新结果或防御性 limitation 段。
使用 `references/claim-and-style.md` 保持最强有支持 wording，并分配 headline/supporting/table-only 数字。运行 `check_draft_style.py` 作为 warning system，而不是质量分数。

逐条审计引用：

- 作者、标题、venue、年份、页码、DOI/URL；
- claim-to-source 支持；
- 无虚构、重复或错配引用；
- 同期工作和并发投稿。

产出 `reviews/citation_audit.csv` 和核验后的 `paper/refs.bib`；按 `references/acl-paper-contract.md` 第 6 节执行。

## 阶段 6：编译、模拟审稿与最终门

从内置模板的 `main.tex` 编译 ACL PDF；检查页数、Limitations、匿名、参考文献、附录、字体、表、图和 artifact 链接。按 `references/prose-quality.md` 和 `references/react-and-review.md` 做严格 ACL 模拟审稿，修复最重要的前三个拒稿风险，重复直到通过或出现真实 blocker。

必须包含：

```text
paper/main.pdf
paper/source archive
code archive
data artifact 或可复现获取脚本
figures 和 tables
reviews/mock_review_round_<n>.md
artifacts/README.md
stats JSON 和 timeline
```

声明 `READY_FOR_SUPERVISOR_AUDIT` 前：

- 运行 `audit_snapshot.py`，消除所有 `MISSING`、`UNREADABLE`、`INVALID_JSON` 和计数不一致；
- 用 `pdfinfo` 和 `pdftotext` 验证 PDF 可读；
- 验证 abstract、表、dataset card、stats 和 result macros 使用同一最终数据版本；
- 把 method 与 oracle、executor、prior、constructor shortcut 分开；
- 在 data artifact 记录准确的源数据许可/再分发决定。

最终审稿前读 `references/acl-paper-contract.md`、`references/prose-quality.md` 和 `references/react-and-review.md`。完成 `references/arr-submission-compliance.md`，写 `reviews/arr_compliance.md`，覆盖 Responsible NLP Checklist、AI 使用披露、引用完整性、匿名、topic area、contribution type 和 service-contributor 计划；清除所有 desk-reject 风险后才能声明完成。

## 统计与日志

如果用户要求精确 token 总量，必须在阶段 0 前建立 usage-aware 模型 wrapper 或导出 provider usage log。无法取得 usage 的运行标记为 `blocked`，不能伪造或估算。记录 wall-clock、阶段耗时、GPU 利用率、显存、命令、run ID 和 artifact 路径。

使用：

- `scripts/init_idea_run.py` 建立 idea 输出骨架；
- `scripts/setup_acl_template.py` 安装 ACL 模板；
- `scripts/gpu_status.py` 查看 GPU；
- `scripts/gpu_plan.py` 规划共驻与满利用率；
- `scripts/token_ledger.py` 记录每次调用 usage 并汇总精确 token；
- `scripts/record_stats.py` 原子更新 canonical stats。

先读 `references/stats-and-logging.md`。

阶段路由使用 `scripts/acl_orchestrator.py`，持久化 `orchestrator-state.json` 和 `handoff.json`；平台期并行轮次使用 `scripts/worktree_lab.py`，要求所有分支的数据、seed、评估和预算一致。

长任务使用 `scripts/run_state.py` 和 `scripts/stage_gate.py` 作为权威的 done/accepted ledger。只有 `done` 的阶段不是投稿证据；`done` 但未 `accepted` 的阶段恢复时要重新审计。

## 本地 References

- `references/idea-and-data-gate.md`：预检、idea 审核、数据就绪、claim-evidence matrix 和指标 gate。
- `references/gpu-orchestration.md`：多 GPU、共驻任务、饱和和 telemetry。
- `references/acl-paper-contract.md`：ACL/ARR 论文结构、Limitations、表格、图和 artifact。
- `references/section-by-section-authoring.md`：八部分 ACL 写作、逐节证据/引用/词数循环。
- `references/prose-quality.md`：claim-first、去防御性写作、去 AI 味和分节文风。
- `references/react-and-review.md`：迭代上限、模拟审稿、统计/引用核查和停止规则。
- `references/stats-and-logging.md`：统计 schema 和 provenance。
- `references/experiment-loop.md`：有界指标循环、Git keep/revert、Guard 和 holdout。
- `references/acl-orchestrator.md`：ACL archetype、units、plateau 和 state 路由。
- `references/worktree-lab.md`：fresh-context worktree 和 fork 选择规则。
- `references/scientific-control-plane.md`：统一契约、搜索/验收分离、handoff、回归、evals 和 fork 调度。
- `references/run-control.md`：可恢复 done/accepted 状态、阶段 evidence、完整性/provider/预算/watchdog gate 和 checkpoint 语义。
- `references/autoresearch-retrospective.md`：成功/失败模式、anti-oracle/prior gate 和审计修复顺序。
- `references/idea-lab.md`：知识矩阵、gap、候选、novelty/meta-review 和 pilot gate。
- `references/claim-and-style.md`：claim ladder、数字角色、Abstract/Introduction 纪律和 ACL style 检查。
- `references/figure-contract.md`：brief/facts/spec、figure plan、placeholder 和矢量输出。
- `references/math-derivation.md`：符号、假设、推导步骤、SymPy/数值检查和论文位置。
- `references/arr-submission-compliance.md`：ARR desk-reject 规避、Checklist、AI 披露、service contributor 和 resubmission。
- `assets/acl-style-files-master/`：内置官方 ACL LaTeX 样式和示例。
- `assets/ideas-manifest.example.yaml`：可选 idea 顺序清单。
