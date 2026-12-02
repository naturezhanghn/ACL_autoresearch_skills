# Run Autoresearch Paper

## 原理概览

这个 skill 把一个研究想法推进为可复核的 ACL 长论文。它把研究过程拆成连续的决策门，而不是先写一篇看起来完整的论文，再用实验和引用补齐缺口。每一轮工作都必须回答三个问题：当前主张是什么，证据缺口在哪里，下一步最小的决定性动作是什么。

它是独立的 ACL AutoResearch skill；论文写作、实验证据设计、审稿、去 AI 味和去防御性写作规则都从本 skill 的本地 references 加载，不要求外部 CCF 或 Nature skill。

skill 的核心原则是证据先行。想法只有在问题、最近工作差异、数据来源、指标、基线、计算资源和方法路径都能落到具体记录时，才进入执行阶段。实验结果、引用信息、图表数字和统计量必须来自实际产物。无法获得的 token 使用量、缺失的实验结果和未核实的文献信息保留为缺失或阻塞状态，不用估计值或生成内容填充。

## 内置 AutoResearch / ACL 模板

skill 自带完整的官方 ACL LaTeX 模板，不需要在每次任务开始时重新下载：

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
│   ├── README.md
│   └── tests/regression/run_tests.py
└── acl-style-files-master.zip
```

创建论文目录时运行：

```bash
python3 scripts/setup_acl_template.py \
  --target <idea-dir>/paper \
  --engine latex
```

脚本会把 `acl.sty`、`acl_natbib.bst`、`anthology.bib.txt`、`custom.bib` 和模板文档复制到论文目录，并生成 `paper/main.tex`。默认使用 `acl_latex.tex`；需要 XeLaTeX/LuaLaTeX 时用 `--engine lualatex`。目标文件已存在时脚本拒绝覆盖，只有显式传入 `--force` 才会改写。

模板文件是完整的 ACL 样式资料；本地编译仍需要标准 TeX Live 依赖（例如 `inconsolata`、`microtype`、`natbib`、`hyperref`、`geometry`、`caption`、`lineno`），Overleaf 通常已经提供这些包。

模板用于论文装配，不代表可以直接修改官方样式文件。提交前仍要按当前 ACL/ARR 规则检查页数、匿名、Limitations、Responsible NLP Checklist、AI 使用披露和 artifact 要求。

## 研究对象与边界

skill 面向一个或多个研究想法，最终产物按想法隔离保存。每个想法拥有自己的论文、数据、代码、表格、图片、日志、审稿记录和发布工件。这样可以追踪一个主张由哪份数据、哪次运行和哪条引用支持，也可以避免多个想法共享未验证的中间结论。

它负责组织研究、实验、写作、审计和提交检查。它不把模型能力、论文篇幅、数据规模、GPU 数量或研究主题写死在流程里。ACL 与 ARR 的页数、匿名、Limitations、Responsible NLP Checklist 和 AI 使用披露等规则以当前官方要求为准，仓库中的合同文件提供执行检查点。

## 总体工作流

```text
研究想法
  ↓
想法与数据门控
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

每个阶段都使用 ReAct 循环：

1. **Reason**：写出当前主张、证据缺口和需要做出的决定。
2. **Act**：执行一次最小且能改变判断的搜索、编辑、数据检查、代码运行或审稿动作。
3. **Observe**：读取真实的文件、指标、错误、日志或审稿意见。
4. **Revise**：据此修改想法、方法、数据、实验或论文主张。

循环有明确上限。想法与数据最多修订 5 轮，方法与实验最多修订 8 轮，模拟审稿最多修订 4 轮。通过门控后停止，若新的观察无法改变决定也停止，并把阻塞原因和当前工件写入日志。

## 审计与复盘模式

研究流水线不止 `run`。当用户要求检查已有论文、比较多个模型产出、整理失败经验或重做验收时，进入只读 `audit` / `compare` / `report` 路径，不启动新实验：

