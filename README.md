# ACL Autoresearch Skills

面向 ACL 长论文的可审计 AutoResearch 技能集。

![AutoResearch overview](autoresearch.png)

这个仓库当前包含一个可独立加载的 Codex skill：`run-autoresearch-paper`。它的目标不是让模型一次性生成一篇“看起来像论文”的文本，而是把研究想法、数据、实验、图表、引用、论文和审稿记录组织成一条可以逐层复核的证据链。

这个 skill 是独立的 ACL AutoResearch 工作流，不依赖外部 `ccf-*` 或 `nature-*` skill；相关的写作、实验设计、审稿、去 AI 味和去防御性写作经验已内化到本地 references。

中文版位于 [`run-autoresearch-paper-cn/`](run-autoresearch-paper-cn/)；脚本、schema 和机器可读状态与英文版保持兼容。

## 这个 skill 解决什么问题

自动科研系统常见的失败方式有几种：

- 创意在问题边界、最近工作差异和数据路线尚未明确时就进入大规模执行；
- 论文先写出来，再寻找能支撑已有叙事的结果；
- 表格和图中的数字与最终结果文件不一致；
- 引文真实存在，但没有真正支持正文中的论断；
- 缺少失败实验、消融和反例；
- token、GPU、耗时和工件状态没有完整记录；
- 作图或图片生成脚本把 API key、访问令牌或私有端点写进代码和日志；
- 自动审稿停留在语言润色，没有形成可执行的拒稿风险闭环。

`run-autoresearch-paper` 用阶段门控和可追踪工件来约束这些风险。研究过程中的每个重要决定都要能回答三个问题：

1. 当前要证明的主张是什么？
2. 证据缺口在哪里？
3. 下一步最小且能改变判断的动作是什么？

只有结果、数据、指标、引用和论文中的表述能互相对上，一个想法才算真正完成。

## 核心设计原则

### 1. 先验证研究问题，再消耗计算

在执行正式实验前，skill 要求先完成研究问题、可检验假设、最近工作边界、数据许可、划分单位、泄漏风险、指标金标准、基线矩阵、GPU 计划和最小决定性实验。小规模 pilot 通过后，才进入长时间任务。

### 2. 研究审查与论文写作分离

Idea review 关注研究价值、重叠风险、数据可得性和实验是否能区分方法。论文写作只表达已经被结果支持的证据。Related Work 和 Method 可以先起草，但必须根据最终实验回写，避免让论文叙事反过来选择证据。

### 3. 用对照实验隔离方法贡献

实验至少要有强基线、简单基线、消融、鲁棒性检查和能区分最近替代方案的决定性测试。比较必须保持数据、预处理、提示、模型、训练预算、随机种子和评估脚本一致。结果与方法冲突时，先修改方法或收窄主张，再重跑受影响的实验。

### 4. 表格、图片和正文使用同一结果源

表格、曲线、误差分析和正文数字都从最终结果文件生成。skill 默认规划 3–4 张单栏结果表和 2–3 张单栏结果图。Teaser 和 framework figure 用来解释方法与流程，不能承担不存在的实验证据。

### 5. 引用是可审计证据

每条关键论断都要回到作者、标题、venue、年份、页码、DOI/URL 和原文支持位置。引用数量不能替代引用质量。预印本、产品页和厂商声明需要单独标注证据范围，不能合并成更强的 SOTA、因果关系或部署结论。

### 6. 统计必须来自真实日志

每个想法都有统计 JSON 和可读时间线。记录阶段、命令、运行 ID、数据与模型版本、GPU、显存、耗时、产物路径和阻塞原因。prompt/completion/total token 只使用 provider 日志或 usage-aware wrapper 提供的真实值。无法取得 usage 时标记为 `null` / `blocked`，不使用估算值。

### 7. 三层自动化与科学控制面，而不是一个论文总分

