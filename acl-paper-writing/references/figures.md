# Figure Responsibilities in Writing

A complete paper has a dedicated teaser, framework, and result figures in the main body (project convention). The writing branch owns each figure's claim, body placement, caption, and citation. Rendering and statistical rules belong to [acl-paper-figures](../../acl-paper-figures/SKILL.md); when installed separately, call it by its registered skill name.

The handoff includes the current method/symbols, verified result files, claim IDs, the question the figure answers, data splits/denominators, final column width, and available references. Main results, ablations, data analysis, efficiency, calibration, and error analysis choose plots by the research question; see [Plot selection](../../acl-paper-figures/references/data-plots.md).

A concept caption explains the observed contrast or method steps and identifies the panels. A quantitative caption gives the measured takeaway, comparison scope, units, sample size and uncertainty where applicable. Do not turn an execution log into a paper, and do not let a polished illustration replace the core evidence. Cite every figure in the body at a sensible location. ACL two-column papers use `figure`/`figure*` with relative widths, not a non-ACL float layout.

The optional TikZ, grid, and plotting templates in the [figure skill’s LaTeX assets](../../acl-paper-figures/assets/latex/) are starting points. Width, font size, typeface, and placement follow the unified figure skill and the actual ACL template. `scripts/check_figures.py` checks draft references and placeholders; it cannot prove that image content or a scientific conclusion is correct.
