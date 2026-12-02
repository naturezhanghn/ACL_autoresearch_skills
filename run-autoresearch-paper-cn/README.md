# ACL AutoResearch 论文流水线

## 概述

这个 skill 把一个研究想法推进为可复核的 ACL 长论文。它把研究过程拆成连续决策门，而不是先写出一篇看起来完整的论文，再反向寻找证据。

核心原则是证据先行。只有问题、最近工作差异、数据来源、指标、基线、算力和方法路径都能落到具体记录时，idea 才进入执行阶段。实验数字、引用、表格和图必须来自真实产物；缺失的 token、结果或文献信息保持缺失或阻塞，不能用估计值补齐。

这是一个独立的 ACL AutoResearch skill，不依赖外部 `ccf-*` 或 `nature-*` skill。写作、实验设计、审稿、去 AI 味和去防御性写作规则都在本目录的 `references/` 中。

为保持与英文版脚本、schema 和历史 artifact 的兼容，Python CLI 参数、JSON key、状态值（如 `keep`、`discard`、`STABLE`）和机器可读输出仍保留英文；所有面向人的说明、流程、写作和审稿规则已翻译为中文。

## 内置 ACL 模板

```text
assets/
├── acl-style-files-master/
│   ├── acl.sty
│   ├── acl_natbib.bst
│   ├── acl_latex.tex
│   ├── acl_lualatex.tex
│   ├── anthology.bib.txt
│   ├── custom.bib
│   ├── formatting.md
│   └── README.md
└── acl-style-files-master.zip
```

装配论文目录：

```bash
python3 scripts/setup_acl_template.py \
  --target <idea-dir>/paper \
  --engine latex
```

脚本复制 `acl.sty`、`acl_natbib.bst`、`anthology.bib.txt`、`custom.bib` 和模板文档，并生成 `paper/main.tex`。需要 LuaLaTeX 时使用 `--engine lualatex`。已有文件默认不被覆盖，只有显式 `--force` 才允许替换。

模板用于装配论文，不代表可以修改官方样式。提交前仍按当前 ACL/ARR 规则检查页数、匿名、Limitations、Responsible NLP Checklist、AI 使用披露和 artifact 要求。

## 工作流

```text
研究想法
  ↓
Idea 与数据门控
  ↓
文献与最近工作审查
  ↓
数据构建、泄漏检查与指标定义
  ↓
基线、方法、消融与鲁棒性实验
  ↓
结果驱动的表格、图片与论文
  ↓
引用审计、模拟审稿与 ARR 检查
  ↓
ACL PDF、代码、数据、日志与统计工件
```

每个阶段使用 ReAct 循环：

1. **Reason**：写清当前 claim、证据缺口和待决定事项。
2. **Act**：做一个最小且能改变判断的搜索、编辑、数据检查、代码运行或审稿动作。
3. **Observe**：读取真实文件、指标、错误、日志或审稿意见。
4. **Revise**：据此修改 idea、方法、数据、实验或论文 claim。

默认上限：idea/data 5 轮，方法与实验 8 轮，模拟审稿 4 轮。门控通过，或新观察无法再改变决定时停止；把 blocker 和当前产物写入日志。

## 三层自动化与科学控制面

### 第一层：实验指标循环

适用于“实现一个模块、提高 dev 指标、降低错误数”等有机械信号的任务。

```text
baseline
  → agent 做一个 Scope 内改动
  → git commit
  → Verify 输出数值
  → Guard 检查行为
  → keep 或 git revert
  → results.tsv
```

入口：

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-contract.yaml --require-holdout
python3 scripts/metric_loop.py init \
  --config experiment-contract.yaml --run-dir logs/metric-loop-001
python3 scripts/metric_loop.py run-iteration \
  --run-dir logs/metric-loop-001 --description "..."
python3 scripts/metric_loop.py finalize --run-dir logs/metric-loop-001
python3 scripts/evals_analyzer.py analyze \
  --tsv logs/metric-loop-001/results.tsv
