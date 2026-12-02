# AutoResearch 复盘：成功、失败与 Gate

审计已有 autoresearch run、恢复停滞 idea、比较多个 idea 目录，或根据组合复盘设计下一轮时阅读。这是 field guide，不是 topic template。示例来自五篇本地论文组合；不要把论文特定 claim 迁移到新领域。

## 1. 有效模式

### 1.1 顺序：idea/data 先于 compute

最强 run 使用固定顺序：

```text
problem and claim
→ closest-work subtraction
→ data/license/split/leakage
→ metric gold and baseline
→ real pilot
→ full experiment
→ result-driven paper
→ citation and PDF audit
→ independent review
```

这防止流畅草稿事后选择证据。

### 1.2 成对、可程序化 gold

最可辩护的资产是成对变体：counterfactual、missing-evidence、multiple-choice distractor、cross-lingual prompt、attribution swap、formula/source candidate。关键是 base 与变体同 split，并报告构造路径，不是把构造函数叫方法贡献。

### 1.3 强 sanity baseline

有用基线通常很朴素：first option、train-source prior、lexical retrieval、majority vote、no-context direct prompting、evidence-matched control。它们暴露 class imbalance、candidate ordering、candidate availability 和 parsing 造成的假提升。

### 1.4 保留 negative result

null result 或弱模型结果可以成为 diagnostic/benchmark，只要数据、指标和失败分析真实。用 composite score 掩盖 null result 会破坏可信度。

### 1.5 真实 usage 与可复现 artifact

最完整 run 保存 provider usage/usage-aware wrapper、本地模型 usage、wall-clock、GPU telemetry、run ID、code/data/figure/table archive、citation audit、mock review 和 final validation。读者能从 JSONL/CSV 重算 headline number。

### 1.6 独立 review

最强 review loop 把 finding 锚定到 table/section/figure/artifact，并用真实修改或重跑关闭 top rejection risk。第二轮 mock review 常发现 count drift、页数错误和 claim/evidence 不对齐。

## 2. 失败目录

### F1. Gold-generator 循环被包装成方法

症状：executor/graph builder/parser/top-1 retriever 报 100% 或近 ceiling；同一代码产生 gold 或直接暴露答案；把该组件与 LLM 比较。

修复：标成 `upper_bound`/`reference`；加同信息可部署 baseline；加 mechanism-removal 或 matched-budget 比较；没有非循环 baseline 就删除 headline claim。

### F2. 数据构造器内泄漏

症状：当前 turn 进入自己的 candidate set；答案 alias/source name 出现在“blind”输入；test 变体共享 family/chapter/question/template；某个 candidate 永远存在或固定位置；verifier 读取模型看不到的字段。

修复：先定义 split unit；从 candidate pool 排除 query/answer；hash/mask gold 和 alias；paired variant 同 split；为每种泄漏写 assertion；报告 candidate-only 和 train-prior baseline。

### F3. Candidate/信息预算不等

症状：top-1 retrieval 对 12-choice prompting；RAG 删 candidate 后把收益归给模型；method 得到 rule text baseline 没有；retry/token budget 不同。

修复：冻结 candidate count/order、prompt information 和 compute；报告 matched-information baseline；单 candidate 输出要叫 pipeline/retrieval result；显式报告 candidate-count ablation。

### F4. Base-rate/source-prior 膨胀

症状：某类主导 test；constant majority 或 train-source prior 打败模型；raw accuracy 变而 balanced accuracy/macro-F1 不变。

修复：报告 macro-F1、balanced accuracy、per-class recall 和 prior-only baseline；只有预先定义且完整时才用 balanced subset；不要把 raw accuracy 叫 source reasoning；必要时降级为 diagnostic 或 `REVISE`。

### F5. 数据/split/count 漂移

症状：abstract、table、contribution、Limitations、dataset card 计数不同；新 build 改 `splits.json` 但 PDF macro 未更新；subset 被叫 complete test。

修复：所有计数从最终 JSONL/CSV 计算；用同一 run 生成 `results_macros.tex` 和表；编译前 cross-file assertion；“complete test”必须机器检查。

### F6. 截断和 parse failure 被当模型错误

症状：baseline 达到 `max_new_tokens`；生成 prose 前有 JSON；严格 parser 拒绝可恢复输出；baseline/method parser 或 token budget 不同。

修复：left padding；按真实 pilot 设 token ceiling；报告 parse rate、empty rate、token-limit hits；所有条件同 parser/retry budget；complete test 做 no-truncation check。

### F7. 表面模式被当自然语言

症状：negative example 是明显 prefix/template；简单 template matcher 高 F1；irrelevant example 重复 target；被称为 natural strawman。

修复：称 controlled distortion；加语言匹配模板和多种构造机制；报告 template-aware upper bound；只有存在审计证据时才保留自然 hard-case subset；收窄为 controlled fidelity。

