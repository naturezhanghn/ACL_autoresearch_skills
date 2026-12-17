---
name: acl-paper-figures
description: "Create evidence-grounded ACL figures and matching tables: teaser/framework concept figures plus data/result figures for dataset distributions, main results, ablations, uncertainty, calibration, risk-coverage, efficiency and error analyses. Use for drawing, redrawing or analyzing saved experimental results; does not run experiments or invent measurements."
---
# ACL Paper Figures

Start with the question and saved evidence. A paper should let readers see where the proposed explanation could fail.

## Before plotting an effect

1. Pair methods by the same evaluation IDs. Check unmatched items, duplicates, missing predictions and exclusions before estimating the effect. Preserve the chosen population. Keep a development search trace separate from a frozen test comparison.
2. Identify the independent unit. For repeated prompts, keep every variant and both methods together when resampling the original question or document. Report rows, clusters, the weighting rule and the interval method. Separate fixed-seed item uncertainty from variation across fitted seeds. Recompute corpus BLEU, macro-F1 and other nonlinear metrics on every resampled corpus. Averaging isolated item scores changes the question.
3. Show the signed change against a strong comparator and the intact baseline. Put benefits next to losses on the guard condition. Compare effects directly before claiming an interaction. One interval excluding zero and another crossing it is insufficient. For paired additive scores use `cluster-interaction` with `--layout shared` or `disjoint` as appropriate. See [clustered inference](references/cluster-inference-and-macros.md).
4. Export the vector plot, LaTeX table and numerical macros from the **same frozen, unrounded summary**. Match units, denominator, decimal precision and SHA-256 across outputs. Include uncertainty and workload in the caption. Inspect the compiled figure at printed width and in grayscale. Use direct labels, line styles or symbols as well as color.

For a ranking that changes under a new rubric, plot the paired transitions or display both margins on the same row. Include exact ties and distinguish them from unresolved intervals. If each initial panel has a different number of eligible repairs, put its count beside its conditional share. Separate marginal bounds cannot supply a transition table.

For multiple panels sharing one unknown reference, show how many conclusions hold simultaneously. A range bar per panel can hide mutually exclusive extrema. Mark any attaining example with its assignment or profile ID and report the size of the feasible set. Label counts as probabilities only if a sampling law warrants it.

For a selective predictor, distinguish the point set on development data from a sweep of test scores. Mark when a fixed-count comparison uses the test distribution. If several scores tie at the boundary, show the attainable hit range separately from sampling uncertainty. Label both the number released and the full denominator.

## Rendering tasks

- **Concept figures**: teaser, framework, or system schematic.
- **Data/result figures**: main comparison, ablation, distribution, uncertainty, calibration, risk-coverage, efficiency, error analysis, qualitative panel, and matching table.

Both branches share one evidence ledger but do not mix rendering methods.

## Choose a Branch

| Input and purpose | Branch / implementation | Read when needed |
|---|---|---|
| Explain the problem, contribution, mechanism, or system | Teaser / framework / system; generated concept art or deterministic vector schematic | [Visual style](references/visual-style.md), [Concept workflow](references/concept-workflow.md) |
| Raw seeds, paired samples, or independent groups | `scripts/analyze_results.py`: mean, paired, reliability, risk-coverage, confusion | [Statistical contract](references/statistical-analysis.md) |
| Verified result table or data sample | `scripts/render_data.py`: 11 vector plot types for main results, ablations, distributions, trends, calibration, risk-coverage, and error slices | [Plot selection](references/data-plots.md) |
| Real inputs, labels, model outputs, error types | Qualitative panel with sample IDs; prefer LaTeX tables for long text | [Qualitative panels](references/qualitative-panels.md) |
| Result table shared with a figure | `scripts/export_table.py`: booktabs table with explicit column order | [Plot selection](references/data-plots.md) |
| Replace a figure, place it in the paper, check the final PDF | Candidate -> inspect -> place -> compile -> layout audit | [Delivery contract](references/figure-delivery.md) |

## Shared Contract

1. Identify the question, claim and print width. For a measured comparison, also identify the data version, comparison set and independent unit. If results are missing, write an analysis plan; never draw an expected winning curve.
2. Concept figures use a fact-checked spec. Statistical plots state the estimator first and save the processing script, filters, and input hashes. Rendering does not silently average, impute, or retune a metric.
3. Export the figure and table from the same data source. Keep colors, model order, units, denominators, splits, and seeds consistent across the paper. Hand-drawn style is for concept figures only; numeric axes use a clear standard font.
4. Write new candidates to new paths and keep the last verified file. Open the actual image, inspect labels, colors, arrows, intervals, crops, and captions at final width, then place it in the paper.
5. A complete-paper deliverable has a teaser and a framework with distinct jobs (project convention, not an ACL rule), plus the result figures needed to assess the main claim. Do not draw every plot type to fill a quota. Check the project body target (8 long, 4 short) at full delivery and follow the live venue guide for submission.
6. Return figures, captions, sources, commands, receipts, and open issues to writing/refinement. Visual polish does not create a new scientific score or trigger a rerun or upload.
7. Write `reviews/visual_audit.md` with one row per figure: file, data or spec source, render command, print width, inspection result, and any open issue.

For experiment figures, distinguish development search from held-out confirmation in the source table and caption. Draw a search trajectory from the iteration ledger, including discarded trials. Draw the paper’s main comparison from the frozen candidate and baseline on the same evaluation units. When cost and quality move in opposite directions, show both with their units.

## Tools and Installation

Statistical tools use Python, NumPy, and Matplotlib. Concept generation needs an OpenAI-compatible SDK; PDF inspection may use PyMuPDF. The skill can be installed and used without the orchestrator.

`scripts/render_concept.py` exposes `--spec --kind --config --output`. Use the user's config when an endpoint is supplied; credentials are read at runtime only and never written to figures, logs, or releases. When no compatible endpoint exists, use the host image tool and keep the same spec and audit record. See [Plot selection](references/data-plots.md) for runnable examples with synthetic demo data.

For dependent prompts use [clustered comparisons, selection and numerical macros](references/cluster-inference-and-macros.md). Use an editable vector specification for boxes and arrows. Use the style-reference image workflow for an illustrated teaser or a user-specified visual style. The LaTeX placements in `assets/latex/` belong to this skill.
