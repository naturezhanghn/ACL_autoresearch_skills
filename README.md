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