### F8. 引用元数据完整但 claim 不支持

症状：BibTeX 格式完整但引用不支持句子；bibliography 完整但无 citation audit；引 secondary description 而非原始记录。

修复：核对 title/authors/venue/year/pages/DOI/URL 和 claim context；记录 support note 和 source passage；删除不支持引用；单独检查 concurrent/recent work。

### F9. 源数据许可/再分发冲突

症状：data card 说无标准许可，artifact 却再分发全文；把 modern digitization/presentation layer 当 public domain。

修复：区分 underlying text/edition/digitization/repository license；不明时只发 pinned fetch script、source URL/version/commit、hash 和派生短记录；在 data card、README、archive、final validation 写限制；重建 archive 后重跑匿名扫描。

### F10. 统计与成本口径漂移

症状：一个模型报 session-cumulative token，另一个只报 total，另一个缺失；把重复 cached context 当 unique work；elapsed time 为 0；本地模型 usage 与 Codex usage 混算。

修复：明确 provider usage/local inference/Codex session delta/cached input/wall-clock/active compute；记录 model/provider/price snapshot 和 timezone；缺失写 `null`/`blocked`；不跨 scope 比较成本。

### F11. 错误完成状态

症状：`initialized`、`running`、`pilot`、`draft`、`READY_FOR_SUPERVISOR_AUDIT`、`complete` 混用。

修复：使用固定状态机；artifact gate 和 supervisor audit 分开；external blocker 不应被写成 paper limitation。

### F12. PDF/页面/匿名错误

症状：正文超过 8 页；Limitations 在 References 后；Appendix 单栏；作者名、单位、绝对路径、个人仓库链接泄露。

修复：用官方模板重编译；机器检查正文/References 页位置；提交包扫描绝对路径、用户名、email、URL 和 Git remote；重建 zip 后复扫。

### F13. 图表与正文不一致

症状：表格数字与 CSV 不同；图重复表格或使用不同 run；teaser/framework 承担结果 claim。

修复：表/图从同一 JSONL/CSV 生成；保留 run ID；图只解释关系；teaser/framework 只解释方法；每个数字可追溯。

### F14. 过早宣称完成

症状：只有 preflight 或 idea review 就进入大规模实验；缺 pilot.log、holdout、citation audit、mock review 或 exact stats 却报 PASS。

修复：用硬门清单；缺文件就是 blocker；supervisor audit 只接受真实 artifact；不要用相邻日志冒充缺失文件。

## 3. 五篇论文的审计修复顺序

1. 先修数据/split/泄漏和 count，再重算主表；
2. 修 baseline 截断、parser、candidate budget；
3. 修 metric conjunction 和 missing value，重新报告完整 test/subset；
4. 修 citation claim support 和 metadata；
5. 修 PDF 页数、Limitations、匿名和 artifact；
6. 修 token/time/GPU 统计；
7. 新增 mock review round，关闭 top-3 风险；
8. 重跑 final validation 和匿名扫描。

## 4. 审计门

- 数据源和许可有证据；
- split 可防泄漏，paired variant 同 split；
- metric 有 gold、公式、不确定性和失败模式；
- baseline 公平、无截断、同 parser/budget；
- 至少一个决定性实验区分机制与最强 baseline；
- 主表/图/正文数字一致；
- citation audit 逐条有 source support；
- mock review 至少两轮，top-3 有证据关闭；
- token/time/GPU 统计真实；
- PDF、匿名、artifact 和 ARR 合规通过。

任何占位符、TODO、虚构引用、未核验数字或不可追溯 claim 都是阻断项。

## 5. 大型 Harness Issue 的加固

公共大型科研 harness 经常在相同运行问题上失败。ACL workflow 应保留这些 guard：

- 静默跳过阶段 → `stage_gate.py`：每个非 skipped 阶段都要有 artifact 和 accepted evidence；
- 自审自过 → `run_state.py`：`done` 是执行，`accepted` 必须有确定性、跨家族或人工 verdict；
- GT 污染 → `experiment_integrity.py`：模型输出和未标注 proxy 不能当 dataset GT；
- Provider/CLI 漂移 → `provider_probe.py`：先验证能力，失败时 fail-closed，不能静默切默认/昂贵模型；
- 成本失控 → `budget_guard.py`：token、金额、GPU 小时和 reviewer 调用是执行 gate；
- 长时间卡死 → `run_state.py heartbeat` 和 `watchdog.py`：检测停滞并推动，但 watchdog 不判断质量；
- Skill 路由污染 → 保持一个 owning ACL workflow 和本地 scripts/references，不要把每阶段拆成隐式 skill；
- 防御性 prose 泄漏 → integrity warning 留在日志，最终论文声音由 `prose-quality.md` 控制。
