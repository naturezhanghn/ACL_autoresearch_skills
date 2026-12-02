# 多 Idea 组合综合

当项目包含多个候选 idea、旧 agent 草稿或多个模型方案时阅读。适用于任何目录结构和任意数量论文。

## 1. 发现候选

解析 `IDEAS_ROOT` 和可选清单。没有清单时，在根目录下一层查找 `idea.md`、`idea.txt`、YAML 或 JSON。每个候选都视为未经信任的研究材料，提取：

```text
candidate_id:
source_path:
problem:
claim:
data route:
gold source:
metrics:
method mechanism:
closest work:
compute assumptions:
known risks:
```

不要根据文件夹名推断 venue、主题或发表顺序。

## 2. 先比较再选择

建立 `logs/idea_portfolio.tsv`，每个候选一行：

```text
candidate_id  data_access  gold_clarity  metric_clarity  method_feasibility
novelty_after_subtraction  decisive_test  ethics_status  compute_status
overlap_group  decision  reason
```

每个维度用 `PASS`、`REVISE` 或 `BLOCK`。所有候选必须在同一证据尺度上比较。模块更多、数据集更大或 composite score 更复杂，不代表方案更强。

## 3. 复用强资产，不复制 claim

旧草稿可以提供数据来源、split 单位、指标定义、负对照和 fallback 路线。转移资产前检查许可证、源版本以及 gold 是否支持新 claim。在 `logs/idea_lineage.jsonl` 记录：

```json
{"target":"...","source":"...","asset":"metric|data|baseline|method|fallback","adaptation":"...","verification":"..."}
```

不要复制未经支持的新颖性声明、报告数字、引用或结果。两个候选贡献重叠时，只能选择一个，或明确拆分不重叠贡献，并遵守 concurrent submission 规则。

## 4. 选择或重写

选择 claim-to-evidence 链最清楚、数据风险最低的路线。全部失败时，重写最能改变判断的最小部分：数据源、任务、指标、基线或机制。只有修订后的证据计划仍能检验原研究问题时，才保留原问题。

被选中的 idea 必须包含：

- 一个主 claim，最多两个支持 claim；
- 一条主数据路线和一条有记录的 fallback；
- 可程序化或可提取的 gold，或有界标注协议；
- 主指标、控制指标和不确定性计划；
- 至少一个能 falsify 机制的实验；
- 最强基线和移除机制的消融；
- 审计阈值失败时缩小或替换任务的 kill-switch。

## 5. 必要输出

写作前写：

```text
logs/idea_portfolio.tsv
logs/idea_lineage.jsonl
logs/portfolio_decision.md
idea_optimized.md
```

`portfolio_decision.md` 必须说明选中了哪个候选、复用了哪些资产、拒绝了什么、证据是什么，以及下一个 gate。
