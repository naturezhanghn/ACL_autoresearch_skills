---
name: acl-paper-refinement
description: "Refine an existing ACL/ARR paper into an exactly-8-page long-paper manuscript by verifying reviewer claims against artifacts, aligning experiments with claims, auditing citations and statistics, rewriting sections, regenerating figures, producing an ARR readiness verdict for the author, packaging one canonical PDF, and handling cultural-QA or selective-answering evidence. Use for ACL/ARR 论文精修, 审稿意见处理, 实验-主张对齐, 方法/结果重写, 图重做, 引用与数据核验, 投稿打包. Not for initial drafting from an idea or end-to-end experiment execution."
---

# ACL Paper Refinement

Turn an existing paper, review packet, and saved evidence into a coherent,
evidence-bounded ACL/ARR submission. This skill changes the manuscript only when
the artifact supports the change.

## Scope And Routing

Use this skill when the user already has a paper, reviews, or experiment
artifacts and asks to revise, audit, tighten, or package them.

- Use `acl-autoresearch` when the task starts from an idea or requires the full
  research loop, experiments, and manuscript delivery.
- Use `acl-paper-writing` for initial drafting or a prose-only rewrite without a
  review packet.
- Use `acl-data-collection` when the missing evidence is a bounded dataset
  collection task.

## Non-Negotiables

1. Never fabricate numbers, significance, baselines, citations, human studies,
   or reviewer agreement.
2. Verify each reviewer claim against the current artifact before adopting it.
3. Separate method superiority from a protocol, measurement, or release-set
   contribution.
4. Enforce the page target exactly: an ACL long paper has 8 pages of main content
   before References (4 for a short paper). References and appendices are
   excluded. A 6- or 7-page body is under-developed; a 9-page body is over
   budget. At the limit, replace text instead of adding text.
5. Deliver one canonical PDF with a recorded SHA and retain a recoverable copy
   of the prior verified build.

## Inputs

Resolve, or discover from the project, the following:

```text
PAPER_ROOT          LaTeX project and current PDF
REVIEW_PACKET       reviews, meta-review, or user-supplied concerns
RESULTS_ROOT        saved JSON/CSV/JSONL, tables, figures, and run ledgers
CLAIM_MAP           claim -> evidence -> paper location map, when available
VENUE_RULES         current ACL/ARR template, page, anonymity, and checklist rules
DELIVERABLE_PATH    one canonical final PDF
```

If a required evidence file is missing, mark the dependent claim `blocked` or
narrow it. Do not infer a value from prose, an old figure, or a reviewer's
summary.

## Workflow

### 0. Freeze The Build

- Record PDF SHA-256, page count, body/references/appendix boundaries, the
  exact body-page delta from the 8-page long-paper target (4 for short), section
  word counts, and current gate verdicts.
- Preserve the current PDF, source archive, tables, and figures in a recoverable
  backup before editing.
- Record which files and claims will change.

### 1. Triage The Reviews

Classify each substantive concern as exactly one of:

| Class | Evidence test | Action |
|---|---|---|
| Confirmed defect | Reproducible mismatch in the artifact | Fix now and rerun the affected metric |
| Real limitation | True, but needs new data/API/GPU/human work | Scope it or schedule a decisive run |
| Misreading | The artifact already answers it | Rebut with an exact file, count, or definition |
| Framing issue | Evidence supports a narrower claim | Rewrite the claim, not the result |

Map concerns to the reviewer's stated score-change condition. Resolve decisive
flaws before polishing prose. Read
[references/review-triage.md](references/review-triage.md).

### 2. Align Experiments With Claims

For every experiment answer:

1. Does it test the claimed mechanism or only a correlate?
2. Is the comparison paired, dev-frozen, and evaluated on the same items?
3. Can it be recomputed offline from saved ledgers?
4. Does it affect the headline or only a secondary interpretation?

Use P0/P1/P2 staging, verify a known published metric before trusting a new
baseline, and record adopt/scope/reject/blocked decisions. Read
[references/experiment-alignment.md](references/experiment-alignment.md).

### 3. Select The Domain Lens

Load a domain contract only when it matches the paper:

- Cultural QA, multilingual/cross-lingual benchmarks, retrieval coverage,
  human-answer clusters, or inherited annotation layers:
  [references/domains/cultural-qa.md](references/domains/cultural-qa.md).
- Selective answering, release policies, calibration, learned selectors, or
  train-only data flywheels:
  [references/domains/selective-answering.md](references/domains/selective-answering.md).
- A worked end-to-end revision example:
  [references/cases/findecouple.md](references/cases/findecouple.md).

Keep full-pool, subgroup, and retriever-shift denominators separate. A domain
lens narrows the claim; it does not add evidence.

### 4. Rewrite Section By Section

Use this order: Abstract, Introduction, Method, Experiments/Results,
Conclusion, Limitations, Appendix cross-references.

