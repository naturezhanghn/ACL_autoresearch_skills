# Reference Style and Figure Rules

## Source and Scope

The bundled teaser and framework references define a visual language: a
multi-condition teaser and a staged comparison framework. They are style
references only, not the experiments, method, or data of the current paper.
Permanent references live in `assets/style/` relative to this skill. Do not
copy their example content, model names, claims, or conclusions.

## Shared Visual Language

- Pure white background, generous whitespace, a regular grid, aligned module edges and text baselines. No 3D, heavy shadows, textured background, or decorative gradients.
- Dark navy titles (approximately `#244C60`), near-black body text, thin blue separators. Clean, rounded handwritten-feel lettering that stays stable and readable; equations use standard mathematical symbols. The style's personality comes from type and light icons, not cartoon versions of scientific facts.
- A small low-saturation palette carries fixed meaning: pale blue `#CDE5F7`, peach `#FCE2D4`, lavender `#E6DBEC`, green `#DCEDE5`, light gray `#E6E8EC`. Colors stay consistent across teaser, framework, and body terminology. Red/green only support verified contrasts and always pair with text or shape, never color alone.
- Rounded cards, thin navy/black outlines, consistent arrow width. Short labels inside modules; explanations in the caption; symbols match the body. At final width, labels should be 9-11 pt and never below 8 pt. Estimate raster size at print scale and inspect the actual image; do not claim a vector-font audit without one.
- Check the final ACL A4 width: about 3.0 in for a single column and 6.3 in for a full-width float. Looking clear on a large canvas does not prove readability after scaling. A single-column framework needs fewer words; use a full-width layout when required and reflow the body.

## Teaser: Problem and Insight First

Reference traits: a thematic headline with a thin rule; strict alignment of comparison rows and condition columns; equal-size examples; whitespace between evidence groups; prompts/inputs below their groups; one concise takeaway at the visual focus.

Rules:

1. One teaser makes one visual argument: what the problem is, why it matters, and what the paper observes, without requiring the full text. Teaser shows phenomenon/motivation/contrast; framework explains the computation.
2. Prefer 2-3 comparison panels or a matrix with explicit axes. NLP papers can use real input snippets, candidate answers, labels, rules, predictions, or clearly marked toy examples; do not force an image or media layout onto a text task.
3. When comparing methods or conditions, align inputs, examples, layout, and denominators and state the changed factor. Do not select favorable cases to imply a general win. Never draw an advantage arrow for an unknown result.
4. Map real results to saved records. Conceptual numbers must be hand-checkable and labeled "illustrative, not empirical results." Never generate fake model-output screenshots, confidence intervals, or performance curves.
5. A wide banner around 2.5:1-3.5:1 is common; let content and readability determine the ratio. Do not mechanically copy the reference layout. Cite the teaser in the introduction.

## Framework: Real Method Difference and Information Flow

Reference traits: shared stages on top, left/right comparison below; titled rounded blocks; blue/peach for distinct roles; short labels with standard equations; solid and dashed flows separated by meaning; a consistent marker for frozen versus trained states; one-sentence takeaway at the bottom.

Rules:

1. Use the shared-then-compare structure only when the method truly has common stages and a comparison branch. Otherwise keep the visual language and draw the real serial, parallel, or graph structure faithfully.
2. Show a clear flow from input to processing modules to output/scoring. Display the key shared variable, control condition, or new mechanism; do not turn every paper into "data -> LLM -> result."
3. Separate model input, training labels, evaluation reference, saved predictions, and final statistics. Evaluation gold never enters the inference path; training/test streams are not mixed; model predictions do not flow into a boundary optimizer that depends only on reference labels.
4. Show loss, gradients, and frozen/trainable markers only for real optimization. If the paper is an evaluation protocol, do not borrow frozen/trained markers, backpropagation, or a new neural module. Dashed arrows need an applicable legend and must not invent a mechanism.
5. Keep shared parts in a comparison and highlight the connection, constraint, or variable that actually changes. Do not presume the new method wins. If there is only one evaluation pipeline, draw its dependencies clearly.
6. Prefer 3-6 main modules and split stages when necessary. Use a few icons that directly denote objects (document, candidate, label); avoid unrelated people or decoration. Cite the framework in the method.

## Per-Figure Acceptance

- Content: labels, spelling, math, direction, branch count, conditions, sources, roles, numbers, and caption agree.
- Reading: white background, adequate whitespace, semantic color, consistent shapes, short labels, readable at final column width; no crossing arrows, clipping, wrong connections, or pseudo-text.
- Evidence: every real example/value has a path; toy examples are marked; color, visual area, and order do not exaggerate an effect.
- Paper: for a complete-paper deliverable, both teaser and framework appear in the body with citations; an appendix figure cannot replace the main teaser; the compiled body at the selected page target has no overflow or undefined references; the claim does not expand because of the drawing.

## Prompt Skeleton

"Use the attached visual language to redesign the [teaser/framework] for [paper]. White background, dark navy title, rounded readable handwritten-feel labels, thin outlines, low-saturation blue/peach/lavender/green, regular panels, and clear arrows. The attachment is a style reference only; do not retain its example content, model names, or conclusions. Final print width [ ]; minimum text [ ]. Exact content: [modules/verbatim labels/relations/sources]. Forbidden: [specific misleading implication]. This is [an explanatory figure/a real-data example] and must not invent results."
