# Figure Contract

For teaser/framework pairs, read [acl-paper-figures](../../acl-paper-figures/SKILL.md). This project's full-paper deliverable includes both as distinct main-text figures; this is a project convention, not an ACL rule. Its supplied style governs typography and rendering; evidence constraints below remain binding.

Use this reference before planning or drawing any paper figure. It borrows the
planning discipline of the figure specification and the figure plan of the ACL
writing skill without making any external renderer a dependency.

## 1. Brief, Facts, Spec

For every major figure write:

```text
docs/figure/brief.md
docs/figure/facts.md
docs/figure/spec.md
```

- `brief.md`: the one sentence a reader must take away, the reader, the paper
  claim, the width, and what the figure must not imply.
- `facts.md`: every object, count, direction, connection, label, and source.
- `spec.md`: panels, components, relations, color roles, negative constraints.

Do not draw a mechanism before its facts are written. An unknown mechanism is
drawn dashed or left as a placeholder; it is not filled with a plausible-looking
box.

## 2. One Claim per Figure

Every figure has exactly one primary claim. The caption's first sentence states
it.

```yaml
figures:
  - id: fig1
    claim: "Prior methods fail under X; our mechanism removes the failure."
    type: diagnosis
    place: "page 1, full width"
    status: draw-now
    panels: ["prior failure", "our mechanism", "headline result"]
    materials: ["real prior output", "mechanism spec", "run_017 metric"]
    caption_takeaway: "..."
    source: "runs/run_017/metrics.json"
```

Check:

```bash
python3 scripts/check_figure_spec.py check \
  --spec docs/figure/spec.yaml \
  --root . \
  --output logs/figure_gate.json
```

## 3. Figure Types

| Type | Job |
| --- | --- |
| `figure1` | The paper's visual thesis; use `diagnosis`, `contrast`, `showcase`, `concept`, `plot`, or `system` |
| `method-overview` | Mechanism and data flow; boxes match method subsections and equations |
| `results` | Primary comparison, with shared axes and uncertainty |
| `qualitative` | Comparable examples, same crop and rendering for every method |
| `plot` | Scaling, efficiency, sensitivity, or a measured relationship |
| `concept` | A mechanism or phenomenon that has to be understood before details |
| `diagnosis` | Prior failure and the cause, followed by the proposed fix |
| `showcase` | Capability or output gallery |
| `system` | Task, data, model, and outputs |
| `resource` | Dataset scale and diversity |
| `ablation` | A mechanism-removal result |
| `teaser` | A standalone visual thesis, motivating contrast, or capability gap |

Every final plan has one `figure1`/`teaser`/`diagnosis` visual thesis, one
`method-overview`, and at least one `results`/`plot`/`ablation` figure. Include
uncertainty on comparative result figures and identify the dataset, split, and
metric direction in the caption.

## 4. Figure 1 by Contribution

- failure/diagnosis: prior failure → cause → our fix → result;
- cost/efficiency: old mechanism next to ours with the cost written on it;
- capability gap: real inputs and outputs that show the new capability;
- insight: the pipeline or assumption that disappears;
- scaling/analysis: the headline curve or measured phenomenon;
- resource: a gallery plus one scale number;
- theory/mechanism: a concept panel, then evidence.

Figure 1 must be understandable without the paper. Name the method on the panel
and use one visual contrast.

## 5. Method Overview

- data flows left to right or top to bottom;
- real inputs/outputs appear when available;
- module names and symbols match equations and text;
- reused/frozen parts are grey; the new mechanism gets the accent;
- show the delta rather than drawing a generic pipeline;
- no unlabeled arrows.
- identify every new mechanism with the same symbol used in the Method; explain
  how the displayed computation is tested in Experiments.

## 6. Result Figures

- same methods, order, colors, crops, axes, and metric definitions across
  comparisons;
- ours is visually distinct but not manipulated;
- include uncertainty when available;
- declare the intended single-column or full-width layout and keep the final
  LaTeX float consistent with it;
- do not draw a curve or result map without saved values;
- result figures without data remain `placeholder` with a caption plan.

## 7. Color and Typography

- one color per entity or role across all figures;
- use grey for context and one saturated accent for the proposed mechanism or
  the main result;
- keep text horizontal, at print-legible size;
- use vector output (PDF/SVG) for diagrams and plots;
- labels name objects, not explanations; put explanation in the caption.

## 8. 3D and External Renderers

Use 3D only when geometry is the claim or the hero object needs spatial form.
Keep logic, algorithms, and plots flat.

For a complex schematic, an optional vector or 3D renderer can follow the same
planning process:

```text
brief → spec/facts → concept → draw → gate → faithfulness check
```

Do not make any external rendering stack a hard dependency of this ACL skill.
If one is available, use it for complex schematics; otherwise emit SVG/PDF from
the local plotting or figure tool, or leave a precise placeholder.

## 9. Placeholder Contract

A placeholder is not a blank promise. It must include:

- exact figure size and placement;
- planned panels;
- the claim and caption takeaway;
- material needed;
- the run ID or data source expected.

Never invent result images, curves, bars, or numbers to fill a placeholder.

## 10. Final Figure Gate

- every main claim has a table or figure;
- every figure has one claim and a caption takeaway;
- figure and table numbers use the same run;
- method labels match the paper;
- colors and symbols are consistent;
- result figures have real data;
- placeholders are listed in `report.md`;
- every final figure has an `artifact` path, a visual-audit record, and a rendered
  PDF inspection; labels cannot overlap, be clipped, or require zooming;
- `check_figure_spec.py` has no `BLOCKED`.


## Rendering and statistical ownership

Use [acl-paper-figures](../../acl-paper-figures/SKILL.md) for all concept, measured and qualitative rendering. This contract owns claim-to-figure evidence checks; the specialist owns visual style, numeric plotting, provenance receipts and print-size review. Do not duplicate plotting rules here.
