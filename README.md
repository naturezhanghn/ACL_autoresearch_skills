# ACL Autoresearch Skills

从研究想法到 ACL/ARR 稿件，一项研究使用同一套数据版本、实验记录和主张映射。总控维护研究阶段，四个专用技能分别负责采集、绘图、写作和精修。已有中间产物时，可直接进入对应分支。

![ACL 研究总控与四个专用技能的原理图](docs/architecture.png)

## 安装与第一次调用

在本仓库根目录运行以下命令。Python 3.10+ 和 PyYAML 用于集合检查。数值绘图需 Matplotlib 3.6+，使用配置文件生成概念图需 OpenAI Python SDK（支持 images.edit）。编译论文需 LaTeX 环境，Apify 采集需 CLI 与有效凭据。

```bash
python3 -m pip install PyYAML 'matplotlib>=3.6'
python3 -B tools/validate_collection.py
skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
cp -R acl-*/ "$skills_dir/"
```

重新加载 Codex 后输入下列请求之一。也可以只安装对应目录；需要跨技能自动交接时安装全套。

| 已经有什么 | 可以直接输入 |
|---|---|
| 主题或 idea | 用 $acl-autoresearch 审核这个 idea 的近邻工作、数据和指标，先跑最小实验，再决定是否展开。 |
| 采集方案 | 用 $acl-data-collection 按这个许可范围采集语料，交付快照、划分清单和 dataset card。 |
| 方法或实验表 | 用 $acl-paper-figures 根据方法画 framework，再用 results.csv 画含区间的消融图。 |
| 方法、证据和待写章节 | 用 $acl-paper-writing 根据这些运行记录写 Experiments，并核对图注里的比较范围。 |
| 论文与审稿意见 | 用 $acl-paper-refinement 核验审稿意见，修订有证据的章节，检查 ARR readiness。 |

## 功能分支与交接

| 入口 | 细分功能与顺序 | 输出给谁 |
|---|---|---|
| [研究总控](acl-autoresearch/SKILL.md) · 立项 | 主题扩展或已有 idea → 候选与历史方案比较 → 最近邻文献核验 → 数据许可、指标、基线、算力与最小实验预检 | 通过 idea/data gate 后进入数据构建和 pilot；记录退回原因 |
| 研究总控 · 实施 | 模板及数据划分 → 方法推导与代码核验 → 实验合同 → GPU 调度 → pilot、基线、消融、鲁棒性、误差与不确定性分析 | 保存命令、种子、预测和指标；方法改变时重跑受影响项 |
| 研究总控 · 运行控制 | 阶段状态与预算 → 隔离试验、心跳与恢复 → 快照、回归检查、统计与时间线 | 当前阶段根据已保存证据恢复；具体工具见总控 Reference Map |
| 研究总控 · 成稿验收 | 实验表 → 图计划与主张映射 → 写作 → 引用与附录审计 → 编译、模拟审稿 → ARR 检查 | 作者取得 readiness 报告和最终 PDF；缺证据时返回对应阶段 |
| [数据采集](acl-data-collection/SKILL.md) | 确认来源、许可与预算 → 选采集模式及 Actor → 核验 schema、成本与分页 → 有界采集 → 归一化、去重、隔离异常 → split 与泄漏检查 | 快照、样本计数、来源记录和 dataset card 送回 data gate |
| [科研绘图](acl-paper-figures/SKILL.md) · 概念 | 研究问题或真实例子 → teaser；方法、公式和信息流 → framework；核对标签、关系和栏宽 | 图源、图注与核验记录交写作或精修 |
| 科研绘图 · 数据分析 | 原始观测 → 长度分布、分组箱线、变量关系；分组统计 → 切片热图、混淆矩阵；样本与预测 → 定性案例 | 记录分母、缺失值、样本选择与数据版本 |
| 科研绘图 · 结果展示 | 已核验的指标 → 主结果与区间、消融差值、预算趋势或效率散点；核对坐标轴与比较条件 | 矢量图、数据哈希和字段映射交写作；改实验后重新出图 |
| [论文写作](acl-paper-writing/SKILL.md) | intake 或已有材料 → 核心主张与叙述路线 → 证据映射 → 提纲、摘要、引言、方法与实验 → 图表位置与图注 → 风格及 LaTeX 检查 | 草稿、引用、待补材料与写作报告交作者或精修 |
| [论文精修](acl-paper-refinement/SKILL.md) | 冻结当前稿 → 审稿分诊与评分演进 → 实验对齐和证据账本 → 按需应用文化 QA 或选择性回答规则 → 章节重写与改图 → 引用、页面和单 PDF 检查 | 给作者修订稿与 readiness 结论；绘图回到绘图入口，缺实验回到总控 |

