# ACL 论文与 Artifact 契约

在写作、作图、引用审计、编译和最终 review 前阅读。提交前重新核对当前官方 ACL/ARR CFP，因为限制和政策会变化。

## 1. 模板与评审模式

使用内置官方模板：

```bash
python3 scripts/setup_acl_template.py --target <idea-dir>/paper --engine latex
```

完整模板和 ZIP 内置在本 skill。只有需要 XeLaTeX/LuaLaTeX 时用 `--engine lualatex`。不要修改官方样式文件。匿名评审模式保持作者块、致谢、自引、仓库链接和 metadata 匿名。

ACL 长文默认契约：

- 正文最多 8 页；
- References 不限页；
- Conclusion 后、References 前必须有 `Limitations`；
- 可选 `Ethical considerations` 放在 Conclusion 后；
- Appendix 在 References 后；
- 不能把新方法、结果或核心论证只放 Appendix。

最终提交前核对 live ACL/ARR 规则。

## 2. 论文结构

按最终证据决定顺序：

1. Abstract
2. Introduction：problem、gap、insight、contributions
3. Related Work：最近工作簇和已核实差异
4. Method：机制、假设、输入/输出、训练/推理
5. Data：来源、构建、标注、split、泄漏控制
6. Experimental Setup：baseline、metric、实现、compute
7. Results and Analysis：主结果、ablation、鲁棒性、失败分析
8. Discussion/Implications（有证据时）
9. Conclusion
10. Limitations
11. Ethical considerations（适用时）
12. References
13. Appendices

先写 Related Work 和 Method，再写完整 Experiments；最终结果出来后反向更新 Related Work。

### 2.1 长文预算

以下用于标准 8 页 ACL 长文、约 4,500-5,000 英文正文词的规划目标，不是官方 word limit；官方页数、模板和匿名规则优先。

| Section | 约词数 | 必需内容 |
| --- | ---: | --- |
| Abstract | 150-250 | context、核心方法、主验证结果 |
| Introduction | 800-1,000 | motivation、具体 gap、路线、约三条贡献 |
| Related Work | 500-700 | 近两年主题簇和关键差异 |
| Method | 1,000-1,500 | task、architecture、algorithm、equation、framework figure |
| Experiments | 1,000-1,500 | dataset/split、baseline、metric、主表、ablation、结果分析 |
| Conclusion | 150-200 | 总结、边界内含义、future work |
| References | 30-50 | 核实过的原始来源，不计正文页数 |
| Appendix | 不限 | 额外结果、prompt、推导、实现细节，不计正文页数 |

Data 描述可以是 Method/Experiments 子节，但内容计入相应页/词预算。主论证、必要 related work、方法定义和主结果留在 8 页正文。

### 2.2 逐节写作规则

八部分是 Abstract、Introduction、Related Work、Method、Experiments、Conclusion、References、Appendix。每次只写一个 section/subsection，不是整篇一次生成。每个单元：

1. 写问题、claim、支持 artifact ID 和范围边界；
2. 只写该单元；
3. 对照保存结果核对数字，对照原始来源核对引用；
4. 统计词数并修正范围/重复；
5. 执行 prose/claim pass；
6. 整合、编译受影响页面、更新 section ledger；
7. 通过或记录具体 blocker 后才进入下一单元。

完整流程见 `references/section-by-section-authoring.md`，文风见 `references/prose-quality.md`。一篇流畅的一次性手稿即使页数正确，也违反本契约。

## 3. 表格

除非论文有更严格需要，否则做 3-4 张单栏表：

- 主比较；
- ablation；
- 数据/统计或鲁棒性；
- 错误分析或成本/效率。

要求：

- 数值来自保存结果；
- 表/图重复值不冲突；
- 同一 dataset/metric 版本；
- 重复运行报告均值和不确定性；
- 缺失值明确标记；
- caption 写 dataset、metric direction 和比较条件。

原始值和最终 LaTeX 存在 `tables/source/` 和 `tables/final/`。

## 4. 结果图

做 2-3 张单栏有信息图，例如：

- 主比较柱状图；
- scaling/iteration 折线图；
- 多个可归一化维度时使用 radar；
- error plot、sensitivity curve 或 failure taxonomy。

图解释表未完整表达的关系；不要无分析理由重复表值；使用与表相同的 run ID。绘图代码和中间数据在 `figures/source/`，最终 PDF 在 `figures/final/`。

## 5. Teaser 与 Framework 图

用户提供图像生成说明时，按指定 prompt 文件 API 或 `imagegen` 生成。prompt 文件可能含 API key/endpoint：只在运行时读取，不写入 skill、日志、图、dataset card 或 artifact。

1. 调用前读完整 prompt；
2. 读取可用风格参考；
3. 生成 teaser 和 framework；
4. 对照 Method 检查每个 label、arrow、module、input、output 和 relation；
5. 语义结构错误时重生成，不靠像素修补。

图像生成不可用时，用相同结构的矢量 fallback，并在 `logs/visuals.md` 记录失败和 fallback。

## 6. 引用审计

每条引用都对照权威来源。记录：

```text
key:
title:
authors:
year:
venue:
DOI/URL:
claimed fact:
source passage or page:
support: yes / partial / no
notes:
```

要求：

- 无虚构引用；
- 无虚构 venue/year/volume/page/result；
- 不引用不支持该句的论文；
- 检查截止前 3 个月内的同期工作；
- 按规则引用和讨论同作者 concurrent submissions。

保存 `reviews/citation_audit.csv` 和核实后的 `paper/refs.bib`。

## 7. 匿名与 Artifact

- 评审模式不出现姓名、单位、个人仓库名或致谢；
- code 和 data 各打成一个匿名 `.zip/.tgz`，或匿名仓库；
- 不使用 Google Drive、Dropbox 等可追踪链接；
- README 包含 environment、seed、hardware、data license 和复现命令；
- 不提交私有或无许可数据。

## 8. 最终门

声明完成前全部通过：

- PDF 从 source 编译；
- 正文页数符合；
- Limitations 存在；
- References 完整可编译；
- 匿名检查通过；
- 表/图与 source result 一致；
- 每个 headline claim 可追溯；
- 模拟审稿无未解决 top-three 拒稿问题；
- artifact 存在、匿名、可复现；
- Responsible NLP Checklist 完整且一致，AI 使用已披露；
- ARR desk-reject 风险清除，`reviews/arr_compliance.md` 记录 topic area、contribution type 和 service-contributor 计划。
