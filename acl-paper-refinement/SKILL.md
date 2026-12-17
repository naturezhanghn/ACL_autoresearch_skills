---
name: acl-paper-refinement
description: "Revise an existing ACL/ARR manuscript against its evidence by verifying reviewer claims against artifacts, aligning experiments with claims, auditing citations and statistics, rewriting sections, regenerating figures, producing an ARR readiness verdict for the author, and packaging one canonical PDF. Use for ACL/ARR paper revision, review triage, experiment-claim alignment, method and results rewriting, figure regeneration, citation and data checks, and submission packaging. Not for initial drafting from an idea or end-to-end experiment execution."
---

# ACL Paper Refinement

Turn an existing paper, review packet, and saved evidence into a coherent,
evidence-bounded ACL/ARR submission. This skill changes the manuscript only when
the artifact supports the change.

## Start with the disputed evidence

1. Preserve the submitted PDF and its hash. Follow the working main TeX file, included sections, figure paths and active bibliography. Keep a compact ledger of reviewer concern, affected claim, current evidence, decision, action and closure check.
2. Verify reviewer assertions against the primary paper, table, split, evaluator and raw outputs. Record the exact page or passage supporting each citation. A matching BibTeX key or plausible title cannot establish support. If the review is mistaken, point to the evidence and clarify the confusing sentence.
3. Reopen the earliest affected step. Rebuild contaminated splits by parent before rerunning all affected methods. Re-run unfair baselines under matched compute, information and selection budgets. After test feedback, seek fresh confirmation or label the analysis exploratory. If new evidence is unavailable, narrow the claim and identify what remains unresolved.
4. If numbers disagree, first recompute them from the frozen source. Regenerate the table, figure, numerical macros and captions together. Update the results, abstract, introduction, discussion and conclusion. Rebuild with the existing command and inspect the actual PDF for stale values, units, undefined references, anonymity and layout.
5. A changed PDF invalidates earlier approvals. Collect fresh independent reviews on the new hash and verify closure against the ledger. Repeated or copied reports do not establish independence. Distinguish technical readiness, author declarations and submission. Never submit or upload on the strength of an internal score.

When reproducing a selection result, inspect an actual resample for every candidate. A common seed alone can still generate different draws. Retain the original result, replay with shared parent multiplicities and record whether the final policy, predictions or only a stability estimate changed. If calibration may explain an effect, separate comparisons at the same cutoff from independently refitted operating points. Report the changes to correct and incorrect releases separately.

For tables of feasible ranges, try to reproduce the claimed joint conclusion with one shared assignment. If rowwise extrema conflict, give the strongest attainable result and an example. For a parser repair, keep strict outcomes visible, require a complete one-to-one mapping, and separate a retrospective recovery from new data collected under a clarified instruction.

For an abstention baseline, remove access to the test files and replay threshold fitting. Trace the target rate itself. Then perturb the held-out release count and verify that only the count-matched diagnostic changes. The companion research skill provides a [two-stage coverage check](../acl-autoresearch/references/coverage-match.md). Recompute tables, thresholds and plotted values if the original target used test information.

For an existing manuscript with archived results, [trace selected numbers to PDF passages](references/revision-numbers.md). Select fields by the evaluation logic before checking rounded values. Keep any original study checks in force.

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
4. At full delivery, enforce the selected project page target: a long paper
   has exactly 8 pages of main content before References; a short paper has
   exactly 4. References and appendices are excluded. For a long paper, a
   6- or 7-page body is under-developed; for either paper type, a body above
   the selected target is over budget. At the limit, replace text instead of
   adding text.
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

### 0. Locate the working manuscript

Follow the project index to the main file, active sections and bibliography. Preserve the baseline PDF and use the existing build command.

- Record PDF SHA-256, page count, body/references/appendix boundaries, the
  exact body-page delta from the 8-page long-paper target (4 for short), section
  word counts, and current gate verdicts.
- Preserve the current PDF, source archive, tables, and figures in a recoverable
  backup before editing.
- Record which files and claims will change.

For a light revision, preserve the title, section order and core protocol. Edit the smallest passages that resolve checked issues. Keep exploratory analyses separate unless they change the claim. Find the active files by following the actual TeX inputs.

For BibTeX projects, run a second build from source in a fresh tree with cached `.bbl`, `.blg` and auxiliary files excluded. An empty output directory alone can still expose old inputs. Disable shell escape. Check that BibTeX produced a new bibliography and inspect both logs for missing records, undefined references and glyphs. Read the end of the final body page and the start of the next page, including ethics text. Replace the working PDF only on success.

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
2. Does the design require paired items or independent groups? Were evaluation rules fixed before examining test outcomes?
3. Can it be recomputed offline from saved ledgers?
4. Does it affect the headline or only a secondary interpretation?

Use P0/P1/P2 staging, verify a known published metric before trusting a new
baseline, and record adopt/scope/reject/blocked decisions. Read
[references/experiment-alignment.md](references/experiment-alignment.md).

