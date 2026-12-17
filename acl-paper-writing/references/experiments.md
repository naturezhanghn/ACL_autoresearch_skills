# Writing the ACL Experiments Section

For each comparison, report the accessible gold pool, how it was spent, manual screening, tuning opportunities, preparation and training cost. State which dimensions were matched and which differed. If direct training could reuse validation labels, report that rival or explain the missing contrast. See the [comparison worksheet](../../acl-autoresearch/references/comparison-budgets.md) and [evidence from ACL papers](../../acl-autoresearch/references/resource-and-evaluation-lessons.md).

Experiments answer the paper's questions with saved evidence. Each subsection should have one job: effectiveness, mechanism, generality, efficiency, robustness, or a bounded failure analysis.

## Shape

Start with the [verified result brief](verified-results.md) where the study has a full replay. Identify the primary comparison and protected condition. Preserve the strongest competing explanation, the intact reference and all failures that could change the conclusion.

1. **Setup.** Data, splits, models, baselines, metrics, decoding, compute, and evaluation unit.
2. **Main result.** The primary comparison, one table or figure, and the supported interpretation.
3. **Ablation or diagnostic.** Remove or change the key mechanism.
4. **Robustness or slice analysis.** Languages, domains, prompts, subgroups, or seeds when the claim needs them.
5. **Error analysis.** Qualitative or quantitative failures that bound the claim.

## Table Contract

Use `booktabs`:

```latex
\begin{table}[t]
\centering
\small
\caption{Setting, metric direction, and comparison.}
\label{tab:main}
\begin{tabular}{lrr}
\toprule
Method & Metric & $n$ \\
\midrule
Baseline & 0.00 & 0 \\
Ours & 0.00 & 0 \\
\bottomrule
\end{tabular}
\end{table}
```

Every number must come from a saved result file. State denominators, uncertainty, and whether higher or lower is better. Do not bold a "best" value unless the comparison is complete and fair.

## Writing Rules

- State the question before the numbers.
- Report the main comparison before secondary slices.
- Separate observation from causal explanation.
- Do not call a balanced subset the full benchmark.
- Keep parse failures and missing outputs in the denominator when applicable.
- Put full prompts, extra slices, and extended tables in the appendix; keep the decisive evidence in the body.

## ACL-Specific Checks

- Dataset and language coverage are explicit.
- Baselines include task-specific ACL work when available.
- Metrics match the task: accuracy, F1, EM, BLEU/ROUGE, coverage, calibration, risk, or human agreement.
- The model panel and prompts are described enough for reproduction.
- The conclusion does not exceed the evaluated setting.
