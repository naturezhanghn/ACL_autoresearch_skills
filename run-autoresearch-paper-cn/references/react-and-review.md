# ReAct 循环与模拟审稿

## 1. 循环记录

每轮追加到 `logs/react_loop.jsonl`：

```json
{
  "phase": "idea|data|experiment|paper|review",
  "round": 1,
  "reason": "当前决定和证据缺口",
  "action": "search/edit/run/review 动作",
  "observation": "真实结果或发现",
  "revision": "改了什么",
  "gate": "pass|revise|block"
}
```

不要保存隐藏 chain-of-thought；只记录简洁决策理由和可观察证据。

## 2. 进展规则

每一轮必须引入至少一项：

- 新文献证据；
- 数据或标注检查；
- 改变的方法假设；
- 新实验或消融结果；
- 锚定到具体 manuscript 位置的审稿发现。

如果一轮只是重复上一轮批评，或只改措辞而不改变决定，停止循环。

## 3. 默认轮数上限

```text
Idea/data 重写：5
实验/方法修正：8
模拟审稿修正：4
```

用户可设不同上限。达到上限仍未通过是 blocker，不能降低标准或伪造结果。

## 4. 实验反馈 Agent

它必须：

1. 对照 claim-evidence matrix 检查当前结果表；
2. 判断弱点来自数据、指标、基线、实现还是 Method；
3. 修改最小充分表面；
4. 重跑受影响实验；
5. 更新所有受影响 claim 和表。

主方法没有超过最强基线时，不要编造 SOTA。只有在真实证据支持时，才重构为 diagnostic、benchmark、negative result 或 analysis paper。

## 5. 模拟审稿人

扮演严格 ACL reviewer。每轮：

- 列出最重要的三个拒稿理由；
- 每条锚定到 section、table、figure、claim 或 experiment；
- 分类为 conceptual、evidence、clarity、reproducibility、ethics 或 format；
- 给出能解决问题的最小论文/实验修改；
- 修复后只复审改动和依赖表面。

同时检查：

- 贡献有效性；
- novelty 重叠；
- 数据和指标可靠性；
- 泄漏与污染；
- 基线公平性；
- claim 强度；
- 页数和 Appendix 合规；
- 匿名和 artifact 规则。

### 审稿维度

| 维度 | 检查内容 |
| --- | --- |
| Significance | 问题是否重要，贡献是否超过模块改名 |
| Validity | 实验、证明或分析是否真的支持 claim |
| Novelty | 减去最近工作（含 concurrent work）后还剩下什么 |
| Evidence completeness | baseline、ablation、control、不确定性和错误案例是否足够 |
| Clarity | 读者能否重建 task、method、data、metric 和 result |
| Reproducibility | data、split、seed、code、prompt、hyperparameter 和 compute 是否记录 |
| Ethics/release | PII、许可、人类受试者、误用和 artifact 限制 |
| ACL fit | topic area、contribution type、页数/格式、匿名和 Limitations |

审稿与改写分离。Reviewer 返回锚定发现和最小修复方向；writer 或 experiment owner 执行修复。不要因为 prose 流畅就弱化有效发现。

### 统计与完整性审计

每个定量 headline 都要：

- 明确实验单位和独立观测数；
- 检查 seed、重复运行和方差；
- 区分置信区间与标准差；
- 检查多重比较、挑选最好 run 和事后 subgroup claim；
- 区分完整 test 与 subset；
- 确认所有条件的 parser、token budget、retry policy 和 candidate count 一致；
- 把每个数字追溯到保存的 JSON/CSV/JSONL。

每条引用都要核对作者、标题、venue、年份、页码、DOI/URL，阅读对应段落并记录 claim 和 source location；不支持的引用删除或替换。

### 审稿独立性

至少一轮从冻结 PDF 和 artifact 出发，不依赖作者叙事。fresh-context reviewer 只应看到论文、证据文件和 rubric，不看起草对话。跨轮复用同一 rubric，并用稳定 ID 对照发现。

## 6. 停止条件

只有以下全部满足才声明完成：

- 没有未解决的 top-three 拒稿问题；
- 每个主要 claim 都有证据；
- 方法与实验一致；
- 引用通过审计；
- PDF 和格式检查通过；
- 统计已记录。

仍有真实 blocker 时，把 blocker 和缺失输入写入 `logs/blockers.md`；不要标记论文完成。
