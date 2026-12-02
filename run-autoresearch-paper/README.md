# Run Autoresearch Paper

## 原理概览

这个 skill 把一个研究想法推进为可复核的 ACL 长论文。它把研究过程拆成连续的决策门，而不是先写一篇看起来完整的论文，再用实验和引用补齐缺口。每一轮工作都必须回答三个问题：当前主张是什么，证据缺口在哪里，下一步最小的决定性动作是什么。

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

## 六个关键原理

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

## 阶段说明

### Phase 0：预执行优化

读取 `references/idea-and-data-gate.md`，建立 `logs/preflight.md`。该文件保存最终问题、最近工作边界、数据许可与划分、指标来源、基线、GPU 与存储计划、伦理约束、发布计划，以及 `pass`、`revise` 或 `block` 决定。存在多个想法时，先读取 `references/portfolio-idea-synthesis.md`，建立想法组合表、谱系记录和路线选择。

### Phase 1：想法与文献审查

通过近期文献检索和原始来源核对确认重叠关系。输出 `idea_optimized.md`、逐轮审查记录和 `logs/literature_evidence.jsonl`。只有得到 `accept-to-develop` 或等价通过状态，才进入数据与实验阶段。

### Phase 2：ACL 草稿与数据构建

使用官方 ACL 模板，先完成数据清单、许可、划分、泄漏检查、标注协议、数据卡和 smoke sample。论文结构按 Abstract、Introduction、Related Work、Method、Data、Experimental Setup、Results、Conclusion、Limitations、Ethical considerations、References 和 Appendix 组织。`references/acl-paper-contract.md` 中的字数范围用于规划，不替代当前官方页数和格式规则。

### Phase 3：反馈迭代与 GPU 执行

先用 `scripts/gpu_status.py` 读取设备和现有进程，再用 `scripts/gpu_plan.py` 生成计划。计划必须考虑两张可用 GPU 和共驻 `gpu_busy.py` 等任务，不终止他人进程。所有运行保存命令、配置、seed、设备、峰值显存、利用率和结果路径。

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
└── scripts/
    ├── init_idea_run.py             # 初始化单个想法的输出骨架和统计文件
    ├── setup_acl_template.py        # 把内置 ACL 模板装配到 paper/
    ├── gpu_status.py                # 读取 GPU、进程、显存和利用率
    ├── gpu_plan.py                  # 生成共驻 GPU 调度计划
    ├── record_stats.py              # 原子更新统计记录
    └── token_ledger.py              # 记录并汇总 provider token usage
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
