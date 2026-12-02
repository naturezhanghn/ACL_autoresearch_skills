# Idea 与数据预检门

在阶段 0 和阶段 1 前阅读。它防止“看起来不错但无法执行”的 idea 消耗 GPU，也防止产出一篇机械完整但科学空洞的论文。

## 1. 规范化 Idea

在 `logs/preflight.md` 写：

```text
Problem:
Claim:
Why the claim is non-obvious:
Closest work and difference:
Expected contribution type:
Datasets:
Metrics:
Baselines:
Method mechanism:
Minimum decisive experiment:
Compute estimate:
Ethics and release constraints:
```

字段未定义时继续审核或重写。不要用增加模型模块来替代缺失的科学决定。

## 2. 近期文献

检索至少最近两个日历年及当前投稿窗口。使用 ACL Anthology、官方 proceedings、OpenReview、PMLR、CVF、ACM、IEEE、DBLP、Crossref、arXiv 或项目页。声明 novelty 前读原始来源。

记录每个候选：

```text
id:
title:
authors:
venue/year:
stable URL or DOI:
paper type:
what it already covers:
overlap with current idea:
remaining difference:
claim inspected:
confidence:
```

只剩改名、模块堆叠、不同数据集名或无支持的应用时，拒绝 novelty claim。

## 3. Idea 审核门

| 维度 | 通过条件 |
| --- | --- |
| 数据获取 | 公开、有许可、可脚本化，或有界收集；没有未解决私有依赖 |
| 指标清晰度 | 每个主指标有公式、gold 来源和聚合规则 |
| 方法可行性 | 主方法和最近 baseline 能在现有硬件/时间运行 |
| 证据设计 | 至少一个实验能区分机制与最近替代方案 |
| 贡献 | 减去 prior art 后仍有具体 data/method/analysis/theory/system 贡献 |
| ACL fit | topic area、contribution type 和受众明确 |
| 伦理 | PII、人类受试者、许可和误用风险可识别 |

用 `PASS`、`REVISE` 或 `BLOCK`。`REVISE` 必须给出具体重写：更窄问题、不同数据路线、更清晰指标、更简单方法、更强基线或改变贡献类型。

## 4. 数据就绪

实验前：

- 下载或脚本化数据；
- 记录来源 URL、版本、日期、许可和 checksum；
- 检查至少 20 个原始样本；
- 定义 train/dev/test 单位和数量；
- 检查重复、泄漏、标签噪声和类别平衡；
- 识别不可用特征或受限文件；
- 建立端到端 smoke sample；
- 记录排除和过滤；
- 确认报告的数据可发布或可复现。

ACL 数据可信度要求：

- 按 leakage-safe 单位划分（family/document/event/entity/formula template/rule section），同单位不跨 split；
- base 与 relevant/irrelevant perturbation、counterfactual、attribution swap、appeal 必须同一 split；
- 优先程序化或可从公开结构提取的 gold；主观专家标注要有界并报告 agreement；
- 人工审计子集从 dev 或专用 audit pool 抽，不能从 test 抽；
- 留出未见单位做泛化检查（如 ≥20% 未见 era/entity/template）；
- 设置 kill-switch：某标签达不到 agreement 阈值时，删除它或收缩到程序化 gold 核心。

不接受“数据集以后再收集”。必须收集时，要限定条目数、标注小时、招募路线和质量目标。

## 5. 指标就绪

每个指标写：

```text
Name:
Formula:
Gold source:
Range and direction:
Aggregation:
Confidence interval or uncertainty plan:
Human validation:
Failure mode:
```

新指标必须有可失败的 control：random baseline、irrelevant perturbation、human correlation 或 adversarial construction。Composite score 必须报告所有组件，不能掩盖退化策略。

## 6. 方法与基线就绪

定义：

- 主机制，以及它改变哪个可观察中间量；
- 最近强 baseline；
- 简单 sanity baseline；
- 移除机制的 ablation；
- 至少一个能解决 claim 的 stress/failure analysis；
- 预期运行时间和显存；
- 实现依赖和 fallback。

方法在写作前跑不起来，就改方法或算力计划。不要用论文里的 confidence 代替可运行实验。

### 6.1 Claim-evidence matrix

正式实验前，把每个主 claim 映射到证据：

| Claim | 贡献类型 | 决定性证据 | 最强替代方案 | Metric/artifact |
| --- | --- | --- | --- | --- |
| C1 | method/resource/analysis/theory | 主比较或证明 | 最近 baseline 或 shortcut | run ID/table/figure |

没有证据行的 claim 不能进论文；只有合理故事的是 hypothesis，不是 result。

### 6.2 最小充分实验包

只有能回答 claim 或排除 alternative 时才加实验。通常包括：

- 对强基线和简单基线的主比较；
- 移除所声称机制的 ablation；
- matched-information、matched-budget 或 candidate-control 比较；
- 一个与 claim 相关的 robustness/failure/efficiency 分析；
- 只有问题主观且协议有界可审计时才做 human validation。

不要用不改变判断的防御性测试填充论文。Smoke test 只证明可执行，不是 headline evidence。

### 6.3 结果表证据

只用保存的真实值。保留：

- dataset/version 和 split；
- metric direction 和 aggregation；
- seed 数量和 uncertainty；
- candidate count、prompt budget、retry policy 等匹配设置；
- missing-value marker；
- 每行 run ID。

绝不用简化 run、猜测或从 prose 推断的数字填补缺失值。

## 7. Pilot 门

小规模真实 pilot 证明：

- data loader 可运行；
- model 和 baseline 能开始并结束；
- metric 能从真实输出计算；
- checkpoint 和日志持久化；
- 两张或多张 GPU 在目标 launch plan 下可见；
- 观察并理解一个真实失败模式。

Pilot 不是 headline evidence，只证明执行就绪。

## 8. Gate 输出

创建：

```text
logs/preflight.md
logs/literature_evidence.jsonl
logs/pilot.log
idea_optimized.md
```

只有 `PASS` 才能进入论文写作或大规模实验。
