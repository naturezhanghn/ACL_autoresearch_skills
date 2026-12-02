# 数学推导契约

当 ACL 论文包含形式化 task definition、loss/objective 推导、inference algorithm、proof、approximation、bound 或 complexity claim 时阅读。

目标不是增加公式，而是让每个数学 claim 都能从假设检查到代码，再进入论文。

## 1. 推导目录

```text
logs/derivation/
├── derivation.md
├── derivation.yaml
├── symbols.tsv
├── assumptions.yaml
├── checks.yaml
├── checks.json
├── code/
│   ├── derive.py
│   └── verify_numerically.py
└── figures/
```

`derivation.yaml` 是机器契约，`derivation.md` 是 prose 解释。

## 2. 契约字段

从 `assets/derivation-spec.example.yaml` 开始：

```yaml
title: "..."
problem: "..."
report_path: "logs/derivation/derivation.md"
verification_report_path: "reviews/math_verification.md"
assumption_sensitivity:
  ambiguity: "..."
  interpretations: ["...", "..."]
  quick_check: "..."
  chosen: "..."
  why_chosen: "..."
  marginal_effect: "..."
symbols:
  - symbol: x
    meaning: "input feature"
    type: scalar
    domain: "real"
    unit: "none"
    defined_in: "Method / Task"
assumptions:
  - id: A1
    statement: "..."
    source: paper|data|standard|inferred|empirical
    why_needed: "..."
    if_false: "..."
    test: "..."
derivations:
  - id: D1
    claim: "..."
    steps:
      - equation: "..."
        justification: "..."
    result: "..."
    scope: "..."
    falsification: "..."
checks:
  - id: C1
    type: symbolic|numeric|gradient|boundary|monotonicity|dimensional|complexity|limit
    description: "..."
formula_code_map:
  - formula_id: D1
    code_path: code/derive.py
    function: derive_gradient
    checks: [C1]
paper_locations:
  body: ["Method / Objective"]
  appendix: ["Appendix A / Derivation"]
```

## 3. 假设敏感性

定下解释前记录：

- ambiguity；
- 至少两种 interpretations；
- 能区分解释的 quick check；
- 选择的 interpretation；
- 为什么选；
- 如果为假，后续结果会怎样变化。

这防止后续子问题新增条件却没有边际效果。

## 4. 符号与假设

每个符号要有：

- 名称；
- 自然语言含义；
- 类型（scalar/vector/matrix/distribution/set）；
- domain；
- unit 或 `none`；
- 首次定义位置。

每个假设要有：

- statement；
- source；
- 为什么推导需要；
- 如果不成立会怎样；
- 如何测试；
- 在论文、数据、标准实践还是推断中。

没有测试的 inferred assumption 是 warning，必须在论文中明示或列为 limitation。

## 5. 推导步骤

每步记录：

```text
equation
justification
scope/condition
code reference（如果实现）
```

不要跳过非显然代数步骤；不要引入符号表外的符号；不要在没有 assumptions/scope 时写 theorem/lemma/approximation。

最终结果需要：

- scope；
- failure/boundary condition；
- falsification test；
- paper location。

## 6. 公式-代码映射

每个已实现推导映射到：

- formula/derivation id；
- code path；
- function；
- linked check ids。

这防止论文公式和代码公式悄悄分叉。

## 7. 检查

```bash
python3 scripts/math_check.py check \
  --spec logs/derivation/checks.yaml \
  --output logs/derivation/checks.json
```

支持：

- `symbolic`：`lhs - rhs` 化简为 0；
- `numeric`：在声明变量值上计算；
- `gradient`：解析梯度与有限差分比较；
- `boundary`：边界/极限点；
- `monotonicity`：区间内导数符号；
- `limit`：符号极限；
- `complexity`：渐进阶 ratio/limit。

有限检查不能证明一般定理，必须记录这一限制。

## 8. 结构门

```bash
python3 scripts/check_derivation.py check \
  --spec logs/derivation/derivation.yaml \
  --root . --strict \
  --output logs/derivation/derivation_gate.json
python3 scripts/check_math_verification.py check \
  --report reviews/math_verification.md --strict \
  --output logs/derivation/math_verification_gate.json
```

`BLOCKED` 表示符号、假设、推导、检查或 paper location 不完整；`PASS` 只是契约检查，不是数学正确性证明。

## 9. 论文位置

- **Method / Problem Formulation**：task、symbols、objective、constraints。
- **Method / Theory**：一到两个核心 proposition/derivation。
- **Experiments / Analysis**：理论的 empirical verification。
- **Appendix**：完整证明、额外代数、bound、反例。

正文要足够解释机制；Appendix-only proof 必须从正文引用并进入 claim map。

## 10. Claim Map 集成

Evidence 可写：

```yaml
evidence:
  - kind: derivation
    path: logs/derivation/derivation_gate.json
    run_id: derivation-v1
```

`check_claim_map.py --strict` 通过后，数学 claim 才能进入 Abstract/Introduction。

## 11. 常见失败

- assumption 缺失或隐藏；
- 正文、公式、代码、图中的符号定义不同；
- 优化目标与评估指标不同；
- approximation 被写成 exact identity；
- 代码梯度与 stated loss 不一致；
- boundary/degenerate case 产生 NaN/Inf；
- complexity claim 的测量实现不同；
- Appendix proof 使用未声明 theorem；
- 图箭头/方向与公式冲突；
- derivation result 用在 claim 中但不在 claim map。

出现这些问题时，修推导或收窄 claim，不要用 prose 抹平。

## 12. Run-State 阶段

理论论文建议：

```text
problem_analysis
→ assumption_ledger
→ derivation
→ derivation_code_check
→ implementation
→ numerical_check
→ paper_method
→ independent_review
```

每阶段用 `run_state.py` 和 `stage_gate.py`。仅有 Markdown 存在不算 accepted；结构门和 math checks 必须记录。
