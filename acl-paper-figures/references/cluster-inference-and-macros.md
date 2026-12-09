# Clustered comparisons, selection and figure receipts

Store one row per (method, unit). A unit can be a prompt variant, while its cluster is the underlying question or document. A paired analysis matches both arms on the same IDs and cluster assignments. The point estimate gives equal weight to each unit; the percentile interval resamples whole clusters. Wins and losses refer to positive and negative signed treatment-minus-baseline differences. For lower-is-better metrics, interpret signs accordingly.

```sh
python scripts/analyze_results.py cluster-paired data/predictions.csv results/delta.json \
  --unit prompt_id --cluster question_id --method method --baseline base --treatment proposed \
  --value exact_match --unit-description "paired prompt variants, resampled by question"
```

For selective answering, predeclare a threshold grid, risk target, family of methods and confidence level before examining calibration outcomes. The default grid is 0, 0.1, …, 1. The following command tests three thresholds per method. If comparing methods across separate invocations, supply the total number of tested method–threshold pairs with `--num-hypotheses`. Freeze the selected operating point before evaluating held-out data. A result with no qualifying threshold is a valid calibration outcome.

```sh
python scripts/analyze_results.py cluster-risk-bound data/dev.csv results/calibration.json \
  --group method --unit prompt_id --cluster question_id --score score --correct exact_match \
  --thresholds 0.7 0.8 0.9 --alpha 0.10 --confidence 0.95 --unit-description "independent question clusters"
```

Calibration uses independent representative clusters. Each cluster contributes its fraction of prompts accepted and its fraction accepted incorrectly. Coverage is mean accepted fraction; selective risk is the ratio of mean wrong fraction to mean accepted fraction. Thus each cluster has equal total weight. If the intended population gives every prompt equal weight and cluster sizes vary, this target can differ. For each fixed threshold and its true risk `r`, a cluster’s wrong fraction minus `r` times its accepted fraction has mean zero and lies in an interval of width one. The one-sided Hoeffding bound and a Bonferroni union bound across the prespecified family give the reported upper confidence bound. Small samples can produce an upper bound of one even with zero observed errors. Distribution shift or dependent clusters require a different analysis.

Use the same summary as the source of both tables and text macros. Inspect the final figure at print width. The macro exporter accepts finite numeric value columns and checks generated command names for collisions.

```sh
python scripts/export_macros.py results/summary.json tables/metrics.tex \
  --key-cols method --val-cols estimate low high --digits 3
python scripts/render_schematic.py --spec figures/spec.json --output figures/framework.pdf
python scripts/demo_figures.py --output scratch/demo
```

For a pipeline schematic, set `kind` to `pipeline-dag`, supply `stages` with unique `id`, `title`, and `x,y,w,h` on a 0–100 canvas, and connect them with `arrows` containing `from` and `to` IDs. A `prefix-comparison` uses a numeric `budget` and labeled `rows` of positive-length `segments`. Both write vector PDFs with data-to-output SHA-256 receipts.
