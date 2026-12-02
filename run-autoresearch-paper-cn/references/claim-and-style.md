# Claim 与 Style Gate

写 Abstract、Introduction、Method、Experiments 或大修前阅读。本文分开两个问题：

```text
证据支持的最强 claim 是什么？
这个 claim 在 ACL prose 中应该怎么写？
```

`prose-quality.md` 管声音；本文管 claim calibration、数字角色和 evidence map。

## 1. Claim Wording Ladder

选择证据支持的最高一级：

| 证据 | 写法 |
| --- | --- |
| proof | `We prove that ...` |
| 多 benchmark/setting 一致结果 | `We show / demonstrate that ...` |
| controlled experiment 或 ablation | `Removing X reduces Y by Z`；`X is responsible for ...` |
| 单 setting 或相关性 | `We observe that ...`；`This indicates ...` |
| 未直接验证的解释 | `likely because ...`，少用 |

不要因为结果有趣就越级。证据支持更强 claim 时，也不要为了显得谦虚而降级。

## 2. Claim Map

写 `logs/claim_map.yaml`：

```yaml
paper: "..."
claims:
  - id: C1
    text: "..."
    type: headline
    wording_strength: controlled_experiment
    scope: "..."
    status: supported
    evidence:
      - path: results/main.json
        json_path: macro_f1
        metric: macro_f1
        run_id: run_017
```

类型：

- `headline`：支撑论文的一两个主 claim；
- `supporting`：Introduction 或分析中使用的支持 claim；
- `table_only`：只留在表里、不在 prose 中强推的结果。

每个 claim 都要指向保存 artifact；带 `metric` 的 evidence 要有 `run_id`。

检查：

```bash
python3 scripts/check_claim_map.py check \
  --spec logs/claim_map.yaml --root . --strict
```

## 3. 数字角色

每个数字分配一个角色：

- **headline**：支撑 title/abstract claim 的一两个数字；
- **supporting**：Introduction 或结果叙事中的少量数字；
- **table_only**：ablation、secondary metric、per-dataset detail 或诊断。

不要把表格数值堆进段尾。结果句先写 claim，需要时再带一个或两个有 benchmark 和比较对象的数字。

## 4. Abstract 与 Introduction

### Abstract

默认弧线：

```text
setting → gap with reason → method/insight → one or two validated results
```

保持具体。不要写 limitation、failure case 或防御性 qualifier。缺失结果保留 `[TODO]`。

### Introduction

四个单元：

1. problem 和 setting；
2. 具体 gap 及为何存在；
3. proposed insight 和 mechanism；
4. 有证据的 contributions。

每条 contribution 指向后面的 table/figure/experiment/proof/analysis。点名最近工作，并给出一个可检查差异。

## 5. Wording 条件

| 词 | 必需 follow-up |
| --- | --- |
| novel/new | 相对于什么、新在哪里 |
| efficient/fast | time、FLOPs、memory 或 cost |
| robust/general/scalable | 测试范围或条件 |
| significant | 统计检验或 exact delta |
| state-of-the-art | 点名 baseline 和 benchmark |
| first | 有 related work 支持的精确 scope |

不要裸写 `has attracted increasing attention`、`extensive experiments demonstrate` 或 `plays an important role`。

## 6. 防御性边界

开篇写最强有支持 claim，不先写 disclaimer。真实 limitation 放必需的 Limitations 节。不要在每段、每个 caption 或 abstract 末尾都加小免责声明。

Integrity warning 和 provisional reviewer verdict 留日志，不写进论文 prose。

## 7. Style Check

```bash
python3 scripts/check_draft_style.py check \
  paper/sec/0_abstract.tex paper/sec/1_intro.tex \
  --output logs/draft_style.json
```

报告：

- em/en dash 和 LaTeX dash；
- `not X but Y`；
- `key insight is`；
- boilerplate attention/experiment；
- empty role；
- defensive disclaimer；
- trailing participial clause（`..., making ...`）；
- 异常的平均句长。

这是人工阅读候选清单，不是 publication score。逐条在上下文中检查；不要为了清零指标写出机械短句。

## 8. Corpus Caveat

Best-Paper-Writing-Skill 的语料是 CVPR/ICCV/NeurIPS。ACL 的 section 结构、related work 密度、resource paper、multilingual 和 evaluation 风格不同。借结构和 claim discipline，不照搬 CVPR 百分比阈值。

声称数值 style threshold 前，先建立或引用 ACL-specific corpus。否则只把 checker 当 warning system。

## 9. 推导类 Claim

对于 theorem、lemma、approximation、bound 或 complexity result：

- 只有完整 proof 且 assumptions 明确时才写 `proof`；
- approximation 用 `approximately`、`under the assumption` 或 `in the tested regime`；
- 写清 scope 和 failure condition；
- 指向 `logs/derivation/derivation.yaml` 和 checks；
- 正文只需结果和 proof sketch 时，完整推导放 Appendix。

读 `references/math-derivation.md`，并在 promotion 前运行 `check_derivation.py` 与 `math_check.py`。

## 10. Final Gate

- 每个 headline claim 有 artifact；
- 每个数字 claim 有 direction、dataset 和 comparison；
- 无无支持的 SOTA/first/significant；
- Abstract/Introduction 无防御性 limitation；
- `[TODO]` 列在 `report.md`；
- `check_claim_map.py --strict` 通过；
- 推导类 claim 有 derivation contract、可执行检查和 paper location；
- 已朗读并修改段落级逻辑，不只是 phrase warning。
