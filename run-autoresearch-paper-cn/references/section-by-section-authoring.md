# ACL 逐节写作契约

论文写作或大幅修改时阅读。它防止一次性手稿脱离证据。

## 1. 标准八部分

标准 ACL 长文规划以下八部分；前六部分是正文，References 和 Appendix 是支持部分。词数范围用于约 8 页正文，不替代当前官方模板和页数。

| Part | 目标词数 | 职责 |
| --- | ---: | --- |
| Abstract | 150-250 | context、核心方法、主验证结果、边界内含义 |
| Introduction | 800-1,000 | motivation、具体 gap、路线、约三条贡献 |
| Related Work | 500-700 | 近两年主题簇和最近工作差异 |
| Method | 1,000-1,500 | task、架构、模块、算法、equation、framework figure |
| Experiments | 1,000-1,500 | data/split、baseline、metric、主结果、ablation、error analysis |
| Conclusion | 150-200 | 有证据的总结、边界内 future direction，无新结果 |
| References | 30-50 条核实引用 | 元数据和 claim-to-source 支持 |
| Appendix | 按需 | 额外结果、prompt、推导、复现细节，在 References 后 |

正文遵守当前 ACL 页数。Limitations 在 Conclusion 后、References 前；Ethical considerations 可随后。

## 2. 禁止一次写完整篇

不要一次输出所有 section 再补证据。按独立单元构建：

```text
论文提纲
→ 一个 section/subsection
→ 提纲/claim
→ 只写该单元
→ 证据/表/图检查
→ 引用检查
→ 词数和范围检查
→ prose/claim pass
→ 整合
→ 编译检查受影响页
→ 下一节
```

“写论文”意味着执行这个循环直到整合完成，不是一次性生成。

## 3. 单元循环

每个 section/subsection 在 `logs/section_authoring.jsonl` 记录：

```json
{
  "unit": "Method / structured retrieval",
  "target_words": [250, 450],
  "claim_ids": ["C2"],
  "evidence_ids": ["table3", "fig4", "run_017"],
  "status": "draft|revise|pass",
  "revision": "what changed",
  "word_count": 0,
  "open_issues": []
}
```

### A. 提纲

写清：

- 本 subsection 回答的具体问题；
- 允许提出的 claim；
- 支持 claim 的 data/table/figure/run/citation ID；
- 必须保留的边界或失败条件。

没有 claim-evidence 映射就不要写 prose。

### B. 只写该单元

写最小自洽段落或 subsection。不要在同一响应写 Abstract、Introduction、Method、Experiments 和 Conclusion。保留现有术语、变量名、计数和结果精度。

### C. 证据检查

每个数字、equation、dataset count、split、metric、table、figure 对照保存 artifact。Method subsection 检查算法/符号与 code/framework figure 一致；Experiments 检查每行来自同一最终 run 和 evaluation definition。

### D. 引用检查

每个 citation 对应具体 claim。元数据完整不等于支持；删除或替换不支持引用，不要编造。

### E. 词数与范围

统计单元词数，不只是全篇。合并重复 caveat，删除空泛开场；只保留改变解释或 venue 必需的 limitation。超预算时先压缩保留证据的内容，不删除承重结果。

### F. Prose 与 claim 检查

应用 `prose-quality.md`：问题 → 机制 → 证据 → 含义；无想象 reviewer dialogue、重复自审、无支持 SOTA、无 “not X but Y” filler、无装饰性粗体列表和反射式自我削弱。保留有校准的不确定性和必需披露。

### G. 整合编译

插入共享 manuscript，编译并检查 undefined reference、overfull box、float placement 和 section transition。更新 ledger 后才开始下一单元。

## 4. 子节拆分

### Abstract

Method 和 Experiments 稳定后再写。核对 headline number、model count、data scope 和 claim direction。

### Introduction

四个单元：problem、gap/prior-work boundary、proposed route、contributions。每条贡献指向后面证据。

### Related Work

2-4 个主题簇。每簇写：前人覆盖什么、未覆盖什么、最小可辩护差异。基于原始来源。

### Method

拆 task definition、data/representation、mechanism/architecture、training/inference、metric/algorithm details、complexity/implementation。Equation、符号、framework figure 和 code 一致。

理论型 Method 增加 derivation unit：符号表、假设、objective/proposition、推导步骤、scope 和 code/proof 位置。读 `math-derivation.md`；proof-based claim 进入 Abstract/Introduction 前必须通过 `check_derivation.py` 和 `math_check.py`。

### Experiments

拆 data/split、metric、baseline、main result、ablation、robustness/error analysis、qualitative examples。最终 metric 和 table CSV 不存在前不写结果叙事。

### Conclusion

claim ledger 冻结后写。总结证据建立什么；不引入新结果或新方法。

### Limitations 与 Ethics

最终 claim 后写。Limitations 写实际 scope 和 failure mode，不写成第二个 Results；Ethics 指向真实数据和 artifact。

### References 与 Appendix

元数据和 claim support 核对后才算完整 citation。Appendix 从可复用证据构建，不引入应放正文的新 claim；保持在 References 后。

## 5. 整合门

开始下一节前：

- 当前单元词数稳定；
- 每个数字有保存来源；
- 每条 citation 有 support note；
- 单元 claim 不与 Abstract/Introduction/表冲突；
- 受影响 table/figure 使用同一 final run ID；
- ledger 记录 `status: pass` 或具体未解决问题。

最终编译前：

- Abstract/Introduction/Method/Experiments/Conclusion 术语和计数一致；
- 正文符合官方页数；
- Limitations 在 References 前；
- References/Appendix 存在；
- source 和 PDF 从官方模板编译。

## 6. 停止规则

- Section 没有最终 artifact 支持时，停止并修 artifact 或收窄 claim，不写空话绕过。
- 草稿改变 Method 时，重跑受影响实验。
- 表/图改变时，在新结果保存后更新 Abstract、Introduction、Results 和 Conclusion。
- 永不允许用一次性草稿宣告论文完成。