- **Metric Loop**：局部实验使用 `Goal/Scope/Search Metric/Verify/Guard`，Git commit 后验证，失败自动 revert；
- **ACL Orchestrator**：管理 idea→data→pilot→experiment→paper→citation→review 的阶段状态、`units_remaining` 和 plateau；
- **Worktree Lab**：平台期时创建隔离的 fresh-context Git worktree 分支，按统一数据、seed、评估和预算选 winner。

三层共享一个 **Scientific Control Plane**：统一实验契约、`success_predicate`、checkpoint、`handoff.json`、科学回归门和 TSV 趋势分析。`search_metric` 与 `acceptance_metric` 必须分开；Metric 变好不等于论文结论成立，`STABLE` 或 `units_remaining=0` 也不等于可以投稿。

### 8. 独立写作与审稿标准

论文不是实验日志或项目总结。写作以最终证据支撑的最强贡献为主线，采用问题 → 缺口 → 机制 → 证据 → 影响的论证链。`prose-quality.md` 将去 AI 味、去防御性写作、Nature/CCF 式 claim 纪律和 ACL 分节规则内化到本 skill；审稿使用本地 rubric、统计核查、引用核查和独立 mock review，不需要外部 skill。

### 9. 运行控制、恢复与 fail-closed

长任务用 `run_state.py` 区分 `done` 与 `accepted`：`done` 只表示 artifact 写完，`accepted` 必须有确定性、跨家族或人工 verdict。`stage_gate.py` 检查阶段证据；`experiment_integrity.py` 检查 GT provenance、结果文件和 eval wiring；`provider_probe.py`、`budget_guard.py` 和 `watchdog.py` 分别处理 provider 能力、预算和停滞。普通 checkpoint 非阻塞，只有成本、伦理、不可逆操作等显式 gate 才阻塞。

### 10. Idea Lab、Claim Gate 与 Figure Contract

`idea-lab.md` 把方向探索变成知识矩阵、gap 分类、候选证据、full-text novelty review 和 meta-review；`claim-and-style.md` 规定 claim 证据阶梯和 headline/supporting/table-only 数字；`figure-contract.md` 要求 brief→facts→spec→figure plan，每张图只承担一个 claim。对应脚本为 `check_idea_report.py`、`check_claim_map.py`、`check_draft_style.py`、`check_figure_spec.py`。

### 11. 数学推导控制面

理论、损失、算法、近似、界和复杂度推导使用 `math-derivation.md`：assumption sensitivity、符号表、假设 ledger、公式-代码映射、推导步骤、边界/falsification、SymPy/数值/梯度检查都写成 artifact。`check_derivation.py` 检查契约，`math_check.py` 执行可计算检查，`check_math_verification.py` 检查数学验收报告；没有通过推导 gate 的数学 claim 不进入 Abstract/Introduction。

## 工作流

```text
研究想法
  │
  ├─ Preflight：问题、重叠、数据、指标、GPU、伦理
  ├─ Idea review：value / novelty / feasibility / ACL fit
  ├─ Pilot：真实数据、真实模型、最小可判别实验
  ├─ Full experiment：基线、方法、消融、鲁棒性
  ├─ Paper：结果驱动的表格、图片、方法、讨论
  ├─ Audit：引用、数字、结论、ARR 合规
  ├─ Mock review：ReAct 修复前三拒稿风险
  └─ Final gate：PDF、代码、数据、日志、统计、工件
```

每个阶段都按 ReAct 循环执行：

1. **Reason**：写出当前主张、证据缺口和待决定事项；
2. **Act**：执行一次最小且能改变判断的动作；
3. **Observe**：读取真实文件、指标、日志、错误或审稿意见；
4. **Revise**：据此修改想法、方法、实验、论文或主张。

循环有预设上限：idea/data 最多 5 轮，方法/实验最多 8 轮，mock review 最多 4 轮。门控通过或新观察已不能改变决定时停止，并把阻塞原因写入日志。

## 审计、复盘与经验库

