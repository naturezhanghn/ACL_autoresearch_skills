---
name: acl-paper-figures
description: "Create ACL teaser and framework illustrations, dataset distribution and error analyses, or measured result plots (comparisons, ablations, uncertainty, scaling and heatmaps). Use for 科研绘图、框架图、数据分析图、结果图 or a figure-only revision."
---

# ACL Paper Figures

每篇完整论文必须有两张独立主文图：**teaser（视觉论点）**和**framework（方法/评估流程）**。这是本项目的用户要求，不宣称是ACL官方强制规定。两图不能用同一张泛化流程图充数；已有图也在用户要求全部重画时重新生成。

## 按输入选择绘图分支

| 请求和输入 | 执行入口 | 交付 |
|---|---|---|
| 方法、动机、评估协议或真实案例 → 概念图 | 下文概念图流程与风格参考 | 指定的 teaser 或 framework、图注及生成记录 |
| 原始样本、数据切片或预测记录 → 数据分析图 | [图型、字段与核验](references/data-plots.md) | 分布、分组箱线、散点、错误矩阵或定性对照 |
| 已核验的实验表 → 结果图 | [数据绘图脚本](scripts/render_data.py) 和同一份图型指南 | 比较、消融、区间或趋势的矢量图与数据回执 |

单图任务只交付所选分支。完整论文按总控的 figure plan 准备独立 teaser、framework 和结果证据；将最终图、图注与源数据交给写作，已有稿件的替换与编译交给精修。缺少实测值时记录所需字段及来源，等待数据后再绘制。

## 概念图参考

绘图前读 [参考风格与两类图要求](references/visual-style.md)。用 `assets/style/teaser_reference.png` 和 `assets/style/framework_reference.png` 作风格参考。若用户提供新参考，尊重新参考；不要硬套旧内容或布局。

## 概念图流程

1. 读当前有效正文、方法公式、结果和图注。先写 `figures/source/<revision>/figure_pair_spec.json`：每图包括主张、每个标签、关系、来源、禁止暗示、最终印刷宽度、参考图与提示词。结果来自已验证数据；玩具例子必须明确标成 illustrative/toy。
2. 备份当前源文件、图、PDF与哈希。候选输出放 `figures/candidates/<revision>/`，新最终图用独立版本名；不得未经检查直接覆盖有效图。
3. 使用用户指定绘图接口；本项目沿用用户指定的 `gptimage2.txt` 配置路径，通过 `--config` 显式传入；不在技能中硬编码机器路径。配置仅运行时读取，不输出密钥、端点或原始错误体。参考图传入编辑接口。可用 `scripts/render_concept.py --spec <spec.json> --kind teaser --config <config> --output <candidate.png>`；framework同理。若没有指定接口，使用可用imagegen工具。数值曲线、置信区间和统计图用真实JSON/CSV及可复现矢量绘图，不能让生成模型画出假结果。
4. 对每张候选逐项检查标签、方向、公式、计数、图例、示例真实性与视觉效果；错误则改提示并生成新候选。打开实际图片检查，不能只看API成功。保持机制与证据真实，不为了画面漂亮添加模块、训练阶段或性能提升。
5. 将两张合格图接入主文：teaser在引言附近，framework在方法附近，均被正文明确引用。图注解释图义与范围。重新编译，检查实际印刷尺寸的文字、裁切、溢出和交叉引用；在本项目长论文约束下保持正文恰好8页。通过凝练冗余文字/调整合理浮动位置容纳，不缩小正文字号或藏起核心证据。
6. 保存图源提示、参考图哈希、生成元数据、每图视觉审核及当前PDF哈希。旧科学评审仅绑定旧稿；版式更新不能擅自宣称新稿重新获得科学评分。更新当前制品指针和交付包，保留旧包。

## 完整论文的概念图交付

每篇 `teaser` + `framework` 两张新最终图、两条独立图注、可追溯spec/prompt/API元数据、视觉核验记录、当前8页正文PDF。PNG需满足最终印刷分辨率（通常至少300dpi）；若原生矢量可得，同时保留PDF/SVG。把位图包进PDF不等于原生矢量。数值图继续采用矢量输出。