For a mock-review decision, use the orchestrator’s [feedback protocol](../acl-autoresearch/references/react-and-review.md) to reopen the earliest affected stage. Return the rebuilt manuscript and closure evidence to the reviewer before the submission check.

For a disputed experiment, trace the submitted claim back to the selection ledger, frozen candidate and confirmation result. Compare the versions of the split, evaluator, budget and baseline. A reviewer-inspired change chosen after seeing test outcomes needs fresh confirmation for a new generalization claim. Otherwise describe it as a post-hoc analysis and update the affected numbers, figures and prose together.

### 3. Match the audit to the estimand

Identify the population, grouping, baseline and loss behind each disputed comparison. For selective prediction keep calibration and evaluation separate. For multilingual or repeated-item studies record subgroup denominators and any inherited labels. Use blinded judgments or exact witnesses only for claims they can evaluate.

### 4. Rewrite Section By Section

Begin with the affected evidence and the section that defines it. Propagate changes through results, captions, abstract, introduction and conclusion. Follow the active LaTeX inputs and record which claims changed.

- One primary contribution.
- Every headline number has a scope, comparison, and evidence location.
- Keep the strongest supported claim; remove defensive pacing and unsupported
  generality.
- Replace redundant sentences when near the page limit.
- Keep terminology, symbols, and claimed mechanisms identical across sections.

Read [references/rewrite-playbook.md](references/rewrite-playbook.md).

### 5. Regenerate Figures

Route rendering to `acl-paper-figures` with the review finding, revised method or data, and final slot width. For a full-paper redraw include the teaser, framework, and result figures.

- Concept figures preserve the established visual language and use a reference
  image.
- Result figures use a reproducible vector workflow and values read from the
  final metrics artifacts.
- A result caption identifies the comparison, denominator and uncertainty. A method caption explains the actual inputs, transformations and outputs.
- Verify labels with OCR or visual inspection when available. Keep candidates
  separable and never silently replace the last verified figure.

Read [references/figures.md](references/figures.md).

### 6. Run The Gates

For a scoped edit, run the existing build and the checks affected by the revision. For a final delivery, verify:

1. claim map and evidence ledger consistency;
2. citation metadata and claim-to-source support;
3. appendix sections mapped to body claims in `logs/appendix_map.json` following the [appendix contract](../acl-autoresearch/references/appendix-contract.md); the full ARR check validates this map;
4. math or derivation checks against implementation;
5. table, figure, and prose numbers against the same result files;
6. page, word, anonymity, Limitations, checklist, and AI-disclosure rules;
7. undefined references, missing assets, and overfull boxes;
8. ARR readiness check: 8 long or 4 short body pages, substantive last body page,
   `reviews/arr_compliance.md`, `reviews/responsible_nlp_checklist.md`,
   citation audit, service-contributor plan, `logs/arr_readiness.json`, and
   `reviews/arr_readiness.md`;
9. final PDF readability, page boundaries, SHA, and exact deliverable count.

Use [references/gates-and-packaging.md](references/gates-and-packaging.md) and
[references/evidence-ledger.md](references/evidence-ledger.md). The lightweight
smoke script is optional:

```bash
python3 scripts/check_paper_smoke.py --paper-dir <paper-dir> --paper-type long
```

It is a router, not a substitute for project-specific gates.

The final page/ARR readiness check is read-only and fail-closed:

```bash
python3 <acl-autoresearch>/scripts/check_arr_readiness.py \
  --root . --paper-type long
```

A new full manuscript keeps its numbered Markdown mock reviews and matching JSON decisions. The latest review must pass on the delivered PDF and close all outstanding findings across at least two rounds. The default full check includes the motivation and page-fill record for a new long paper. An existing manuscript using numbered reviews without a triage file uses `--existing-paper`. For an existing manuscript revised from supplied reviews, add `--review-triage <record>` and give the project-relative path to the completed concern, evidence, and revision record. Inspect the record against the rebuilt paper. The checker verifies the record is present and checks audited citation rows against active sources.


When the companion is installed as a sibling, run
`../acl-autoresearch/scripts/check_arr_readiness.py`. It returns
`READY_FOR_ARR_SUBMISSION`, `READY_PENDING_HUMAN_DECLARATIONS` or `NEEDS_REVISION`, and never submits the paper.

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

## Scripts

- `scripts/check_single_pdf.py --paper-type long|short`: report PDF count,
  pages, section boundaries, and SHA for the selected target.
- `scripts/wrap_gptimage_figure.py`: wrap a generated concept image as a
  publication-sized PDF.
- `scripts/check_paper_smoke.py`: optional page, placeholder, and overclaim
  smoke check.

Run `scripts/check_paper_coherence.py` on the working TeX entry point. Resolve empty sections and tables against the source measurements. Inspect reviewer warnings in context. Use the [scored-panel protocol](../acl-autoresearch/references/react-and-review.md#scored-panels) for new projects and the [ARR readiness gate](references/arr-readiness-gate.md) for the submission handoff.
