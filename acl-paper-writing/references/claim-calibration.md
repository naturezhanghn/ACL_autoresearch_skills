# Claim Calibration

Every sentence that evaluates the work must match the evidence supplied. Choose the strongest wording the evidence supports. Use the [verified result brief](verified-results.md) to draft traceable comparisons before editing for clarity.

## Claim Classes

| Class | Evidence needed | Allowed wording |
|---|---|---|
| Headline | Saved main result, table, or figure | Direction, magnitude and resolution of the measured comparison in its setting |
| Mechanism | Ablation or controlled intervention | "the gain is consistent with", "removing X reduces" |
| Scope | Coverage or boundary analysis | "on this release", "for these languages", "under this prompt" |
| Diagnostic | Error analysis or qualitative case | "we observe", "the failure mode is" |
| Proposal | No completed result | "we propose", "future work should" |

## Rules

- A headline number has one comparison, one metric, and one setting.
- Do not turn a single benchmark result into a general capability claim.
- Do not use "first", "state of the art", "robust", or "general" without a checked prior-work search and supporting evidence.
- Use "suggests" when the design identifies a pattern but not a causal mechanism.
- Use "shows" when a controlled comparison isolates the claimed factor.
- Keep the same claim strength in the abstract, introduction, results, and conclusion.
- Remove a claim that has no evidence instead of hedging it into vagueness.

## Claim Map

Reuse the project claim map. This illustrative entry shows how to pass an inconclusive result to the orchestrator. Replace the example with evidence from the working project.

```yaml
claims:
  - id: C1
    type: headline
    text: "The paired comparison did not resolve which method had higher accuracy."
    wording_strength: controlled_experiment
    scope: "Held-out items under the specified decoding rule"
    status: supported
    evidence:
      - path: results/paired.json
        kind: analysis
        metric: paired_accuracy_difference
        run_id: paired_eval_01
```

The writing skill may narrow a claim; it may not invent evidence or promote a diagnostic to a headline.
