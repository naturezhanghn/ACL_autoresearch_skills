# ACL Autoresearch Skills

[English](README.en.md)

一篇论文要回答什么问题，什么观察能区分可能的解释，现有结果支持多强的结论？这三个问题决定下一步该补数据、做实验、改图还是改一句话。五个技能共用同一研究目录和证据版本。

![研究总控与四个专用技能](docs/architecture.png)

## 从哪里开始

| 你手上的材料 | 调用 | 交接给下一步的产物 |
|---|---|---|
| 研究想法，尚无可靠结果 | [acl-autoresearch](acl-autoresearch/SKILL.md) | 核对近邻工作、定义指标和比较对象，以小规模试验验证方案，再保存正式运行记录 |
| 研究所需语料尚缺 | [acl-data-collection](acl-data-collection/SKILL.md) | 给定总体、采集边界和划分单位，交付可追溯的快照、数据卡及泄漏检查 |
| 方法说明、真实案例或实验记录 | [acl-paper-figures](acl-paper-figures/SKILL.md) | 方法和案例生成概念图；实测数据生成统计图与配套表格，同时保留来源和单位 |
| 已有证据，需要写或改指定章节 | [acl-paper-writing](acl-paper-writing/SKILL.md) | 把主张、证据与范围写入启用的章节，核对图注、引文与数字 |
| 已有稿件，需要统稿、回应审稿或交付 | [acl-paper-refinement](acl-paper-refinement/SKILL.md) | 沿主文件定位章节，按证据修订，重编译受影响的稿件；投稿交付时再完成 ARR 检查 |

## 继续修订已有论文

把技能目录和目标论文目录交给 Codex。例如：

```text
用 $acl-paper-refinement 修订这份已有稿件。先读 paper/main.tex 和它实际引入的章节，
用一句话写清研究问题、比较和可支持的结论。根据 results/ 和图表核对正文；
逐句修改受影响之处，用项目原有的构建命令重新编译，保留旧定稿供对照。
```

若主张发生改变，先核对对应实验的样本、分母和比较条件，再依次更新结果、图表、摘要与结论。若只改文字，核对涉及的证据和交叉引用即可。发现结论只在某个条件下成立，直接把条件写进结论。

## 从想法开始

提供研究想法和这个目录，或请 Codex 从仓库安装所需技能。完整研究使用总控，单项任务可以直接调用专用技能。[GitHub 仓库](https://github.com/naturezhanghn/ACL_autoresearch_skills)

```text
用 $acl-autoresearch 把这个想法发展成 ACL 长论文。先核验最接近的工作和数据来源，
明确能推翻研究假设的观察，再设计 pilot。获得结果后据此确定论文的核心主张。
```

本项目完整稿的正文目标为长稿 8 页、短稿 4 页。总控把证据、编译结果和目标周期的合规记录交给作者。模板、篇幅和作者声明依据具体投稿周期复核。[阶段与文件交接](docs/workflows.md) · [技能清单](SKILLS.yaml)

维护技能包时，在仓库根目录执行 `python3 -B validate_collection.py`。依赖列在 [requirements.txt](requirements.txt)。该命令检查技能入口、文件链接、脚本语法和 schema。论文的实验验证与就绪检查在具体论文目录上执行。