[细分功能与执行入口](docs/workflows.md)逐项列出各子分支的输入、脚本、产物和返回条件。[技能清单](SKILLS.yaml)记录入口和调用关系。每个 SKILL.md 给出该分支的步骤、条件、脚本与参考文件。总控决定何时进入阶段；绘图技能负责生成图片，写作负责图文衔接，精修负责确认替换后的整稿仍成立。

## 单独绘图

假设已有 results/main.csv，每行对应一个方法，列名为 method、macro_f1、ci_low、ci_high，区间上下界已经按实验协议计算。从仓库根目录运行：

```bash
python3 acl-paper-figures/scripts/render_data.py compare results/main.csv figures/main.pdf \
  --x method --y macro_f1 --low ci_low --high ci_high --ylabel 'Macro F1'
```

输出为 figures/main.pdf 和 figures/main.pdf.json。直方图只需传 x，热图还需指定 row，趋势图和散点图可按 series 分组。六种图型的输入与统计口径见[数据绘图指南](acl-paper-figures/references/data-plots.md)。

概念图以已核验的机制或案例为输入。仓库的[原理图规格](docs/architecture.spec.json)也是可执行示例。安装 SDK 后，在仓库根目录把 CONFIG 指向自己的配置文件，输出到新的候选路径：

```bash
python3 -m pip install --upgrade openai
python3 acl-paper-figures/scripts/render_concept.py --kind framework \
  --spec docs/architecture.spec.json --config "$CONFIG" --output figures/system-candidate.png
```

## 旧版流程接入的两项能力

旧版的两份示例现在与当前总控已有的校验器配套使用。复制后替换其中的示例主张、运行编号与路径；示例文本仅用于说明字段。

1. **图计划校验**。每图指定主张、面板、材料、位置、状态与图注。最终计划指向源数据和实际图件。[图计划模板](acl-autoresearch/assets/figure-spec.example.yaml)
2. **主张到证据映射**。写作与精修共用主张 ID，记录适用范围、措辞强度、运行编号与证据文件。校验器检查结构和路径，图中数值仍需同原表逐项核对。[主张映射模板](acl-autoresearch/assets/paper-claim-map.example.yaml)

```bash
# IDEA 指向当前研究目录；在仓库根目录执行
python3 -B acl-autoresearch/scripts/check_figure_spec.py check --root "$IDEA" \
  --spec "$IDEA/docs/figure/spec.yaml" --output "$IDEA/logs/figure_gate.json"
python3 -B acl-autoresearch/scripts/check_claim_map.py check --strict --root "$IDEA" \
  --spec "$IDEA/logs/claim_map.yaml" --output "$IDEA/logs/claim_gate.json"
python3 -B acl-autoresearch/scripts/check_arr_readiness.py --root "$IDEA" --paper-type long
```

本项目对长稿和短稿的正文目标分别是恰好 8 页和 4 页。ARR 检查结合页面、Limitations、引用审计和 Responsible NLP 清单，输出 logs/arr_readiness.json 与 reviews/arr_readiness.md。最终交付一份 PDF 和供作者决策的结论。