- One primary contribution.
- Every headline number has a scope, comparison, and evidence location.
- Keep the strongest supported claim; remove defensive pacing and unsupported
  generality.
- Replace redundant sentences when near the page limit.
- Keep terminology, symbols, and claimed mechanisms identical across sections.

Read [references/rewrite-playbook.md](references/rewrite-playbook.md).

### 5. Regenerate Figures

Route rendering to `acl-paper-figures` with the review finding, revised method or data, and final slot width. For a full-paper redraw include both teaser and framework.

- Concept figures preserve the established visual language and use a reference
  image.
- Result figures use a reproducible vector workflow and values read from the
  final metrics artifacts.
- Captions state the comparison set, sample size, uncertainty unit, and whether
  a point is deployable or diagnostic.
- Verify labels with OCR or visual inspection when available. Keep candidates
  separable and never silently replace the last verified figure.

Read [references/figures.md](references/figures.md).

### 6. Run The Gates

Run the project's own checks first, then verify at least:

1. claim map and evidence ledger consistency;
2. citation metadata and claim-to-source support;
3. appendix sections mapped to body claims;
4. math or derivation checks against implementation;
5. table, figure, and prose numbers against the same result files;
6. page, word, anonymity, Limitations, checklist, and AI-disclosure rules;
7. undefined references, missing assets, and overfull boxes;
8. ARR readiness check: exactly 8 body pages, substantive last body page,
   `reviews/arr_compliance.md`, `reviews/responsible_nlp_checklist.md`,
   citation audit, service-contributor plan, `logs/arr_readiness.json`, and
   `reviews/arr_readiness.md`;
9. final PDF readability, page boundaries, SHA, and exact deliverable count.

Use [references/gates-and-packaging.md](references/gates-and-packaging.md) and
[references/evidence-ledger.md](references/evidence-ledger.md). The lightweight
smoke script is optional:

```bash
python3 scripts/check_culture_qa_smoke.py --paper-dir <paper-dir>
```

It is a router, not a substitute for project-specific gates.

The final page/ARR readiness check is read-only and fail-closed:

```bash
python3 <acl-autoresearch>/scripts/check_arr_readiness.py \
  --root . --paper-type long
```

When the companion is installed as a sibling, run
`../acl-autoresearch/scripts/check_arr_readiness.py`. It returns
`READY_FOR_ARR_SUBMISSION` or `NEEDS_REVISION`, and never submits the paper.

### 7. Package One Deliverable

- Rebuild source and table archives from current files only.
- Copy the canonical PDF to the explicit deliverable path.
- Move duplicate build PDFs to a recoverable backup.
- Do not upload or submit to OpenReview/ARR; return the readiness report to the
  author for the submission decision.
- Update the validation ledger with SHA, page count, word counts, gate verdicts,
  adopted/scoped/rejected concerns, ARR readiness verdict, and blocked items.

### 8. Optional Review-Score Evolution

When the user explicitly requests an autonomous or time-boxed review loop, read
[references/review-score-evolution.md](references/review-score-evolution.md).
Change a score only after new admissible evidence, a corrected measurement, or a
narrowed claim. Label role-play scores honestly and stop when the budget expires
or the target is reached without unresolved P0 issues.

## Output Contract

Return the revised files and canonical PDF first. Then report:

- what changed and which evidence supports it;
- reviewer concerns adopted, scoped, rejected, or blocked;
- experiments computed offline versus newly run;
- figure and caption changes;
- gate verdicts including the ARR readiness verdict, page count, and final SHA;
- unresolved human, quota, endpoint, or artifact work.

## Reference Map

Core workflow:

- `references/review-triage.md`: convert reviews into testable, artifact-backed
  actions.
- `references/experiment-alignment.md`: P0/P1/P2 staging, fidelity checks, and
  claim-impact decisions.
- `references/rewrite-playbook.md`: section-level claim calibration and page
  budget tactics.
- `references/figures.md`: concept/data figure generation and verification.
- `references/gates-and-packaging.md`: build, gate, and single-PDF packaging.
- `references/arr-readiness-gate.md`: exact 8-page, ARR checklist, disclosure,
  anonymity, and package gate.
- `references/evidence-ledger.md`: claim-to-evidence provenance.
- `references/review-score-evolution.md`: evidence-gated score loop.

Domain modules:

- `references/domains/cultural-qa.md`: coverage, inherited annotations, matched
  comparisons, and release-policy boundaries.
- `references/domains/selective-answering.md`: calibration, learned-selector and
  LoRA promotion gates, and train-only data iteration.

Case material:

- `references/cases/findecouple.md`: a worked ACL revision from review triage to
  a single deliverable.

## Scripts

- `scripts/check_single_pdf.py`: report PDF count, pages, section boundaries, and
  SHA.
- `scripts/wrap_gptimage_figure.py`: wrap a generated concept image as a
  publication-sized PDF.
- `scripts/check_culture_qa_smoke.py`: optional cultural-QA smoke check.
