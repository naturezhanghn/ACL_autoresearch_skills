# Mathematical Derivation Contract

Use this reference when an ACL paper contains a formal task definition, a loss
or objective derivation, an inference algorithm, a proof, an approximation, a
bound, or a complexity claim.

The goal is not to produce more equations. The goal is to make every
mathematical claim inspectable from assumptions through code and into the paper.

Every paper needs a precise formalization of its task and evaluation metric. A
load-bearing derivation or formula (objective, loss, estimator, bound,
mechanism, or metric definition) is required only when the paper's claim depends
on it. Mathematics must fit the ACL topic and be verified, not decorative.

For every mathematical claim, three-way consistency is mandatory:

- the Method instantiates the derived formula (formula-code map, §6);
- the Experiments empirically verify it (§7 checks plus the experiment-level
  verification in §7.1);
- the claim made is the quantity derived and verified.

A decorative theorem that no experiment or claim uses is an anti-pattern; remove
it or replace it with the formalization the method actually needs. If the code
optimizes a different objective than the paper derives, or no experiment tests the
derived quantity, repair the method or experiment before drafting. The objective
optimized, the metric evaluated, and the claim made must be the same quantity or
explicitly related.

## 1. Derivation Artifacts

Keep a derivation package under the idea directory:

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

The machine-readable contract is `derivation.yaml`. The prose explanation is
`derivation.md`.

## 2. Required Contract

Start from `assets/derivation-spec.example.yaml`.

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
  experiments: ["Experiments / Mechanism verification"]
  appendix: ["Appendix A / Derivation"]
experiment_verifications:
  - derivation_id: D1
    prediction: "Removing the derived term has the predicted effect."
    artifact: "results/mechanism_verification.json"
    run_id: "mechanism-verification-001"
    result_path: "checks.D1.passed"
    dataset: "named held-out or controlled real-data split"
    paper_location: "Experiments / Mechanism verification"
```

## 3. Assumption Sensitivity

Before committing to an interpretation, record:

- the ambiguity;
- at least two interpretations;
- a quick check that distinguishes them;
- the chosen interpretation;
- why it is chosen;
- what would change in later results if it were false.

This prevents a later subproblem from erasing the marginal effect of a new
condition.

## 4. Symbols and Assumptions

Every symbol has:

- a name;
- a plain-language meaning;
- a type (scalar, vector, matrix, distribution, set);
- a domain;
- a unit or `none`;
- the place it is first defined.

Every assumption has:

- a statement;
- a source;
- why the derivation needs it;
- what fails if it is false;
- how it was tested;
- whether it is in the paper, data, standard practice, or inferred.

An inferred assumption without a test is a warning. It must be made explicit in
the paper or marked as a limitation.

## 5. Derivation Steps

Each step records:

```text
equation
justification
scope or condition
code reference, if the equation is implemented
```

Do not skip a non-obvious algebraic step. Do not introduce a symbol that is not
in the symbol table. Do not state a theorem, lemma, or approximation without its
assumptions and scope.

The final result needs:

- a scope;
- a failure or boundary condition;
- a falsification test;
- a paper location.

## 6. Formula-Code Mapping

Every implemented derivation should map to:

- the formula/derivation id;
- the code path;
- the function;
- the linked check ids.

This prevents the paper's equation and the code's equation from silently
diverging.

## 7. Checks

Use `scripts/math_check.py` for executable checks:

```bash
python3 scripts/math_check.py check \
  --spec logs/derivation/checks.yaml \
  --output logs/derivation/checks.json
```

Supported check types:

- `symbolic`: simplify `lhs - rhs` and verify zero;
- `numeric`: evaluate an expression at declared values;
- `gradient`: compare analytic and finite-difference gradients;
- `boundary`: evaluate a limiting or boundary case;
- `monotonicity`: check a derivative sign over an interval;
- `limit`: compare a symbolic limit to an expected value;
- `complexity`: a limit/ratio check for asymptotic order.

No finite set of checks proves a general theorem. Record that limitation.

### 7.1 Experiment-level verification (mandatory)

Symbolic and numeric checks are necessary but not sufficient. At least one saved
experiment must verify the derived quantity on real data, for example:

- an ablation removes the derived term and the predicted drop occurs;
- a measured bound or inequality holds across the tested regime;
- a gradient/monotonicity prediction matches the observed training behavior;
- an estimator's bias/variance or limit behavior matches the derivation.

Record this verification in the derivation contract, claim map, and Experiments
section. `results/...json` must contain a real saved observation, not a prose
declaration. For a resource or measurement paper, verify the estimator,
aggregation, or metric against independently annotated gold or a controlled
manipulation. A formal definition need not be a theorem, but its implementation
and failure conditions must still be tested.

## 8. Structural Gate

```bash
python3 scripts/check_derivation.py check \
  --spec logs/derivation/derivation.yaml \
  --root . --strict \
  --output logs/derivation/derivation_gate.json
python3 scripts/check_math_verification.py check \
  --report reviews/math_verification.md --strict \
  --output logs/derivation/math_verification_gate.json
```

In strict mode, every derivation must have an experiment verification and an
Experiments location. `BLOCKED` means the symbol table, assumptions, derivation
steps, checks, experiment evidence, or paper locations are incomplete. `PASS` is
only a contract and artifact check; it does not prove mathematical correctness.

## 9. Paper Placement

Use this split:

- **Method / Problem Formulation**: task, symbols, objective, constraints.
- **Method / Theory**: one or two central propositions or derivations.
- **Experiments / Analysis**: mandatory empirical verification of the derivation
  (§7.1), not only task scores.
- **Appendix**: full proofs, algebra, extra bounds, counterexamples.

The main paper should contain enough derivation to understand the mechanism.
Appendix-only proofs must still be referenced from the main text and listed in
the claim map.

## 10. Claim Map Integration

An evidence item can have `kind: derivation` or `kind: proof`:

```yaml
evidence:
  - kind: derivation
    path: logs/derivation/derivation_gate.json
    run_id: derivation-v1
```

`check_claim_map.py check --spec logs/claim_map.yaml --root . --strict` must pass before the claim is promoted into the
Abstract or Introduction.

## 11. Derivation Failure Modes

- assumption missing or hidden;
- symbol defined differently in text, equation, code, and figure;
- objective optimized differs from metric evaluated;
- approximation presented as an exact identity;
- gradient in code differs from the stated loss;
- boundary or degenerate case produces NaN/Inf;
- complexity claim measured on a different implementation;
- proof in Appendix uses an unstated theorem;
- figure arrow or direction contradicts the equation;
- derivation result is used in a claim but not in the claim map.

When one of these occurs, repair the derivation or narrow the claim. Do not
polish around the inconsistency.

## 12. Run-State Phases

For a theory-bearing paper, use:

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

Each phase uses `run_state.py` and `stage_gate.py`. A derivation phase is not
accepted merely because the Markdown exists; the structural and math checks
must be recorded.
