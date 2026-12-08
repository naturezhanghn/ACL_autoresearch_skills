# From Candidate to Paper Artifact

Record for each figure: `figure_id`, role, claim ID, source data/run ID, analysis command, render command, figure path, caption, print width, input/output SHA-256, visual review, and PDF page. If a file or review is missing, mark it `pending`; never fill in `PASS`.

1. Check the data, interval meaning, and every value. Main results, tables, and prose must use the same result version.
2. Open the actual image. Check arrows, spelling, minus signs, decimals, legends, units, whitespace, and complete labels. Concept figures should be 9-11 pt; numeric plots default to 9 pt. If too dense, remove labels, split panels, or use a full-width figure instead of shrinking the body text.
3. Back up the verified figure and TeX before replacement; new files use a revision name. Cite the teaser, framework, and each result figure explicitly in the body. Captions state comparison, data range, denominator, and uncertainty unit.
4. Compile the final PDF and confirm the image is embedded. Inspect the crop at final size, 300 dpi raster or native vector, missing glyphs, overflow, and cross-references. The body target (8 pages long, 4 short) is a project delivery rule, not a substitute for the current ACL/ARR rules.
5. Update the paper PDF and package pointers; move the old package to backup. Scientific completeness remains the job of the orchestrator/refinement checks. If visual inspection is unavailable, deliver candidates and state the limitation; do not call them final-approved.

`analyze_results.py` and `render_data.py` receipts establish data traceability; they do not replace visual inspection, sound statistical design, or causal argument.
