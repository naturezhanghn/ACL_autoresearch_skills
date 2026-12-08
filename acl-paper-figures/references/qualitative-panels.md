# Qualitative Panels and Appendix Figures

A qualitative case includes at least `sample_id`, split, source, input, gold/reference when available, each method's prediction, error category, and selection reason. Keep the full raw output; use ellipses for display truncation. If a prompt contains private data, redact it and record the processing. All methods use the same sample, context budget, and display rules.

Choose representative successes, failures, and mechanism boundaries; do not turn selected successes into a general gain. Error categories need a definition, count denominator, and overlap rule. Human annotation records the annotator, guideline, agreement, and blinding when applicable. A generative model may arrange a concept example; it cannot replace real output or create fake evidence screenshots.

Short text can use aligned cards; long text, code, and multilingual text prefer LaTeX tables/listings or editable SVG with glyph coverage. Use a fixed column order for input/method/output and check two-column width and line breaks. Combined panels use (a)/(b) labels and shared axes, legends, and units when comparable; do not force different units onto one axis. Never crop negative cases or let color imply superiority without evidence.

The main paper keeps the primary results, ablations, and analysis needed to judge the contribution; the appendix holds extended slices, full prompts, more cases, and parameter details. Do not put the only support for the core conclusion in the appendix. Captions state the sampling method and sample IDs so the figure is traceable without exposing personal data.
