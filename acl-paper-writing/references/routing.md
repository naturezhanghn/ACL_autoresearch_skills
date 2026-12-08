# ACL Paper Routing

Choose one primary paper type before drafting. The type controls the introduction, evidence order, and contribution wording.

| Type | Primary contribution | Typical ACL evidence |
|---|---|---|
| L1 Method | New mechanism or training/inference procedure | Main comparison + mechanism ablation |
| L2 Capability | A capability missing from current models | Controlled task + strong baselines + failure analysis |
| L3 Scaling | Cost, data, model, or compute scaling | Multiple scales + efficiency/quality trade-off |
| L4 Re-examination | New measurement or counter-evidence for an accepted claim | Controlled probes + paired analysis |
| L5 Mechanism | Explanation of an observed model behavior | Diagnostic experiments + alternative explanations |
| L6 Theory | Formal claim, bound, or analysis | Proof + synthetic or empirical verification |
| L7 Resource | Dataset, benchmark, annotation layer, or evaluation suite | Coverage, validation, baselines, leakage checks |
| L8 Measurement | New metric or evaluation protocol | Metric definition + comparison with existing metrics |

## Tension Type

Pick one tension for the introduction:

- **Tradeoff:** two goals pull apart.
- **Capability missing:** current models cannot perform the task.
- **Obvious fix too costly:** the simple solution is impractical.
- **Unexplained phenomenon:** a behavior lacks a measurement or explanation.
- **Open question:** existing evidence is inconclusive.
- **Belief overturned:** a controlled result contradicts an assumption.

Write the tension in the report before drafting. Do not use a tension the evidence cannot resolve.

## Default Arcs

- Method: task -> limitation -> insight -> method -> result -> implication.
- Resource: measurement gap -> construction -> validation -> baselines -> what is now measurable.
- Analysis: assumption -> controlled comparison -> dissociation -> implication.
- Theory: informal claim -> formal setup -> result -> proof idea -> verification.

## Route Check

Before drafting, record:

```text
paper_type:
tension:
closest_work:
decisive_evidence:
scope_boundary:
```

If the decisive evidence is missing, return to the experiment or data stage instead of writing around it.
