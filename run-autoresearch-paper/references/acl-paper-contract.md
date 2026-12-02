# ACL Paper and Artifact Contract

Read before drafting, figure generation, citation audit, compilation, and final review. Recheck the current official ACL/ARR call for papers before submission because limits and policies can change.

## 1. Template and Review Mode

Use the bundled official template at
`../assets/acl-style-files-master/` (relative to this reference file). Prepare the
paper directory with:

```bash
python3 scripts/setup_acl_template.py --target <idea-dir>/paper --engine latex
```

The full upstream template and its original ZIP are bundled with the skill. Use
`--engine lualatex` only when the paper needs XeLaTeX/LuaLaTeX. Do not modify the
official style files. Compile in anonymous review mode. Keep the author block,
acknowledgements, self-citations, repository links, and metadata anonymous.

The default ACL long-paper contract is:

- draft approximately 8 pages of main content; the official long-paper limit is
  up to 8 pages, excluding References and Appendix;
- unlimited references;
- required `Limitations` section after the conclusion and before references;
- optional `Ethical considerations` section after the conclusion;
- appendices after references;
- no new methods, results, or essential argumentation only in appendices.

Verify the live ACL/ARR rules before final submission.

Treat approximately 8 pages as the default composition target, not merely a
ceiling to stay below. Use the space for substantive method, data, results, and
analysis; do not pad with repetition.

## 2. Paper Structure

Use the final evidence to drive the order:

1. Abstract.
2. Introduction: problem, gap, insight, contributions.
3. Related Work: closest-work clusters and verified differences.
4. Method: exact mechanism, assumptions, inputs/outputs, inference/training.
5. Data: sources, construction, annotation, splits, leakage controls.
6. Experimental Setup: baselines, metrics, implementation, compute.
7. Results and Analysis: main results, ablations, robustness, failure analysis.
8. Discussion or Implications when supported.
9. Conclusion.
10. Limitations.
11. Ethical considerations when applicable.
12. References.
13. Appendices.

Write Related Work and Method before the full experiment section, then reverse-update Related Work after final results.

### 2.1 Long-paper section budget

Use the following to compose an approximately 8-page ACL long-paper body, with
roughly 4,500-5,000 English words after accounting for tables and figures. These
are planning ranges, not official word limits; the official page, template, and
anonymity rules always take precedence.

| Section | Approx. words | Required content |
| --- | ---: | --- |
| Abstract | 150-250 | Research context, core method, main validated result |
| Introduction | 800-1,000 | Motivation, concrete gap, proposed route, about three contributions |
| Related Work | 500-700 | Thematic clusters of recent work, especially the last two years, with essential differences |
| Method | 1,000-1,500 | Formal task definition, architecture, algorithm, equations, framework-figure references |
| Experiments | 1,000-1,500 | Dataset statistics/splits, baselines, metrics, main table, ablations, verification of the derivation/formula, teaser/result analysis |
| Conclusion | 150-200 | Summary, limitations, future work |
| References | 30-50 entries | Verified primary sources; not counted in the content page limit |
| Appendix | ≥12 pages of substantive support (target) | Full derivations, extended experiments, prompts, data/annotation detail, reproduction; after references; not counted in the content page limit |

The data description may be a subsection of Method/Experiments or a separate
section, but its content counts toward the relevant page and word budget. Keep
the main argument, essential related work, method definitions, and primary
results in the approximately 8-page body; appendices hold supplementary detail
only.

Mathematics is mandatory: the Method carries a formal task definition and at least
one load-bearing equation, and the Experiments include a saved verification of that
equation (`references/math-derivation.md` §7.1). A formula no experiment verifies
cannot carry a headline claim.

### 2.2 Section-by-section authoring rule

The eight-part structure is Abstract, Introduction, Related Work, Method,
Experiments, Conclusion, References, and Appendix. Draft one section or
subsection at a time, not the entire paper in a single response. For every unit:

1. state the question, claim, supporting artifact IDs, and scope boundary;
2. draft only that unit;
3. verify all numbers against saved results and all citations against primary sources;
4. count words and repair scope or repetition;
5. apply the prose/claim pass;
6. integrate, compile the affected pages, and update the section ledger;
7. start the next unit only after pass or a concrete blocker.

Use `references/section-by-section-authoring.md` for the full unit loop, subsection
breakdown, and integration gates, and `references/prose-quality.md` for the claim-first
and anti-defensive prose pass. A fluent one-shot manuscript violates this contract even
if it fits the page limit.

Before setting section targets, read `references/venue-patterns.md`. A main-conference
paper must make a reusable construct, task, capability, or deployment advance legible;
a Findings/resource paper must make coverage, annotation, or bounded analysis legible.
Do not give a Findings-scoped resource a main-conference generality claim, and do not
hide a main-conference contribution behind a benchmark-only narrative.

### 2.3 Appendix contract (support the body, ≥12 pages)

An ACL long paper in this pipeline ships a substantive appendix of at least 12
pages that supports the 8-page body. The appendix is supplementary: the body must
remain self-contained, and no essential argumentation lives only here.