```bash
python3 scripts/audit_snapshot.py \
  --root <IDEAS_ROOT> \
  --output <AUDIT_SNAPSHOT>
```

快照至少检查 PDF 是否可被 `pdfinfo`/`pdftotext` 读取、正文与 References 页位置、Limitations、tables/figures 数量、citation audit、mock reviews、stats、artifact 与源数据许可状态。任何 `MISSING`、`UNREADABLE`、`INVALID_JSON`、统计口径冲突或原始数据再分发冲突都必须先修复；`READY_FOR_SUPERVISOR_AUDIT` 只表示研究 artifact 可审计，不等于 ARR 可投稿。

三份 `auto_report*.docx` 已阅读并凝练为 [`references/autoresearch-retrospective.md`](references/autoresearch-retrospective.md)。该文件包含成功模式、14 类失败案例、五篇论文的个案教训和修复顺序，重点处理 oracle/executor/top-1/prior shortcut、candidate budget、基率、输出截断、引用支持、源数据许可、token 口径、PDF 页面、匿名路径、image API fallback 与 GPU 共驻。

## 三层自动化与科学控制面

skill 借鉴 Karpathy autoresearch 的“约束 + 指标 + 快速验证 + Git 记忆”，拆成三层，分别解决不同粒度的问题。

### 第一层：单个实验的 Metric Loop

适用于“实现一个模块、提升一个验证集指标、降低错误数”这类有机械信号的工作。

```text
baseline
  → agent 做一个受 Scope 限制的修改
  → git commit
  → Verify 输出数值
  → Guard 检查行为
  → keep 或 git revert
  → results.tsv
```

入口：

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-loop.yaml --require-holdout
python3 scripts/metric_loop.py init --config experiment-loop.yaml --run-dir logs/metric-loop-001
python3 scripts/metric_loop.py run-iteration --run-dir logs/metric-loop-001 --description "..."
python3 scripts/metric_loop.py finalize --run-dir logs/metric-loop-001
python3 scripts/evals_analyzer.py analyze --tsv logs/metric-loop-001/results.tsv
```

这里的 Verify 只负责寻找候选；最终论文主张还必须经过独立 holdout、科学回归门和 claim audit。`metric_loop.py` 和 orchestrator 都会写 `handoff.json`。详细字段见 [`references/experiment-loop.md`](references/experiment-loop.md) 与 [`references/scientific-control-plane.md`](references/scientific-control-plane.md)。

### 第二层：ACL Research Orchestrator

用于决定当前研究最缺哪类证据，而不是直接优化一个论文分数。它有 ACL 专用 archetype：

- `idea-to-paper`
- `pilot`
- `baseline-repro`
- `experiment-blocked`
- `paper-ready`
- `citation-audit`
- `submission-ready`

它记录 `units_remaining`、当前 hop、pending verify、plateau 和人工门。idea/data 与 submission 永远需要人工确认。

```bash
python3 scripts/acl_orchestrator.py init \
  --contract logs/contract_snapshot.json \
  --success-predicate "held-out evidence and all paper gates recorded" \
  --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py next-hop --state logs/orchestrator-state.json
python3 scripts/acl_orchestrator.py record --state logs/orchestrator-state.json \
  --outcome progressed --units-remaining 7 --artifact reviews/idea_review_round_1.md
