# ACL Autoresearch Skills

> 从一个能验证的问题出发，追踪数据、实验、图表和正文里每个关键结论的依据。也可以把研究想法和这个 GitHub 链接交给 Codex，基于这套 skills 完成 ACL 论文。

[中文](README.md) | [English](README.en.md)

![ACL Autoresearch Skills 功能层次](docs/architecture.png)

## 如何调用

已在本地修改这套技能时，优先指定当前工作副本，避免被远程版本覆盖。也可从项目仓库获取相应的发布版本。

```text
https://github.com/naturezhanghn/ACL_autoresearch_skills
```

可以这样提出任务

```text
请安装并使用当前目录的 ACL Autoresearch Skills，从我的想法出发完成一篇 ACL 论文。先查最接近的工作，明确哪项观察能推翻我的解释。根据任务选择已有模型与框架，先登记预算、强基线、消融和停止条件，再做小试。实验后从逐条输出复算，报告不支持预期的结果。证据足够时完成稿件与复审，列出仍需作者确认的事项。
```

技能说明可直接阅读。具体任务可能需要额外的 Python 库、训练框架、模型、数据授权或 LaTeX 环境。先在选定环境做检查。凭据和机器路径从运行环境读取，避免写进可共享文件。


## 工作流

```text
想法
  -> acl-autoresearch
       数据门 -> pilot -> 实验 -> 分析与科学证据核验
       图表 -> 写作 -> 按研究动机逐段、逐句、逐表修订 -> 引用审计 -> 模拟审稿
       模拟审稿要求修订 -> 修正方法或实验、重跑受影响的比较、更新稿件 -> 再次模拟审稿
       关键问题关闭并通过复审 -> 首次交付前核验正文排满 8 页 -> ARR 就绪结论

已有论文 + 审稿意见
  -> acl-paper-refinement
       审稿分诊 -> 证据对齐 -> 重写/重画
       -> 8 页正文检查 -> 单一最终 PDF
```

## 快速调用

```text
用 $acl-autoresearch 把这个 idea 做成一篇 8 页正文的 ACL 长论文。
用 $acl-autoresearch 设计一个方法级对比实验，比较几种完整 research controller 在相同资源下的已验证产出。
用 $acl-data-collection 按这些来源构建一个许可清晰、可复现的数据集。
用 $acl-paper-figures 根据这个方法和结果画 teaser、framework 和结果展示图（主结果、消融、分布、校准等）。
用 $acl-paper-writing 根据这些证据写摘要、引言、方法和实验。
用 $acl-paper-refinement 按审稿意见修订这篇论文，并告诉我是否可以投 ARR。
```

## 方法论文的比较规则

当论文贡献是一种科研控制方法、Agent 架构或工作流时，主实验必须比较完整方法，并让它们使用相同的模型池、工具、数据、验证器和资源向量。固定候选菜单上的排序只能作为组件消融，不能支撑完整方法优越性。尚未执行的臂和结果保持空白；模型扮演的专家不算人类注意力实验。

## 目录结构

```text
ACL_autoresearch_skills/
├── acl-autoresearch/       # 总控、门控、schema、模板
├── acl-data-collection/    # 有界数据采集
├── acl-paper-figures/      # teaser/framework 与数据结果图
├── acl-paper-writing/      # ACL/ARR 写作
├── acl-paper-refinement/   # 审稿修订、8 页检查与单一 PDF
├── docs/                   # 架构与工作流说明
├── tools/                  # 集合检查工具
├── gates.yaml              # 页数、证据与审稿阈值
└── SKILLS.yaml             # 技能与 ARR 就绪门清单
```

## 功能层次

```text
acl-autoresearch（总控）
├── acl-data-collection（数据）
├── acl-paper-figures（图表）
├── acl-paper-writing（写作）
└── acl-paper-refinement（精修与打包）
```

| 技能 | 层次 | 作用 |
|---|---|---|
| `acl-autoresearch` | 总控 | 从 idea 到论文的完整流水线，串联数据、实验、方法级对比、图表、写作、引用审计和模拟审稿；也支持固定预算的 program-driven 单卡实验。 |
| `acl-data-collection` | 专用 | 构建有界、许可清晰、可复现的数据集，包含来源、快照、划分和泄漏检查。 |
| `acl-paper-figures` | 专用 | 画 teaser、framework，以及主结果、消融、分布、校准等数据结果展示图。 |
| `acl-paper-writing` | 专用 | 用 ACL LaTeX 起草或改写标题、摘要、引言、方法、实验和图注。 |
| `acl-paper-refinement` | 专用 | 按审稿意见修订、重画图、检查 8 页正文，并只保留一个最终 PDF。 |

工作按研究与数据、图表、写作与精修三条线组织。新项目默认请五位模拟审稿人评同一版 PDF，均分达到 4/5 且实质问题关闭后交付。报告区分技术通过、待作者声明和需要修订。详见[执行流程](docs/workflows.md)和[维护历史](docs/file-audit.md)。原创材料采用 [CC BY 4.0](LICENSE)，第三方材料的来源和条款见各技能声明。

最终页数和证据阈值统一由 `gates.yaml` 管理；长文目标为 8 页正文，短文目标为 4 页正文。
