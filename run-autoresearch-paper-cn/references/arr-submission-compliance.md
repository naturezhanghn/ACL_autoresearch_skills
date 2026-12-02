# ARR 投稿合规与 Desk-Reject 规避

在阶段 6 声明论文完成前阅读，并重新核对当前 ACL/ARR CFP，因为规则会变化。本文把 ARR 要求转成检查项，不替代官方 CFP。

## 1. 必需结构

- 长文：正文最多 8 页；References 不限页；Conclusion 后、References 前必须有 `Limitations`；可选 `Ethical considerations`；Appendix 在 References 后，使用双栏格式。
- `Limitations` 只讨论本文限制，不能引入新方法、新结果或核心论证。把额外结果藏进 Limitations，或把 Related Work 只放 Appendix，可能 desk reject。
- 短文：正文最多 4 页，同样必须有 Limitations；应是聚焦的小贡献，不是长文压缩版。
- 使用未修改的官方 ACL 样式；检查纸张、边距和字体。

## 2. Responsible NLP Checklist

- 必须随投稿完成；错误、缺失或误导性填写可能 desk reject。
- 覆盖数据许可与同意、PII 和人类受试者、标注者报酬、算力与环境、可复现性、模型/发布约束和 AI 使用。
- 每条答案要对应真实 artifact：dataset card、split、日志或审计记录。

## 3. AI 写作/编码披露

- 在 checklist 和 Acknowledgements 中披露生成式 AI 使用；匿名评审时仍保持匿名。
- 只做语言润色/校对和预测输入通常无需披露；文献检索、低新颖性文本生成和 AI 建议的新 idea 需要披露。
- 本 pipeline 可能用 LLM 做数据构建、LLM-as-judge、写作和编码：记录使用位置和方式，并核验生成内容和引用。
- 作者对正确性负全责；检查文本和代码的抄袭风险。
- 禁止 prompt injection 或面向机器的隐藏文本；可能导致 desk reject 或撤稿。

## 4. 引用完整性

- 逐条核对作者、标题、venue、年份、页码、DOI/URL 和 claim-to-source 支持。
- 虚构引用是明确的 desk-reject 原因。
- 预印本被正式版取代时优先引正式版；检索截止前 3 个月内的同期工作，但不要求对所有同期工作做完整实验比较。
- 保存 `reviews/citation_audit.csv` 和核实后的 `paper/refs.bib`。

## 5. 匿名与 artifact

- 双向匿名：评审模式不出现姓名、单位、自我暴露引用、个人仓库名或致谢。
- Supplementary software/data 各打成一个匿名 `.zip/.tgz`，或使用匿名仓库（如 Anonymous GitHub）。禁止 Google Drive、Dropbox 和可追踪链接。
- 如果旧版本因匿名被 desk reject，在 resubmission notes 中说明修复。

## 6. 原创性、并发和多投稿

- 必须是原创、已完成、未发表工作；不得与已发表或审稿中的工作显著重叠；复用其他出版物文本不超过总 token 的 10%。
- 有重叠作者的并发相关论文必须相互匿名引用（`Anonymous (2026). Title. Under review.`）并讨论差异；在 concurrent-submissions 字段上传匿名版本。
- ARR 审稿期间不能同时投其他 archival venue；commitment 也视为 under review。避免切香肠式贡献。

## 7. Service Contributor 与 profile

- 从 2026 年 10 月起，保证 review 需要合格 service contributor（reviewer/chair/senior role）确认投稿达到顶会考虑标准；否则进入 lottery。
- 一个 contributor 最多服务 2 篇投稿。N 篇论文至少准备 `ceil(N/2)` 名不同 contributor。
- Contributor 在 deadline 后 48 小时内完成注册表；紧急情况必须找合格替补，否则相关投稿可能 desk reject。
- 所有作者需在 deadline 后 1 周内完成 OpenReview profile：单位历史、职业状态、邮箱、ORCID、DBLP/ACL Anthology 链接。
- 作者上限：每人最多 20 篇投稿，第一/共同第一作者最多 5 篇。

## 8. Resubmission

- 链接上一版，逐条说明修改；忽略旧 review 可能 desk reject。
- Meta-review 1.5 不能下一轮重投；1 分永远不能重投。
- 修订版不是新论文；只有真正不同主题才可能算新投稿。

## 9. 合规门输出

写 `reviews/arr_compliance.md`，逐项记录通过/失败、ARR topic area、contribution type、service-contributor 计划和 blocker。仍有 desk-reject 风险时不得声明完成。