同一 skill 还支持对已有产出的只读审计。`run-autoresearch-paper/scripts/audit_snapshot.py` 会检查每个 idea 的 PDF 可读性、正文/References 页位置、Limitations、tables/figures、citation audit、mock reviews 和 stats，输出机器可读快照。审计模式不启动 GPU，不修改论文，不把 `READY_FOR_SUPERVISOR_AUDIT` 误写成投稿完成。

三份 `auto_report*.docx` 的经验已凝练到 [`run-autoresearch-paper/references/autoresearch-retrospective.md`](run-autoresearch-paper/references/autoresearch-retrospective.md)，并与本工作区五篇论文的实际经验合并。重点记录成功模式、14 类失败案例、五篇论文个案教训和修复顺序；核心是区分 search signal、paper claim、research artifact pass 与 ARR submission。

论文写作不能一次性生成全篇。八部分和每个 subsection 按 `section-by-section-authoring.md` 的“提纲 → 单节草稿 → 证据/引用核对 → 词数 → 文风/主张修正 → 整合编译”循环，逐节反复矫正。

审计前先运行：

```bash
python3 run-autoresearch-paper/scripts/audit_snapshot.py \
  --root <IDEAS_ROOT> \
  --output <AUDIT_SNAPSHOT>
```

## Skill 组成

```text
ACL_autoresearch_skills/
├── README.md
├── autoresearch.png
└── run-autoresearch-paper/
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
    │   ├── acl-style-files-master/      # 完整 AutoResearch / ACL LaTeX 模板
    │   └── acl-style-files-master.zip   # 原始归档
    ├── schemas/                         # contract / run state / evidence / integrity / provider / budget / loop / worktree
    ├── tests/test_automation.py
    ├── references/
    │   ├── acl-paper-contract.md
    │   ├── arr-submission-compliance.md
    │   ├── autoresearch-retrospective.md
    │   ├── section-by-section-authoring.md
    │   ├── gpu-orchestration.md
    │   ├── idea-and-data-gate.md
    │   ├── portfolio-idea-synthesis.md
    │   ├── react-and-review.md
    │   ├── prose-quality.md
    │   ├── run-control.md
    │   ├── idea-lab.md
    │   ├── claim-and-style.md
    │   ├── figure-contract.md
    │   ├── math-derivation.md
    │   ├── scientific-control-plane.md
    │   └── stats-and-logging.md
    └── scripts/
        ├── init_idea_run.py
        ├── setup_acl_template.py
        ├── contract_lib.py
        ├── experiment_contract.py
        ├── metric_loop.py
        ├── acl_orchestrator.py
        ├── worktree_lab.py
        ├── scientific_regression.py
        ├── evals_analyzer.py
        ├── run_state.py
        ├── stage_gate.py
        ├── experiment_integrity.py
        ├── provider_probe.py
        ├── budget_guard.py
        ├── watchdog.py
        ├── check_idea_report.py
        ├── check_claim_map.py
        ├── check_draft_style.py
        ├── check_figure_spec.py
        ├── check_derivation.py
        ├── math_check.py
        ├── check_math_verification.py
        ├── audit_snapshot.py
        ├── gpu_status.py
        ├── gpu_plan.py
        ├── record_stats.py
        └── token_ledger.py
```

### `SKILL.md`

定义 skill 的触发条件、阶段顺序、输入、输出、硬门控、执行规则和最终验收要求。模型进入任务后先读这一层，再按当前阶段加载对应 reference。

### `references/`