```

Verify 只负责寻找候选；最终论文主张还必须经过独立 holdout、科学回归和 claim audit。`metric_loop.py` 与 orchestrator 都写 `handoff.json`。详见 `references/experiment-loop.md` 和 `references/scientific-control-plane.md`。

### 第二层：ACL 研究编排器

它决定当前研究最缺哪类证据，而不是直接优化一个论文分数。ACL archetype 包括：

- `idea-to-paper`
- `pilot`
- `baseline-repro`
- `experiment-blocked`
- `paper-ready`
- `citation-audit`
- `submission-ready`

它记录 `units_remaining`、当前 hop、`pending_verify`、`success_predicate`、`predicate_status`、checkpoint 和 plateau。idea/data 与 submission 永远需要人工确认。

```bash
python3 scripts/acl_orchestrator.py init \
  --contract logs/contract_snapshot.json \
  --success-predicate "held-out evidence and all paper gates recorded" \
  --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py next-hop \
  --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py record \
  --state logs/orchestrator-state.json \
  --outcome progressed --units-remaining 7 \
  --artifact reviews/idea_review_round_1.md
```

详见 `references/acl-orchestrator.md`。

### 第三层：Git Worktree Lab

当指标循环进入平台期，或存在多个真正不同的实验可以并行时，用 Git worktree 隔离 fresh-context 分支。默认一半随机探索，一半接收 Advisor 分配的不同实验。

```bash
python3 scripts/worktree_lab.py schedule \
  --iterations 30 --current-iteration 10 \
  --last-fork-iteration 0 --iterations-since-keep 0

python3 scripts/worktree_lab.py create \
  --repo /path/to/repo \
  --root logs/fork-round-01 \
  --count 4 \
  --guided-fraction 0.5 \
  --iteration-budget 30 \
  --round-trigger scheduled \
  --split-hash "$SPLIT_HASH" \
  --evaluator-hash "$EVALUATOR_HASH" \
  --seed 13 \
  --assignment "experiment A" \
  --assignment "experiment B" \
  --goal "improve held-out macro-F1" \
  --metric heldout_macro_f1 \
  --direction higher_is_better
