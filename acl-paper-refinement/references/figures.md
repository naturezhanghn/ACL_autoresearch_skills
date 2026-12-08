# Revising figures after review

Record the reviewer issue, current figure ID, evidence version and intended correction. Retain the last verified figure until the replacement passes visual review. Send the revised method or measured table and intended print width to [the drawing skill](../../acl-paper-figures/SKILL.md). For a standalone installation, render numeric panels from saved data with a vector plotting tool; keep the script with the figure.

Recommended panels depend on the claim. Common choices:

1. paired delta or forest plot with a zero line;
2. the proposed method against the strongest matched baseline;
3. an operating-point curve when the claim is about a budget, threshold, or
   coverage trade-off;
4. language, region, domain, or source slices when the claim depends on them;
5. calibration or reliability by score bin when confidence is part of the
   method.

Keep deployable policies and diagnostics visually distinct.

## Captions

For a mechanism diagram, identify inputs, transformations and arrows. For a result plot, give the comparison, denominator, uncertainty unit and any omitted condition that affects interpretation. In a policy plot, distinguish deployable points from diagnostics.

Figure numbers, table numbers, and prose numbers must come from the same result
version.

## Verification

- Confirm the aspect ratio matches the slot.
- Confirm all labels are present and correctly spelled.
- Extract text from vector PDFs where possible.
- Compare plotted values with the source JSON/CSV.
- Check font size at final column width.
- Check clipping, overlap, and missing glyphs.
- Record the source script, source data, final PDF, and verification result.

If visual verification is unavailable, keep candidates separate, report the
limitation, and ask for a visual check before submission.

For analysis and rendering use the [single statistical contract](../../acl-paper-figures/references/statistical-analysis.md) and [figure delivery contract](../../acl-paper-figures/references/figure-delivery.md). Preserve this branch’s reviewer triage and evidence alignment; do not reimplement a second plotting workflow.