- `idea-and-data-gate.md`：研究问题、数据许可、split、指标和 pilot 门控；
- `portfolio-idea-synthesis.md`：多 idea 的比较、谱系与路线选择；
- `autoresearch-retrospective.md`：三份审计报告与五篇论文实践凝练的成功/失败模式、审计和修复顺序；
- `section-by-section-authoring.md`：ACL 八部分预算、逐 section/subsection 写作循环、section ledger 和整合门禁；
- `acl-paper-contract.md`：ACL 论文结构、表格、图片、引用和工件要求；
- `react-and-review.md`：审稿循环、拒稿风险和修订策略；
- `prose-quality.md`：本地化的 claim-first 写作、去 AI 味、去防御性写作和分节文风规则；
- `run-control.md`：可恢复 done/accepted 状态、阶段 evidence、完整性/provider/预算/watchdog gate 和 checkpoint 语义；
- `idea-lab.md`：知识矩阵、六类 gap、候选生成、full-text novelty review 和 proposal gate；
- `claim-and-style.md`：claim 证据阶梯、数字角色、Abstract/Introduction 纪律和 ACL style 检查；
- `figure-contract.md`：brief/facts/spec、Figure 1 类型、method overview、结果图 placeholder 和矢量输出；
- `math-derivation.md`：符号、假设、推导步骤、数学检查和 paper placement；
- `scientific-control-plane.md`：统一契约、搜索/验收分离、handoff、科学回归、趋势分析和 fork 调度；
- `stats-and-logging.md`：token、耗时、GPU、运行状态和统计记录；
- `gpu-orchestration.md`：多 GPU、共驻任务和安全资源规划；
- `arr-submission-compliance.md`：ARR 页数、匿名、Limitations、Checklist、AI 使用披露和 desk-reject 检查。

### `scripts/`

- `init_idea_run.py`：创建单个 idea 的论文、数据、代码、表格、图片、日志、审稿和 artifact 目录；
- `setup_acl_template.py`：把自带 ACL 模板装配到指定 `paper/` 目录，默认生成 `main.tex`；
- `contract_lib.py`：统一实验契约的加载、规范化、字段检查和命令安全筛选；
- `experiment_contract.py`：验证契约并输出 `contract_snapshot.json`；
- `metric_loop.py`：执行单实验 baseline → 单点修改 → commit → Verify/Guard → keep/revert → holdout，并写 `handoff.json`；
- `acl_orchestrator.py`：维护 ACL 阶段管线、`success_predicate`、units remaining、pending verify、checkpoint、handoff 和下一 gate；
- `worktree_lab.py`：为 fork-and-flush 调度、创建 Git worktree、记录协议哈希和 winner；
- `scientific_regression.py`：比较 baseline/candidate 的指标与 split/evaluator/泄漏不变量，输出 `STABLE / REVISE`；
- `evals_analyzer.py`：分析 `results.tsv` 的平台期、keep/discard、Guard 失败和指标振荡；
- `run_state.py`：维护 `pending/running/done/accepted`、断点恢复和接受凭证；
- `stage_gate.py`：检查阶段 evidence 和 artifact，阻止静默跳步；
- `experiment_integrity.py`：检查 GT provenance、结果文件和 eval wiring；
- `provider_probe.py`：检查 provider 配置和 chat/JSON 能力，失败时 fail-closed；
- `budget_guard.py`：检查 token、成本、GPU 时间和 reviewer 调用预算；
- `watchdog.py`：检测停滞心跳，不判定研究质量；
- `check_idea_report.py`：检查 Idea Lab 的 full-text 证据、gap、候选和 novelty gate；
- `check_claim_map.py`：检查每个 claim 是否有真实 artifact 支撑；
- `check_draft_style.py`：报告 AI 味和防御性写作模式；
- `check_figure_spec.py`：检查 figure plan、placeholder 和结果图 source；
- `check_derivation.py`：检查符号/假设/推导/检查/论文位置契约；
- `math_check.py`：执行 symbolic/numeric/gradient/boundary/monotonicity/limit 检查；
- `check_math_verification.py`：检查数学验收报告的 required sections 和占位符；
- `gpu_status.py`：查看 GPU、显存、利用率和现有进程；
- `gpu_plan.py`：规划多卡和共驻任务，避免终止其他人的进程；
- `record_stats.py`：以原子方式更新阶段、耗时、GPU、token 和产物记录；
- `token_ledger.py`：按模型调用记录 usage，并汇总到统计文件。
- `audit_snapshot.py`：只读扫描 PDF、正文页位置、Limitations、表图、审稿、stats 和 artifact 状态。

