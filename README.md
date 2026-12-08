# ACL Autoresearch Skills 

[中文](README.md) | [English](README.en.md)

五个 Codex 技能，覆盖 ACL/ARR 研究的完整流程：验证 idea、构建数据、运行实验、绘制图表、撰写论文、按审稿意见修订，并给作者一份 ARR 投稿就绪结论。

![ACL 研究总控与专用技能](docs/architecture.png)

## 技能

| 技能 | 定位 | 用途 |
|---|---|---|
| [`acl-autoresearch`](acl-autoresearch/SKILL.md) | 总控 | 从 idea 到论文的完整流水线，包含证据门控、实验、引用审计、模拟审稿和 8 页正文的 ARR 就绪报告。 |
| [`acl-data-collection`](acl-data-collection/SKILL.md) | 数据 | 构建有界、许可清晰、可复现的数据集，包含快照、来源、划分、去重和泄漏检查。 |
| [`acl-paper-figures`](acl-paper-figures/SKILL.md) | 图表 | 从已保存证据生成 teaser、framework、结果图、定性面板和配套表格。 |
| [`acl-paper-writing`](acl-paper-writing/SKILL.md) | 写作 | 用 ACL LaTeX 起草或改写标题、摘要、引言、方法、实验和图注。 |
| [`acl-paper-refinement`](acl-paper-refinement/SKILL.md) | 精修 | 审稿分诊、实验与主张对齐、章节重写、重做图、8 页正文约束和单一最终 PDF。 |

## 工作流

```text
研究 idea
  -> acl-autoresearch
       -> 数据门 -> pilot -> 实验 -> 分析
       -> 图表 -> 写作 -> 引用审计 -> 模拟审稿
       -> ARR 就绪报告

已有论文 + 审稿意见
  -> acl-paper-refinement
       -> 审稿分诊 -> 证据对齐 -> 重写
       -> 图表 -> 页数与 ARR 就绪检查 -> 单一 PDF
```

图表、写作和数据采集也可以单独使用；总控只负责把下一份产物交给对应技能。

流程终点是只读检查：告诉作者论文可以拿去做 ARR 投稿，还是需要继续修改。它不会自动投稿、上传或联系 OpenReview/ARR。

## 安装

需要 Python 3.10+ 和 PyYAML；就绪检查还需要 Poppler（`pdfinfo`、`pdftotext`）。完整依赖见 [`requirements.txt`](requirements.txt)。

```bash
python3 -m pip install -r requirements.txt
python3 -B tools/validate_collection.py

skills_dir="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$skills_dir"
cp -R acl-*/ "$skills_dir/"
```

重新加载 Codex 后，可以看到 `acl-autoresearch`、`acl-data-collection`、`acl-paper-figures`、`acl-paper-writing` 和 `acl-paper-refinement`。

## 快速调用

```text
用 $acl-autoresearch 把这个 idea 做成一篇 8 页正文的 ACL 长论文。
用 $acl-data-collection 按这些来源构建一个许可清晰、可复现的数据集。
用 $acl-paper-figures 根据这个方法和结果画 teaser、framework 和结果展示图（主结果、消融、分布、校准等）。
用 $acl-paper-writing 根据这些证据写摘要、引言、方法和实验。
用 $acl-paper-refinement 按审稿意见修订这篇论文，并告诉我是否可以投 ARR。
```

## 质量约束

页数和双图为本项目约定，并非ACL官方必须写满的规定；实际投稿须核对当期指南。附录按证据需要组织，不强制12页。

- 长论文正文恰好 8 页（References 之前）；短论文恰好 4 页。
- Limitations 在 References 之前；只保留一个最终 PDF。
- 引用审计、附录映射和制品检查。
- ARR 结论只有两种：`READY_FOR_ARR_SUBMISSION` 或 `NEEDS_REVISION`。
- 就绪报告不会替作者提交论文。

最终检查：

```bash
python3 -B acl-autoresearch/scripts/check_arr_readiness.py \
  --root <paper-project> --paper-type long
```

输出 `logs/arr_readiness.json` 和 `reviews/arr_readiness.md`。

## 目录结构

```text
ACL_autoresearch_skills/
├── acl-autoresearch/       # 总控、门控、schema、模板
├── acl-data-collection/    # 有界数据采集
├── acl-paper-figures/      # 概念图与结果图
├── acl-paper-writing/      # ACL/ARR 写作
├── acl-paper-refinement/   # 审稿修订与打包
├── docs/                   # 架构与工作流说明
├── tools/                  # 集合校验器
├── SKILLS.yaml             # 技能与 ARR 就绪门清单
└── requirements.txt
```

