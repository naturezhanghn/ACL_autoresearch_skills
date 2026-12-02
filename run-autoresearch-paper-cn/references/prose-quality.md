# ACL 写作质量

在起草、修改、压缩或演示改编任何论文文字前阅读。本文是本 skill 的本地写作标准，综合 press-release principle、CCF/Nature 式科学写作和去 AI 味编辑，不依赖外部 skill。

Claim-to-evidence 强度和 headline/supporting/table-only 数字角色使用 `references/claim-and-style.md` 配合本文。

## 1. 围绕最强有证据贡献组织

把论文视为科学发布会，而不是项目日志或防御性自审。先识别保存证据真正支持的最强贡献，再把问题、方法、结果和讨论围绕它组织。

不要平均展示每个实验，不要叙述团队尝试过程，不要主动暴露证据不要求讨论的弱点。

论证链：

```text
重要问题
→ 前人工作的具体缺口
→ 本文 insight 或 mechanism
→ 隔离机制的证据
→ 有边界的 implication
```

每个 contribution 都必须指向后面的 table、figure、experiment、proof 或 analysis。没有证据指针的 claim 只是草稿笔记。

## 2. 去防御性写作的决策阶梯

证据弱于原故事时，按顺序：

1. 删除与中心 claim 无关的材料；
2. 把 claim 收窄到证据支持的条件；
3. 改变能体现真实贡献的评价维度；
4. 如实描述 trade-off 或应用边界；
5. 重排实验，让最强证据承担主结果；
6. 围绕真实成立的结果重构论文；
7. 只有无法回避、影响核心结论或是 venue 要求时，才写 limitation。

避免反射式自我削弱，例如“遗憾的是”“仅仅”“仍明显落后”“效果有限”，或每节末尾都加警告。保留有校准的不确定性、公平比较约束、承重的 negative results 和必需披露。

不要替 reviewer 攻击论文。结果不支持某场比赛时，不要把该比赛设成主线。

## 3. 去 AI 味编辑

这些是结构性编辑目标，不是单词黑名单。

- 把“not X but Y”改成正面 claim，除非否定部分确实纠正读者已有信念。
- 删除重复上一段的单句戏剧性 closer。
- 意义不是三项时，拆掉 forced triad。
- 把 em dash/en dash 改成句号、逗号、冒号或括号；只在 code、命令、路径、引用或用户提供且使用 dash 的样本中保留。
- 删除 “let us dive in”“here is what you need to know”“the real question is” 等 staged opening。
- 删除 “at its core”“what really matters”“a testament to”“pivotal”“crucial”“groundbreaking”“rich landscape” 等空泛包装，除非技术语义需要。
- 不用粗体标签做装饰，不把每段都写成 vertical list。
- 删除 chatbot residue、drafting note、knowledge-limit disclaimer 和“文档是如何组装的”这类 method narration。
- 变化句长，优先具体主语和动词；准确时直接用 is/are/has。

若 robust、significant、novel、efficient 有精确定义或已验证比较，可以保留；不要把真实 hedge 改成虚假自信。

## 4. 科学 prose 规则

- 直接写 problem、mechanism 和 evidence，不写 reviewer reassurance 或想象中的 objection dialogue。
- 主动语态能明确 actor 时用主动；actor 未知或不重要时可用被动。
- 没有统计检验或操作定义时，不写 significant。
- oracle、executor、retrieval upper bound 或 data constructor 不能叫 “our method”。
- 没有保存结果中的 matched comparison，不声称 SOTA。
- 区分 planned work 和 completed evidence；缺失结果保持缺失。
- 原样保留 equation、symbol、dataset count、metric direction、unit、citation key 和 uncertainty。
- 数据交给 table/figure；prose 解释读者应理解的关系。

## 5. 分节职责

### Abstract

四个动作：context、gap、proposed route、validated headline result。只有数字经过验证且与最终表一致时才写数字。不要用泛泛 future work 结尾。

### Introduction

四段：problem、prior-work gap、proposed insight、contributions。贡献列表具体且指向证据；不要用长背景开头，也不要在贡献未建立时先道歉。

### Related Work

按 2-4 个技术主题组织。每个主题写：前人覆盖什么、仍缺什么、本文最小可辩护差异。不要逐篇罗列。

### Method

定义 task、input、output、assumption、mechanism、training/inference 和 complexity。符号与 equation、code、framework figure 一致。解释模块为何需要，而不只是命名。

### Experiments

报告 data/split、baseline、metric、main result、ablation 和 error analysis。每个实验回答一个 claim 或排除一个 alternative。先描述结果再解释；最终表不存在前不要写 result story。

### Conclusion

总结解决了什么、证据证明了什么、边界内 implication 是什么。不要引入新结果、新方法或突然的弱点列表。

### Limitations

写真实 scope、assumption、failure mode 和未解决外部约束。放在 Conclusion 后、References 前；不要写成第二个 Results，也不要变成防御性免责声明。

## 6. 修改循环

每个 section/subsection：

1. 标出 AI-like 和 defensive pattern；
2. 找出段落科学信息；
3. 围绕该信息重写段落；
4. 对照保存 artifact 核对数字、引用、术语和 claim 边界；
5. 读一遍，检查节奏和具体性；
6. 再扫 contrast、closer、triad、dash、inflated significance 和 generic transition；
7. 整合并编译受影响页面。

不要逐词修补 flag；段落主旨不清时重写整段。

## 7. 边界

本文改善表达，不创造证据、不解决缺失引用、不把 null result 变成 positive result，也不授权 artifact 不支持的 claim。Prose 与 evidence 冲突时，修证据或收窄 claim，不要把冲突润色掉。
