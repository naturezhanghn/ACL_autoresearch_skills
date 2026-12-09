# Workflow and evidence handoffs

The README retains five public skill names. The three execution lanes below share one working project, one set of measurements and one final manuscript. Start in the row matching the requested output.

| Lane and entry | Working inputs | Output and next decision |
|---|---|---|
| [Research](../acl-autoresearch/SKILL.md) and [data](../acl-data-collection/SKILL.md) | Question, closest work, target paper type, source permissions, independent unit | Freeze the dataset, comparison and expected falsifier. Pilot, run matched experiments, audit failures and quantify the effect. Verify the experiment matrix against saved evidence before writing. |
| [Figures](../acl-paper-figures/SKILL.md) | Method diagram specification, matched raw outcomes, independent clusters and estimand | Render teaser/framework, measured comparisons and intervals. Export the table and repeated numbers from the same summary. Record inputs, commands and digests. |
| [Writing](../acl-paper-writing/SKILL.md) and [refinement](../acl-paper-refinement/SKILL.md) | Claim map, visual outputs, citations, editable TeX and review findings | Audit the active source tree, compile one PDF, resolve review findings and rerun every affected gate. For first delivery of a long paper, review every paragraph, sentence and table against the motivation and inspect both columns on page eight. |

## A new study

Initialize the working directory following the [orchestrator](../acl-autoresearch/SKILL.md). Pin the design before the pilot. The [scientific evidence contract](../acl-autoresearch/references/scientific-scale-contract.md) describes empirical, formal and qualitative studies. A declared matrix is suitable for planning. The writing handoff reopens the evidence and verifies the saved receipt. When a comparator matches or beats the proposed method, review the mismatched cases, change the method if justified, or report the scoped negative result. Claims about downstream utility require a downstream comparison.

For an early scale review use `check_experiment_scale.py`; it reports scope
gaps as warnings and `--strict` promotes them to errors. The evidence-bound
`check_scientific_scale.py` remains the blocking handoff gate.

## Revision and delivery

For an existing manuscript, begin with the reviewer concern, locate the affected text and measured comparison, and record the closure criterion. A data problem reopens splitting. A method problem reopens the pilot and subsequent experiments. Regenerate dependent analysis, figures, macros and paragraphs. Review the revised PDF. The [review protocol](../acl-autoresearch/references/react-and-review.md) defines findings, scores and prior-round retention. Record unresolved questions and their missing evidence.

Run the [ARR check](../acl-paper-refinement/references/arr-readiness-gate.md) on the canonical PDF. It reports the target body length, section boundaries, reviewed PDF hash, technical status and outstanding author declarations. Page-only commands inspect layout. Portal declarations belong to the authors.

## Installation and optional tools

Use Python 3.10+ in the execution environment. From the collection root run
`python -m pip install -r requirements-core.txt` and
`python -B tools/validate_collection.py`. Optional packages are listed in
`requirements-optional.txt`; missing `jsonschema`, `sympy`, `pypdf`, or
`openai` must skip the corresponding check or produce a clear fallback. For
strict schema validation use `--require-schemas`. LaTeX builds need a TeX
distribution with the bundled ACL style dependencies. On Windows/WSL, run
Python, pip, tests and TeX in the same environment; use paths native to that
environment. Set PYTHONUTF8=1 when running the commands under a legacy Windows
console code page. Python modules installed in Windows are separate from those
inside WSL.

For multi-session jobs use [persistent run control](../acl-autoresearch/references/run-control.md). For bounded model search use the [fixed-budget loop](../acl-autoresearch/references/program-driven-research.md). A self-contained drafting or plotting request can start at its specialist entry point.