```

详细规则见 [`references/acl-orchestrator.md`](references/acl-orchestrator.md)。

### 第三层：Git Worktree Lab

当 Metric Loop 进入平台期，或者多个真正不同的实验可以并行运行时，用 Git worktree 隔离 fresh-context 分支。默认一半分支随机探索，一半接收 Advisor 分配的不同实验。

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

脚本只创建 worktree、brief 和 manifest，不启动 agent、不合并、不推送、不删除。manifest 记录 split/evaluator 哈希、seed、总预算、分支预算和触发方式；各分支必须使用同一数据切分、评估脚本和预算，最后由主 agent 或人审阅 winner。详细规则见 [`references/worktree-lab.md`](references/worktree-lab.md)。

三层之上有一个共享的 Scientific Control Plane：统一契约、`success_predicate`、checkpoint、handoff、科学回归和 TSV 趋势分析。完整规则见 [`references/scientific-control-plane.md`](references/scientific-control-plane.md)。

## 七个关键原理

### 1. 先验证研究问题，再分配计算资源

执行大规模实验前，必须形成具体问题、可检验主张、最近工作差异、数据路线、指标定义、基线矩阵和最小决定性实验。数据的许可、划分单位、泄漏风险、样本量与存储方式必须可说明。每个指标都需要金标准来源、计算规则和人工或自动验证方案。只有小规模 pilot 证明方法和基线能运行后，才进入长期 GPU 任务。

### 2. 把想法审查和论文写作分开

想法审查关注研究价值、重叠风险、数据可得性、指标是否能区分方法和最近替代方案。论文写作关注如何准确表达已经得到的证据。Related Work 和 Method 在预检通过后起草，完整实验结果产生后再反向更新 Related Work，避免先写故事再选择证据。

### 3. 用对照实验隔离机制贡献

实验至少包含强基线、简单基线、消融、鲁棒性检查和一个能区分最近替代方案的决定性测试。完整配置必须保持可比，包括数据、预处理、提示、模型、训练预算、随机种子和评估脚本。若结果与 Method 或贡献主张冲突，需要修改方法或收窄主张并重跑受影响实验。

### 4. 让表格和图片来自同一结果源

表格、曲线、误差分析和论文文字都从最终结果文件生成。结果表不手工抄写，图片不使用与表格不同的精度或数据版本。默认准备 3–4 张单栏结果表和 2–3 张单栏结果图，再根据 ACL 页数和主论点缩减。Teaser 与框架图用于解释方法和验证流程，不能用来制造不存在的实验结果。

### 5. 把引用当作可审计证据

每条关键论断都要回到权威原始记录，核对作者、标题、 venue、年份、页码、DOI 或 URL，以及引用是否真的支持这句话。引用数量不能替代引用质量。未经核实的并发论文、产品描述、预印本和基准结果必须标注其证据范围，不能合并成更强的 SOTA 或因果结论。最终输出 `citation_audit.csv` 与核实后的 `refs.bib`。

### 6. 用真实统计和日志描述研究过程

每个想法都要有一份统计 JSON 和一份可读时间线。日志记录阶段、命令、运行 ID、数据和模型版本、GPU 使用、内存、耗时、产物路径和阻塞信息。模型调用的 prompt、completion、total token 只有在 provider 日志或 usage-aware wrapper 提供时才写入。缺少 usage 的调用记录为 `null` 并标记 `blocked`，不使用估计数字。

Metric Loop 额外写 `results.tsv`、`loop_state.json`、`holdout.json`、`summary.json` 和 `handoff.json`；Orchestrator 额外写 `orchestrator-state.json`、checkpoint 与 `handoff.json`；Worktree Lab 额外写 `manifest.json`、branch brief 和 `winner.json`。这些文件与 canonical stats 交叉引用，不替代它。

### 7. 独立写作与审稿，不依赖外部 skill

论文以最终证据支撑的最强贡献为主线，采用问题 → 缺口 → 机制 → 证据 → 影响的论证链。`references/prose-quality.md` 内化去 AI 味、去防御性写作、Nature/CCF 式 claim 纪律和 ACL 分节规则；`references/react-and-review.md` 提供本地审稿维度、统计与引用核查、独立 review 协议。不要为了写作或审稿再调用外部 CCF/Nature skill。

### 8. 运行控制、恢复与 fail-closed

长任务使用 `scripts/run_state.py` 维护 `pending / running / done / accepted / failed / blocked / skipped`。`done` 只表示 artifact 写完了，`accepted` 才表示独立确定性、跨家族或人工 gate 通过；同家族 review 只能作为 provisional signal。

`scripts/stage_gate.py` 检查每阶段 evidence；`scripts/experiment_integrity.py` 检查 GT provenance、结果文件和 eval wiring；`provider_probe.py` 校验 provider/JSON 能力；`budget_guard.py` 控制 token/成本/GPU 时间；`watchdog.py` 只检测停滞，不判定质量。普通 checkpoint 默认非阻塞；只有成本、伦理、不可逆操作或用户明确要求时才阻塞。

### 9. Idea Lab、Claim Gate 与 Figure Contract

- `references/idea-lab.md`：知识矩阵、六类 gap、候选生成、full-text novelty review、proposal 和 meta-review。
- `references/claim-and-style.md`：claim evidence ladder、headline/supporting/table-only 数字角色和 ACL prose gate。
- `references/figure-contract.md`：brief/facts/spec、Figure 1 类型、method overview、结果图 placeholder 和矢量输出。

对应的确定性检查器是 `check_idea_report.py`、`check_claim_map.py`、`check_draft_style.py` 和 `check_figure_spec.py`。它们只做结构和证据检查，不替代人工质量判断。

### 10. 数学推导控制面

理论、损失、算法、近似、界和复杂度推导使用 `references/math-derivation.md`：`derivation-spec` 记录 assumption sensitivity、符号、假设、公式-代码映射、推导步骤、边界、falsification 和论文位置；`check_derivation.py` 检查结构完整性；`math_check.py` 用 SymPy 做 symbolic/numeric/gradient/boundary/monotonicity/limit 检查；`check_math_verification.py` 检查数学验收报告；推导 evidence 可以进入 claim map，并在 `run_state` 中形成 `derivation → derivation_code_check` 阶段。

## 阶段说明

### Phase 0：预执行优化

读取 `references/idea-and-data-gate.md`，建立 `logs/preflight.md`。该文件保存最终问题、最近工作边界、数据许可与划分、指标来源、基线、GPU 与存储计划、伦理约束、发布计划，以及 `pass`、`revise` 或 `block` 决定。存在多个想法时，先读取 `references/portfolio-idea-synthesis.md`，建立想法组合表、谱系记录和路线选择。

### Phase 1：想法与文献审查

通过近期文献检索和原始来源核对确认重叠关系。输出 `idea_optimized.md`、逐轮审查记录和 `logs/literature_evidence.jsonl`。只有得到 `accept-to-develop` 或等价通过状态，才进入数据与实验阶段。

### Phase 2：ACL 草稿与数据构建

使用官方 ACL 模板，先完成数据清单、许可、划分、泄漏检查、标注协议、数据卡和 smoke sample。论文结构按 Abstract、Introduction、Related Work、Method、Data、Experimental Setup、Results、Conclusion、Limitations、Ethical considerations、References 和 Appendix 组织。`references/acl-paper-contract.md` 中的字数范围用于规划，不替代当前官方页数和格式规则。

写作必须按 [`references/section-by-section-authoring.md`](references/section-by-section-authoring.md) 的逐节循环执行：每次只写一个 section 或 subsection，先列出 claim/evidence/citation，再写该单元、核对数字与引用、统计词数、做文风与主张修正、整合编译，然后才进入下一单元。禁止一次性输出整篇论文后再补证据；每个小节都要留下 section ledger 记录。

### Phase 3：反馈迭代与 GPU 执行

先用 `scripts/gpu_status.py` 读取所有可见设备和现有进程，再用 `scripts/gpu_plan.py` 生成计划。计划必须考虑全部可用 GPU（可多于两张），自动识别共驻任务并选择 yielding/fixed 策略，不能终止他人进程，也不能因为单个作业结束就让可用 GPU 空闲；需要准备 shard、baseline、ablation 或 evaluation 队列持续利用设备。目标利用率默认 85%，所有运行保存命令、配置、seed、设备、峰值显存、利用率和结果路径。

### Phase 4：表格与图片

读取完整图片提示词后再调用作图工具，图中文字、箭头、实体、编号和数字逐项对照 Method。图片是解释工件，不承担未经实验支持的证据。绘图工具所需的 API key 或其他凭据只能在运行时从用户提供的私有配置读取，不写入 README、脚本、日志、图片元数据、LaTeX、Git 历史或最终工件。作图脚本使用环境变量、命令行参数或受控的本地配置引用凭据，日志只记录 provider、模型、时间和运行状态，不记录完整请求头、完整 URL 查询参数或密钥值。

### Phase 5：论文完成与引用审计

以最终 Method 和结果反向更新 Related Work，再按 Introduction、Abstract、Conclusion 的顺序完成主文。引用审计同时检查元数据、claim-to-source 支持、重复项、同期工作和 BibTeX 一致性。所有数字、统计检验、图表和结论都要能回到保存的结果文件或权威文献。

### Phase 6：编译、模拟审稿与最终门控

从官方模板编译 PDF，检查页数、Limitations、匿名性、字体、表格、图片、引用、附录和工件链接。用 ReAct 审稿循环修复前三个拒稿风险，再运行 `references/arr-submission-compliance.md` 中的检查，完成 Responsible NLP Checklist、AI 使用披露、引用完整性、匿名性、topic area、贡献类型和 service-contributor 计划。

## 目录与脚本分工

```text
run-autoresearch-paper/
├── SKILL.md                         # 可执行的阶段规则与输出契约
├── README.md                        # 原理、边界、流程和安全约束
├── assets/                          # manifest 示例与内置 ACL 模板
│   ├── ideas-manifest.example.yaml
│   ├── acl-style-files-master/      # 内置官方 ACL LaTeX 模板
│   └── acl-style-files-master.zip   # 原始模板归档
├── references/                      # 按阶段加载的详细合同和检查规则
│   ├── autoresearch-retrospective.md # observed success/failure field guide
│   ├── section-by-section-authoring.md # eight-part, unit-by-unit writing loop
│   ├── prose-quality.md             # claim-first, anti-defensive, de-AI prose standard
│   ├── run-control.md               # resumable states, evidence gates, integrity/provider/budget/watchdog
│   ├── idea-lab.md                  # knowledge matrix, gaps, candidates, novelty/meta-review
│   ├── claim-and-style.md           # claim ladder, numeric roles, ACL prose checks
│   ├── figure-contract.md           # brief/facts/spec, figure plan, placeholders
│   ├── math-derivation.md           # symbols, assumptions, derivation steps, math checks
│   └── scientific-control-plane.md  # contract, handoff, regression, evals, fork schedule
└── scripts/
    ├── init_idea_run.py             # 初始化单个想法的输出骨架和统计文件
    ├── setup_acl_template.py        # 把内置 ACL 模板装配到 paper/
    ├── contract_lib.py              # 统一契约规范化与安全筛选
    ├── experiment_contract.py       # 契约验证与快照
    ├── metric_loop.py               # 单实验的指标/Git/Guard/holdout 循环
    ├── acl_orchestrator.py          # ACL 研究阶段路由与 units/plateau 状态
    ├── worktree_lab.py              # fork-and-flush Git worktree 管理
    ├── scientific_regression.py     # baseline/candidate 科学回归门
    ├── evals_analyzer.py            # results.tsv 趋势与平台期分析
    ├── run_state.py                 # done/accepted 状态与断点恢复
    ├── stage_gate.py                # 阶段 evidence 门
    ├── experiment_integrity.py      # GT/结果/eval wiring 完整性审计
    ├── provider_probe.py            # provider 能力与 fail-closed 检查
    ├── budget_guard.py              # token/成本/GPU/审稿预算
    ├── watchdog.py                  # 停滞检测（不判定质量）
    ├── check_idea_report.py         # Idea Lab 证据与 novelty gate
    ├── check_claim_map.py           # claim-to-evidence gate
    ├── check_draft_style.py         # AI 味/防御性写作警告
    ├── check_figure_spec.py         # figure plan 与 placeholder gate
    ├── check_derivation.py          # 推导契约结构门
    ├── math_check.py                # SymPy/数值/梯度/边界检查
    ├── check_math_verification.py   # 数学验收报告结构门
    ├── audit_snapshot.py            # 只读 PDF/artifact/review/stats 快照
    ├── gpu_status.py                # 读取 GPU、进程、显存和利用率
    ├── gpu_plan.py                  # 生成共驻 GPU 调度计划
    ├── record_stats.py              # 原子更新统计记录
    └── token_ledger.py              # 记录并汇总 provider token usage