## 安装与使用

### 1. 克隆仓库

```bash
git clone git@github.com:naturezhanghn/ACL_autoresearch_skills.git
```

### 2. 放到 Codex skills 目录

把 `run-autoresearch-paper` 目录复制到你的 Codex skill 搜索路径。不同环境的 skill 根目录可能不同；保持 `SKILL.md` 位于复制后的 skill 根目录即可。

```bash
cp -R ACL_autoresearch_skills/run-autoresearch-paper \
  /path/to/codex/skills/run-autoresearch-paper
```

重新加载 Codex 后，通过 `/skills` 或对应客户端的 skill 列表确认 `run-autoresearch-paper` 已出现。

### 3. 装配内置 AutoResearch / ACL 模板

```bash
cd ACL_autoresearch_skills
python3 run-autoresearch-paper/scripts/setup_acl_template.py \
  --target /path/to/your-paper/paper \
  --engine latex
```

默认模板是 `run-autoresearch-paper/assets/acl-style-files-master/`，无需联网下载。需要 LuaLaTeX/XeLaTeX 时把 `--engine` 改为 `lualatex`。脚本默认不覆盖已有文件，只有显式 `--force` 才会覆盖。

### 4. 典型触发方式

```text
用 run-autoresearch-paper 把这个 idea 做成 ACL 长论文；
先做 idea/data gate，不要直接跑全量实验。
```

```text
检查这篇已有论文的数据、指标、引用、图表和统计是否一致，
然后按 ARR 要求做最终提交检查。
```

```text
比较三个候选 idea 的研究价值、最近工作重叠、数据可行性和 pilot 计划，
选择一个进入执行。
```

```text
从已有实验目录恢复：先读取 stats、timeline、results 和 paper source，
找出缺失工件，再继续做引用审计和 mock review。
```

## 标准输出结构

每个 idea 使用独立目录，避免多个研究共享未验证的中间结论：

```text
<idea-id>/
├── paper/       # ACL LaTeX 源码、编译配置和最终 PDF
├── data/        # 数据卡、split、许可、校验与构建日志
├── code/        # 训练、推理、评估、表格与统计代码
├── tables/      # source CSV 与 final LaTeX
├── figures/     # source plotting code / data 与 final PDF
├── logs/        # 阶段、命令、运行 ID、GPU、token、耗时和阻塞
├── reviews/     # citation audit、mock review、ARR compliance
└── artifacts/   # 代码、数据、补充材料与发布说明
```

统计文件通常保存在独立的 `STATS_ROOT`，每个 idea 至少有一份 `<idea-id>_stats.json` 和一份 `<idea-id>_timeline.log`。

## 完成判定

一个 idea 只有在以下内容都可追溯时才可标记完成：

- 论文 PDF 能由源码重新编译；
- 结果数字能回到保存的 JSONL/CSV/日志；
- 表格和图由同一结果版本生成；
- 关键引用有 claim-to-source 审计；
- 方法、基线和消融配置完整；
- Limitations、伦理说明和 AI 使用披露齐全；
- 模拟审稿的主要拒稿风险已修复或明确保留；
- token、耗时、GPU 和运行状态有真实记录；
- 代码、数据或可复现获取脚本、图片、表格、审稿记录和统计文件都存在。

GPU 调度是完成判定的一部分：必须发现全部可用设备、识别共驻任务，并用 shard、基线、消融或评估队列持续维持目标利用率；不能习惯性只使用 GPU 0/1，也不能让可用设备空闲。

## 安全与密钥处理

仓库禁止提交以下内容：

- SSH 私钥、API key、访问令牌、密码、cookie；
- 完整授权请求头、带签名的 URL 或查询参数；
- `.env`、provider 私有配置和本地凭据文件；
- 含凭据的日志、LaTeX、图片元数据、PDF 或 artifact。

