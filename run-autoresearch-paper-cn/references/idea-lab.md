# ACL Idea Lab

当任务从一个方向、粗略 idea 或多个候选开始，在阶段 0–1 使用。它把 preflight 扩展成一个产出证据的 idea 实验室。

目标不是生成很多 idea，而是产出少量候选：其 novelty、数据路线、指标和第一个 falsification 实验都能被检查。

## 1. 四类创新

每个候选只记录一种：

```text
new_problem_new_method
old_problem_new_method
new_problem_old_method
old_problem_new_evidence
```

最后一类包括新的分析、benchmark、measurement 或 controlled evidence。不要把新模块包装成新问题。

## 2. 六类空白的视角

每个 gap 必须有 primary-paper 证据和页码。

| Kind | 问题 |
| --- | --- |
| `knowledge` | 哪个问题还没被回答？ |
| `theory` | 哪个现象缺少解释或机制？ |
| `method` | 当前方法在哪个条件下失败？ |
| `evidence` | 哪个 claim 缺少直接实验证据？ |
| `contradiction` | 为什么论文结果互相矛盾？ |
| `application` | 方法在哪些真实使用条件下失效？ |
| `measurement` | 当前指标测不到什么？ |

不要问模型“这个 gap 新不新”。记录：

- 真正读过的最近论文；
- 支持 gap 的页码；
- 2-3 条作者应自己补查的 check queries；
- gap 是作者承认还是你推断。

## 3. 全文证据规则

不要只靠摘要生成 gap。

- 至少精读 3 篇全文。
- 每个 gap 至少有一篇 high/medium 质量论文支持。
- 少于 3 篇全文，或全是 low quality，就在 proposal 前停止并记录 blocker。
- 先分论文类型：`empirical`、`survey`、`position`、`resource`、`theory`、`other`，再评质量。
- 分开记录摘要 overclaim 和 scope gap。

摘要可用来初筛，但不能作为论文方法、结果或 limitation 的证据。

## 4. Idea Lab Artifacts

```text
logs/idea_lab/
├── landscape.md
├── knowledge_matrix.tsv
├── gaps.jsonl
├── candidates.jsonl
├── novelty_review.jsonl
├── scorecard.tsv
├── proposal.md
├── meta_review/
├── decision.md
└── pilot_plan.md
```

机器可检查报告是 `logs/idea_lab/idea-lab.json`，形状参考 `assets/idea-lab.example.yaml`。

## 5. Candidate Contract

每个候选需要：

- `problem`；
- `mechanism`；
- 最近工作列表和可检查差异；
- 一条主数据路线；
- 一个主指标和一个 control metric；
- 一个 full campaign 前能跑的最小实验；
- falsification：什么结果说明 idea 错；
- 基于哪些 gaps；
- 诚实风险等级。

没有 falsification 的候选不是研究计划，只是口号。

## 6. Novelty Review

状态：

```text
clear
caution
overlap
blocked
not_reviewed
```

只有 `clear` 和 `caution` 能支持 pilot。`overlap`、`blocked`、`not_reviewed` 不能选中。正向 review 需要 verdict id 和 reviewer kind：

```text
cross_family
deterministic
human
same_family (provisional only)
```

不要把单模型的 1–10 novelty 分数当作 gate。使用可检查证据：paper id、页码、closest-work 距离和 proposed minimal difference。

## 7. Review 与 Chair

认真 idea 至少做一次 fresh-context 独立 review。Reviewer 看 proposal 和论文节选，不看 proposal 作者的私有推理或模型写的总结。

要求返回：

- 最接近的撞车论文；
- 三个最可能死因；
- 可行性卡点；
- 最便宜的 falsification 实验；
- 作者必须回答的问题。

多个 reviewer 时，在综合前匿名成 A/B。Chair 合并分歧、对照 paper notes 核对撞车论文、选择第一个实验；Chair 不决定 accept/reject。

## 8. Gate

```bash
python3 scripts/check_idea_report.py check \
  --report logs/idea_lab/idea-lab.json \
  --min-fulltexts 3 \
  --output logs/idea_lab/idea_gate.json
```

`PASS` 要求足够 full-text、非空 gaps、已 review 候选、合法 selected idea 和 `decision.gate: PASS`。`BLOCKED` 阻止 pilot。

## 9. Run-State 集成

```text
idea_landscape
→ gap_analysis
→ idea_candidates
→ novelty_check
→ proposal
→ meta_review
→ chair_review
→ pilot
```

每阶段用 `run_state.py` 和 `stage_gate.py`。候选只有 novelty review 与 idea gate accepted 后才能 pilot。

## 10. 边界

Idea Lab 扩大搜索并让第一个决定可审计；它不证明最终论文会被录用。人类判断、当前文献、pilot 证据和 venue reviewers 仍然是决定性的。
