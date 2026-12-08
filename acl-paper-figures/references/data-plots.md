# Choose a Data Plot

Plotting renders verified tables only and never aggregates implicitly. Inputs are CSV, TSV, or JSON object arrays with finite values and complete required fields; missing values do not become zero. Use the [statistical contract](statistical-analysis.md) before plotting.

| Question | CLI kind | Input and notes |
|---|---|---|
| Main result / ablation comparison | `compare` | x category, y estimate; optional low/high interval endpoints; bars include zero |
| Paired difference / subgroup heterogeneity | `forest` | x category, y difference; low/high required; horizontal interval and zero line |
| Sample size / budget / sensitivity | `trend` | numeric x/y; one value per series and x; optional interval band; connect only when meaningful |
| Efficiency-quality / budget trade-off | `scatter` | measured x/y; state time, cost, hardware, and units; do not invent a Pareto frontier |
| Length, score, or latency distribution | `hist` / `ecdf` | one raw observation per row; numeric x; ECDF keeps ties |
| Seed / language distribution | `box` / `violin` | x group, y raw value; never treat a mean as a raw sample; violin needs at least two distinct values per group |
| Confusion matrix / data slice | `heatmap` | row, x column, y cell value; unique cells; missing in gray, explicit zero |
| Confidence calibration | `reliability` | x=`mean_confidence`, y=`accuracy`; explicitly drop empty bins; dashed line is ideal calibration |
| How much is answered / wrong | `risk-coverage` | x=`coverage`, y=`risk` in [0,1]; points only, keep tied-score blocks intact |

Defaults are a 3.0 in single column and 9 pt text. Use `--width 6.3` for a full-width figure, `--height` to adjust height, and `--xlabel/--ylabel` to state units. These are the ACL A4 text and column widths after the official 2.5 cm margins and 0.6 cm column gap. `--series` applies to trend, scatter, ECDF, reliability, and risk-coverage; keep the same color and marker per method across figures. Output native vector PDF/SVG plus a hash receipt. Visual overlap is not checked automatically.

```bash
python3 acl-paper-figures/scripts/render_data.py compare summary.json main.pdf \
  --x method --y estimate --low low --high high --ylabel 'Macro F1'
python3 acl-paper-figures/scripts/render_data.py forest delta.json delta.pdf \
  --x dataset --y estimate --low low --high high --xlabel 'Accuracy difference'
python3 acl-paper-figures/scripts/render_data.py risk-coverage risk.json risk.pdf \
  --x coverage --y risk --xlabel 'Coverage' --ylabel 'Selective risk'
python3 acl-paper-figures/scripts/export_table.py summary.json main.tex \
  --columns method estimate low high n_units --digits 3
```

For a multi-dataset summary, select one dataset explicitly or split panels before `compare`; otherwise duplicate method names are rejected. Tables escape LaTeX special characters, show null as `--`, and do not bold the "best" value or add significance stars automatically.

## Offline Demo

```bash
python3 acl-paper-figures/scripts/demo_figures.py --output /tmp/acl-figure-demo
```

This creates clearly labeled **synthetic test data**, runs five analyses, 11 plot types, and matching tables, and saves all inputs and receipts. The demo validates the toolchain; it is not a paper experiment or a performance conclusion. Multi-panel, hierarchical-interval, and special scientific figures use project-specific scripts under the same evidence and delivery contract.