```

辅助目录：

```text
├── schemas/                         # contract / metric loop / orchestrator / worktree / regression / evals schemas
├── tests/test_automation.py         # 三层自动化集成测试
└── assets/
    ├── experiment-loop.example.yaml
    ├── experiment-contract.example.yaml
    ├── scientific-regression.example.yaml
    ├── experiment-integrity.example.yaml
    ├── providers.example.yaml
    ├── budget.example.yaml
    ├── idea-intake.example.yaml
    ├── idea-lab.example.yaml
    ├── paper-claim-map.example.yaml
    ├── figure-spec.example.yaml
    ├── derivation-spec.example.yaml
    ├── math-checks.example.yaml
    ├── derivation-code.example.py
    ├── derivation-report.example.md
    └── math-verification.example.md
```

运行集成测试：

```bash
python3 -m unittest discover -s tests -v
```

`SKILL.md` 保持触发条件、阶段顺序和硬约束。详细的 ACL 合同、GPU 调度、数据门、审稿循环、统计日志和 ARR 检查放在 `references/`，只有进入对应阶段才加载。`scripts/` 只负责可重复的确定性操作，不把研究结论隐藏在脚本中。

## 输出契约

每个想法目录至少包含以下结构：

```text
<idea-id>/
├── paper/       # LaTeX 源码和最终 PDF
├── data/        # 数据卡、划分、许可与构建日志
├── code/        # 训练、推理、评估和复现实验代码
├── tables/      # source CSV 与 final LaTeX 表格
├── figures/     # source 与 final 图片
├── logs/        # 阶段、命令、GPU、token 和时间线
├── reviews/     # 引用审计、模拟审稿和 ARR 合规
└── artifacts/   # 代码、数据、补充材料和发布说明
```

统计文件放在 `STATS_ROOT` 下，包含状态、阶段、耗时、token、GPU、产物和阻塞项。最终论文只有在 PDF、代码、数据或可复现获取脚本、图片、表格、审稿记录、统计 JSON 和时间线都能追溯时才可声明完成。

## 安全与隐私原则

- 不把 SSH 私钥、API key、访问令牌、密码、cookie 或完整授权请求写入仓库。
- 不在 README、示例配置、绘图脚本、日志、LaTeX、图片元数据和生成的 PDF 中嵌入凭据。
- 共享代码使用环境变量、外部私有配置或平台 secret store，并提供不含真实值的示例配置。
- 运行日志只保留审计所需的 provider、模型、时间、状态和非敏感运行 ID。
- 发布前扫描文本文件、Git 暂存区、忽略规则和生成工件，并运行路径隐私检查。
- 发现敏感信息时先移除工作区和 Git 暂存区中的值，再检查历史提交和远程仓库是否已暴露，必要时轮换凭据。

## 适用范围

这个 skill 适合从研究想法开始、需要真实实验和 ACL 论文交付的任务。它也可以用于已有实验的论文整理，但必须把已有草稿当作待审输入，重新核对数据、指标、引用、配置和结论边界。没有真实结果时可以先完成预检、数据计划和实验骨架，不能把占位符当作已完成论文。