### 作图与图片生成

作图工具或图片生成接口需要凭据时，只允许在运行时从环境变量、命令行参数或平台 secret store 读取。凭据不得写入：

- README、示例配置或代码仓库；
- 绘图脚本、prompt 文件、日志或命令历史；
- 图片 EXIF/metadata、LaTeX、PDF 或最终 artifact；
- Git 暂存区和提交历史。

日志只记录 provider、模型名、时间、状态和非敏感 run ID，不记录完整请求头、完整 URL 或密钥值。

发布前建议执行：

```bash
git grep -n -I -E 'sk-[A-Za-z0-9_-]{20,}|github_pat_|hf_[A-Za-z0-9]{30,}|BEGIN .*PRIVATE KEY|Bearer [A-Za-z0-9._-]{20,}'
```

如果发现凭据暴露，应先删除工作区和暂存区中的值，再检查历史提交和远程仓库，并轮换受影响的凭据。仅删除当前文件不能消除 Git 历史中的泄露。

## 文档入口

- 仓库首页：本文件；
- skill 的完整原理和执行说明：[`run-autoresearch-paper/README.md`](run-autoresearch-paper/README.md)；
- 可执行规则：[`run-autoresearch-paper/SKILL.md`](run-autoresearch-paper/SKILL.md)；
- ACL 写作与图表合同：[`run-autoresearch-paper/references/acl-paper-contract.md`](run-autoresearch-paper/references/acl-paper-contract.md)；
- 内置 ACL 模板：[`run-autoresearch-paper/assets/acl-style-files-master/README.md`](run-autoresearch-paper/assets/acl-style-files-master/README.md)；
- 模板来源与校验信息：[`run-autoresearch-paper/assets/ACL_TEMPLATE_PROVENANCE.md`](run-autoresearch-paper/assets/ACL_TEMPLATE_PROVENANCE.md)；
- 统计与 token 记录：[`run-autoresearch-paper/references/stats-and-logging.md`](run-autoresearch-paper/references/stats-and-logging.md)；
- 写作与审稿质量：[`run-autoresearch-paper/references/prose-quality.md`](run-autoresearch-paper/references/prose-quality.md)；
- 运行控制与恢复：[`run-autoresearch-paper/references/run-control.md`](run-autoresearch-paper/references/run-control.md)；
- 科学控制面：[`run-autoresearch-paper/references/scientific-control-plane.md`](run-autoresearch-paper/references/scientific-control-plane.md)；
- ARR 提交检查：[`run-autoresearch-paper/references/arr-submission-compliance.md`](run-autoresearch-paper/references/arr-submission-compliance.md)。
- 经验与失败模式：[`run-autoresearch-paper/references/autoresearch-retrospective.md`](run-autoresearch-paper/references/autoresearch-retrospective.md)。

## 适用范围

适合：

- 从研究想法开始，需要真实数据、真实实验和 ACL 论文交付；
- 对已有实验做系统整理，补齐数据、指标、引用、图表、审稿和统计；
- 多个 idea 的优先级比较和路线选择；
- 已有草稿的引用、数字、结论和格式审计；
- 需要把研究过程留给后续人员复核和继续执行的场景。

不适合：

- 只有占位符却要求直接生成“已录用论文”；
- 用 LLM judge 代替所有真实实验；
- 伪造引用、结果、token、耗时或用户研究；
- 绕过 ACL/ARR 的匿名、伦理、Limitations 和 AI 使用披露要求。

## 维护约定

- 修改 skill 规则时同步检查 `SKILL.md`、对应 reference 和 README；
- 新增脚本时提供 `--help`、输入/输出说明和失败状态；
- 任何示例配置只使用占位符；
- 变更后至少运行一次脚本语法检查、README 链接检查和敏感信息扫描；
- 提交信息应说明修改的是流程门控、论文合同、统计、GPU、安全还是文档。