```

脚本只创建 worktree、brief 和 manifest，不启动 agent、不合并、不推送、不删除。manifest 记录 split/evaluator 哈希、seed、总预算、分支预算和触发方式；所有分支必须使用同一数据切分、评估脚本和预算。详见 `references/worktree-lab.md`。

### 科学控制面

三层共享统一实验契约、`success_predicate`、checkpoint、`handoff.json`、科学回归和 TSV 趋势分析。`search_metric` 与 `acceptance_metric` 必须分开；`STABLE`、`DONE` 和 `units_remaining=0` 都不是投稿许可。完整规则见 `references/scientific-control-plane.md`。

## 关键原则

### 1. 先验证研究问题，再消耗计算

在正式实验前形成具体问题、可检验 claim、最近工作差异、数据路线、指标定义、基线矩阵和最小决定性实验。数据许可、split 单位、泄漏风险、样本量和存储必须可说明。每个指标都需要 gold 来源、计算规则和验证方案。小规模 pilot 证明方法和基线可运行后，才进入长任务。

### 2. 研究审核与论文写作分离

Idea review 关注研究价值、重叠风险、数据可得性、指标是否能区分方法和最近替代方案。论文写作只表达已有证据。Related Work 和 Method 可先起草，完整结果产生后再反向更新。

### 3. 用对照实验隔离机制贡献

实验至少包含强基线、简单基线、消融、鲁棒性检查和一个能区分最近替代方案的决定性测试。数据、预处理、提示、模型、训练预算、seed 和评估脚本必须可比。结果与 Method 或贡献冲突时，修改方法或收窄 claim，并重跑受影响实验。

### 4. 表格和图来自同一结果源

表格、曲线、误差分析和正文数字都从最终结果文件生成。默认准备 3-4 张单栏结果表和 2-3 张单栏结果图，再按 ACL 页数和主论点调整。Teaser 和 framework 图解释方法与流程，不能制造不存在的实验证据。

### 5. 引用是可审计证据

每条关键论断都回到权威原始记录，核对作者、标题、venue、年份、页码、DOI/URL，并确认引用真的支持该句。引用数量不能替代质量。未核实的并发论文、产品描述、预印本和基准结果要标注证据边界，不能合并成更强的 SOTA 或因果结论。最终输出 `citation_audit.csv` 和核实后的 `refs.bib`。

### 6. 统计必须来自真实日志

每个 idea 都有统计 JSON 和可读 timeline。记录阶段、命令、run ID、数据/模型版本、GPU、显存、耗时、产物路径和 blocker。prompt/completion/total token 只使用 provider 日志或 usage-aware wrapper 的真实值。无法取得 usage 时写 `null`/`blocked`，不估算。

Metric Loop 额外写 `results.tsv`、`loop_state.json`、`holdout.json`、`summary.json` 和 `handoff.json`；Orchestrator 写 `orchestrator-state.json`、checkpoint 和 `handoff.json`；Worktree Lab 写 `manifest.json`、branch brief 和 `winner.json`。

### 7. 独立写作与审稿

论文以最终证据支撑的最强贡献为主线，采用“问题 → 缺口 → 机制 → 证据 → 影响”的论证链。`references/prose-quality.md` 内化去 AI 味、去防御性写作、Nature/CCF 式 claim 纪律和 ACL 分节规则；`references/react-and-review.md` 提供本地审稿维度、统计/引用核查和独立 review 协议。

### 8. 运行控制、恢复与 fail-closed

长任务使用 `scripts/run_state.py` 维护 `done / accepted / failed / blocked`。`done` 只表示 artifact 写完，`accepted` 必须有确定性、跨家族或人工 verdict。`stage_gate.py` 检查阶段 evidence；`experiment_integrity.py` 检查 GT provenance、结果文件和 eval wiring；`provider_probe.py`、`budget_guard.py`、`watchdog.py` 分别处理 provider 能力、预算和停滞。普通 checkpoint 默认非阻塞，只有成本、伦理、不可逆操作或用户明确要求时才阻塞。

### 9. Idea Lab、Claim Gate 与 Figure Contract

- `references/idea-lab.md`：知识矩阵、六类 gap、候选、full-text novelty review、proposal 和 meta-review。
- `references/claim-and-style.md`：claim evidence ladder、headline/supporting/table-only 数字和 ACL prose gate。
- `references/figure-contract.md`：brief/facts/spec、Figure 1 类型、method overview、结果图 placeholder 和矢量输出。

确定性检查器：`check_idea_report.py`、`check_claim_map.py`、`check_draft_style.py`、`check_figure_spec.py`。它们只做结构和证据检查，不替代人工质量判断。

### 10. 数学推导控制面

理论、损失、算法、近似、界和复杂度推导使用 `references/math-derivation.md`：`derivation-spec` 记录 assumption sensitivity、符号、假设、公式-代码映射、推导步骤、边界、falsification 和论文位置；`check_derivation.py` 检查结构；`math_check.py` 用 SymPy 检查 symbolic/numeric/gradient/boundary/monotonicity/limit；`check_math_verification.py` 检查数学验收报告；推导 evidence 可进入 claim map，并形成 `derivation → derivation_code_check` 阶段。

## 阶段说明

### 阶段 0：执行前优化

读 `references/idea-and-data-gate.md`，建立 `logs/preflight.md`，记录问题、最近工作边界、数据许可与 split、指标来源、基线、GPU/存储计划、伦理约束、发布计划，以及 `pass/revise/block`。多个 idea 时先读 `references/portfolio-idea-synthesis.md`。

### 阶段 1：Idea 与文献审查

检索近期文献并核对原始来源，输出 `idea_optimized.md`、逐轮 review 记录和 `logs/literature_evidence.jsonl`。只有得到 `accept-to-develop` 或等价通过，才进入数据与实验。

### 阶段 2：ACL 草稿与数据构建

使用官方 ACL 模板，先完成数据清单、许可、split、泄漏检查、标注协议、dataset card 和 smoke sample。论文结构按 Abstract、Introduction、Related Work、Method、Data、Experimental Setup、Results、Conclusion、Limitations、Ethical considerations、References、Appendix 组织。字数范围是规划目标，不替代官方页数和格式。

写作按 `references/section-by-section-authoring.md` 和 `references/prose-quality.md` 逐节执行；每次只写一个 section/subsection，核对 claim、证据、数字、引用和词数，再整合编译。禁止一次生成整篇后再补证据。

### 阶段 3：反馈迭代与 GPU 执行

用 `scripts/gpu_status.py` 读取所有可见设备和进程，用 `scripts/gpu_plan.py` 生成共驻与利用计划。不能终止他人进程，不能因为单个作业结束就让设备空闲。目标利用率默认 85%，保存命令、配置、seed、设备、显存、利用率和结果路径。

### 阶段 4：表与图

先读完整图像说明，再调用指定 API 或 `imagegen`。图中文字、箭头、实体、编号和数字逐项对照 Method。API key 只在运行时读取，不写入 README、脚本、日志、图片元数据、LaTeX 或 artifact。

### 阶段 5：论文补全与引用审计

根据最终 Method 和结果反向更新 Related Work，再按 Introduction、Abstract、Conclusion 顺序完成主文。引用审计同时检查元数据、claim-to-source 支持、重复项、同期工作和 BibTeX 一致性。

### 阶段 6：编译、模拟审稿与最终门

编译 ACL PDF，检查页数、Limitations、匿名、字体、表、图、引用、附录和 artifact 链接。按 `references/react-and-review.md` 做严格模拟审稿，修复前三个拒稿风险。完成 `references/arr-submission-compliance.md` 和 `reviews/arr_compliance.md`，覆盖 Responsible NLP Checklist、AI 使用披露、引用完整性、匿名、topic area、contribution type 和 service-contributor 计划。

## 目录

```text
run-autoresearch-paper-cn/
├── SKILL.md
├── README.md
├── assets/
│   ├── ideas-manifest.example.yaml
│   ├── experiment-contract.example.yaml
│   ├── experiment-loop.example.yaml
│   ├── scientific-regression.example.yaml
│   ├── experiment-integrity.example.yaml
│   ├── providers.example.yaml
│   ├── budget.example.yaml
│   ├── idea-intake.example.yaml
│   ├── idea-lab.example.yaml
│   ├── paper-claim-map.example.yaml
│   ├── figure-spec.example.yaml
│   ├── derivation-spec.example.yaml
│   ├── math-checks.example.yaml
│   ├── derivation-code.example.py
│   ├── derivation-report.example.md
│   ├── math-verification.example.md
│   ├── acl-style-files-master/
│   └── acl-style-files-master.zip
├── references/
├── schemas/
├── scripts/
└── tests/test_automation.py
```

## 输出契约

```text
<idea-id>/
├── paper/
├── data/
├── code/
├── tables/
├── figures/
├── logs/
├── reviews/
└── artifacts/
```

统计文件放在 `STATS_ROOT`，每个 idea 至少有一份 `<idea-id>_stats.json` 和 `<idea-id>_timeline.log`。只有 PDF、代码、数据/获取脚本、图、表、审稿记录、stats 和 timeline 都可追溯时，才可声明完成。

## 安全与隐私

- 不提交 SSH 私钥、API key、访问令牌、密码、cookie 或完整授权请求。
- 不在 README、示例配置、绘图脚本、日志、LaTeX、图片元数据或 PDF 中嵌入凭据。
- 共享代码使用环境变量、外部私有配置或平台 secret store，并提供无真实值的示例。
- 日志只保留 provider、模型、时间、状态和非敏感 run ID。
- 发布前扫描文本、Git 暂存区、忽略规则和生成工件，并运行路径隐私检查。
- 发现敏感信息时先移除工作区和暂存区中的值，再检查历史提交和远端，必要时轮换凭据。

## 适用范围

适合从研究想法开始、需要真实实验和 ACL 论文交付的任务；也适合把已有实验整理成论文，但必须把旧草稿当作待审输入，重新核对数据、指标、引用、配置和结论边界。没有真实结果时可以先完成预检、数据计划和实验骨架，不能把占位符当作已完成论文。