更细的阶段交接见 [`docs/workflows.md`](docs/workflows.md)。

## 校验

```bash
python3 -B tools/validate_collection.py
```

校验器检查技能元数据、本地链接、脚本、命名和 ARR 就绪门定义；它不证明科学质量或会议接收。

## 功能层次

```text
acl-autoresearch 总控
├─ 输入/恢复：idea、阶段状态、已完成证据、下一步
├─ 问题/数据：文献差异、数据权利、指标、最小决定性实验
├─ 形式化：符号、假设、推导、代码对应、数学验证
├─ 实验：pilot、强基线、消融、稳健性、holdout、GPU和预算
├─ 证据：完整结果、回归检查、主张/图表/引用映射
├─ 四个专用分支
│  ├─ 数据采集：来源 → Actor → 原始快照 → 去重/划分 → 数据卡
│  ├─ 绘图分析
│  │  ├─ 概念：teaser / framework / 系统原理
│  │  ├─ 统计：均值区间 / 配对差值 / 校准 / 风险覆盖 / 混淆矩阵
│  │  ├─ 数据图：比较 / forest / 趋势 / 散点 / 分布 / 热力图
│  │  ├─ 展示：真实案例 / 多面板 / 同源LaTeX表格
│  │  └─ 审核：数值 → 实际看图 → 印刷尺寸 → PDF引用与页数
│  ├─ 写作：材料整理 → 贡献与叙事 → 分章节 → 图注 → 风格检查
│  └─ 精修：审稿分诊 → 证据核验 → 改文/补实验交接 → 排版/打包
└─ 交付：独立评审、引用/附录、ARR readiness、单一当前PDF
```

数据图由确定性脚本生成，图像模型负责概念插图。写作和精修不再维护另一套绘图规范；统计结果、图、表和正文使用相同版本的证据。新增能力不自动修改实验或科学结论。


### 直接运行数据工具

所有命令从仓库根目录运行，输出路径必须是新路径。下面的CSV列名需对应实际文件：

```bash
# 每方法、每独立训练seed一条结果；不是把依赖样本当独立重复
python3 acl-paper-figures/scripts/analyze_results.py mean runs.csv summary.json \
  --group method --unit seed --value f1 \
  --unit-description 'independent training seed, fixed test set'
python3 acl-paper-figures/scripts/render_data.py compare summary.json main.pdf \
  --x method --y estimate --low low --high high --ylabel 'Macro F1'
python3 acl-paper-figures/scripts/export_table.py summary.json main.tex \
  --columns method estimate low high n_units
```

区间来自明确的独立单位、置信水平与bootstrap配置，禁止隐式补数据。配对、诊断和完整图型说明见 [统计合同](acl-paper-figures/references/statistical-analysis.md) 和 [选图指南](acl-paper-figures/references/data-plots.md)。多数据集应先显式分组/选切片，不把不同分母混入一张比较图。

### 概念图接口

```bash
python3 acl-paper-figures/scripts/render_concept.py \
  --spec figure_pair_spec.json --kind framework \
  --config /path/to/private-provider-config.txt --output figures/candidate_v1.png
```

spec格式见 [概念图指南](acl-paper-figures/references/concept-workflow.md)。兼容配置在运行时读取URL和密钥；不提交配置、token、cookie或原始接口错误。用户指定接口时沿用指定接口；缺少兼容服务时使用宿主图像工具并保留同样审核流程。参考图只提供风格，不提供本论文事实或结果。


## 验证与演示

```bash
python3 tools/validate_collection.py
python3 tools/build_function_map.py --check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s acl-autoresearch/tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s acl-paper-figures/tests -v
python3 acl-paper-figures/scripts/demo_figures.py --output /tmp/acl-figure-demo-new
```

演示覆盖5类分析、11类图和同源表格，全部使用明确标注的合成夹具，不是论文实验结果。原有27项回归测试覆盖恢复、gate、预算、keep/revert、隔离实验、证据及数学检查。新增测试覆盖配对、独立单位、非法值、并列分数、空校准箱和缺失类别。

[验证记录](docs/validation.md)区分静态校验、执行测试和实际视觉检查。发布前需排除密钥、私有配置、研究数据、生成日志和缓存；仓库只分发技能代码、文档、模板、公开参考和合成测试资产。

完整分支与脚本索引见 [功能层次索引](docs/function-map.md)，旧能力取舍见 [整合说明](docs/integration.md)。

[Architecture generation spec](docs/architecture.spec.json) · [Generation and visual-review receipt](docs/architecture.metadata.json)
