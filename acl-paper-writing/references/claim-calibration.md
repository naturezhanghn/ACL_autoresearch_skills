# Claim Calibration

Every sentence that evaluates the work must match the evidence supplied. Calibration is not modesty; it is choosing the strongest wording the evidence supports.

## Claim Classes

| Class | Evidence needed | Allowed wording |
|---|---|---|
| Headline | Saved main result, table, or figure | "improves", "reduces", "recovers", "outperforms" with the compared setting |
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

Record each claim before drafting:

```yaml
- id: C1
  type: headline
  claim: "The method improves X on Y under Z"
  evidence: results/main.json
  sections: [abstract, introduction, results]
```

The writing skill may narrow a claim; it may not invent evidence or promote a diagnostic to a headline.