Required appendix content (use what the paper actually needs; do not pad):

- full proofs, algebra, bounds, and counterexamples for every body derivation;
- extended experiments: extra ablations, robustness, per-slice results, seeds;
- complete hyperparameters, training/inference configuration, and compute log;
- prompt templates, annotation guidelines, and adjudication examples;
- dataset card detail: schema, filtering counts, license, leakage analysis;
- error taxonomy and qualitative cases referenced from the body;
- reproduction commands and environment.

Rules:

- every appendix section maps to a specific body section or claim;
- double-column official format, anonymized, placed after References;
- no new headline claim or essential method definition appears only here;
- 12 pages is a support target, not a padding quota: real detail, not repetition.
  This pipeline treats less than 12 pages as incomplete unless the user explicitly
  requests a different artifact contract. Record such a change before drafting.

The plan is machine-checkable: write `logs/appendix_map.json` and validate it with
`scripts/check_appendix.py` (`references/appendix-contract.md`). Every headline
claim must be supported by at least one appendix section.

## 3. Tables

Create 3-4 single-column tables unless the paper has a stricter need:

- main comparison;
- ablation;
- data/statistics or robustness table;
- error analysis or cost/efficiency table.

Requirements:

- values come from saved result files;
- no duplicate table/image values with conflicting precision;
- identical dataset and metric versions across rows;
- report means and uncertainty when repeated runs exist;
- mark unavailable values explicitly;
- captions state dataset, metric direction, and comparison conditions.

Store raw values and final LaTeX under `tables/source/` and `tables/final/`.

## 4. Result Figures

Create 2-3 single-column informative figures, such as:

- bar plot for the primary comparison;
- line plot for scaling or iteration behavior;
- radar plot only when multiple normalized dimensions are genuinely comparable;
- error plot, sensitivity curve, or failure taxonomy.

Figures must explain a relationship not already fully conveyed by a table. Do not duplicate table values without an analytical reason. Use the same run IDs as the tables.

Store plotting code and processed data under `figures/source/`, final PDFs under `figures/final/`.

## 5. Teaser and Framework Figures

When the user supplies an image-generation prompt file:

Route generation to the supplied prompt file's API when given (e.g. a `gptimage2.txt`
style instruction file), otherwise to the available `imagegen` skill. The prompt file
may contain API keys or endpoints: read them at runtime only, and never copy credentials
into the skill, logs, figures, dataset card, or any committed artifact.

1. Read the complete prompt file before invoking the image tool; keep secrets out of artifacts.
2. Read the supplied style-reference images when accessible.
3. Generate a teaser and a method framework figure.
4. Check every label, arrow, module, input, output, and relation against the Method.
5. Regenerate rather than editing pixels when semantic structure is wrong.

If image generation is unavailable, create a vector fallback with the same intended structure and record the failure and fallback in `logs/visuals.md`.

## 6. Citation Audit

Every reference must be inspected against an authoritative source. Record:

```text
key:
title:
authors:
year:
venue:
DOI/URL:
claimed fact:
source passage or page:
support: yes / partial / no
notes:
```

Requirements:

- no hallucinated citation;
- no fabricated venue, year, volume, page, or result;
- do not cite a paper for a claim it does not support;
- inspect contemporaneous work less than three months before submission;
- cite and discuss same-author concurrent submissions when required.

Store `reviews/citation_audit.csv` and a verified `paper/refs.bib`.

The discovery audit covers direct competitors, shared-task/dataset precedents,
method/evaluation alternatives, and at least one backward/forward citation search
from each closest paper. Use ACL Anthology, OpenReview, Semantic Scholar or
Crossref plus an additional source where available. Record query, search date,
source, and selected/excluded decision. Bibliographic existence alone is not
support: each row needs a primary-source location supporting its actual claim.

## 7. Anonymity and Artifacts

- Do not include names, affiliations, personal repository names, or acknowledgements in review mode.
- Provide code and data as one anonymized `.zip/.tgz` each, or an anonymized repository.
- Do not use Google Drive, Dropbox, or other tracking links as submission attachments.
- Include README, environment, seeds, hardware, data license, and reproduction commands.
- Do not submit private or unlicensed data.

## 8. Final Gate

Pass all checks before declaring completion:

- PDF builds from source;
- main content within page limit;
- required Limitations present;
- references compile and are complete;
- anonymization checked;
- tables/figures match source results;
- all headline claims trace to evidence;
- mock review has no unresolved top-three rejection issue;
- artifacts are present, anonymous, and reproducible.
- Responsible NLP Checklist completed and consistent with artifacts; AI assistance disclosed.
- ARR desk-reject risks cleared; see `references/arr-submission-compliance.md` and
  `reviews/arr_compliance.md` (topic area, contribution type, service-contributor plan).
- appendix ≥12 pages of substantive support after references; body self-contained.
- the section ledger records evidence, numeric, citation, word-count, and prose
  passes for every section/subsection, including the Introduction story,
  contribution list, Abstract, and Conclusion;
- the final audit verifies citation coverage, mathematical experiment evidence,
  figure types, PDF placement, and section word counts.
