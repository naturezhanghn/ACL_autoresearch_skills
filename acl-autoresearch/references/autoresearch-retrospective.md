# Autoresearch Failure Catalogue and Recovery Gates

Use this reference when auditing an existing autoresearch run, recovering a
stalled idea, comparing several candidates, or designing the next run after an
audit. It is a field guide, not a topic template.

The recurring lesson is simple: an autoresearch system fails when it treats a
generated PDF as proof of a paper, a search metric as proof of a claim, an
invariant gold generator as a method, or a session token total as comparable
model cost.

## 1. What works

### Gate order before compute

```text
problem and claim
-> closest-work subtraction
-> data/license/split/leakage
-> metric gold and baseline
-> real pilot
-> full experiment
-> result-driven paper
-> citation and PDF audit
-> independent review
-> ARR readiness
```

A fluent draft cannot be allowed to select the evidence after the fact.

### Paired, programmatic reference data

Paired variants with deterministic construction are the most defensible assets:
counterfactual cases, missing-evidence variants, multiple-choice distractors,
cross-lingual prompts, and controlled perturbations. Keep each variant with its
base unit and report the construction path. Do not call the generator a model
contribution.

### Strong sanity baselines

Useful baselines are often boring: first option, train-source prior, lexical
retrieval, majority vote, no-context prompting, and an evidence-matched control.
They expose gains caused by class imbalance, candidate ordering, or availability.

### Retained negative results

State the estimate and its uncertainty for the planned comparison. A null result can delimit an effect or leave its direction unresolved. Explain which decision changes under that evidence and preserve component scores when reporting a composite.

### Exact accounting and independent review

Save provider usage, wall-clock timing, GPU telemetry, run IDs, code/data/figure
archives, citation audits, mock reviews, and a final validation file. A reader
must be able to recompute the headline numbers from saved JSONL/CSV.

## 2. Failure catalogue

### F1. Gold-generator circularity presented as a method

Symptoms: a parser, executor, or top-1 retriever reports a near-ceiling score;
the same code produced the gold or exposes the answer; the paper compares that
component with an LLM as if both were methods.

Repair: label the component `upper_bound` or `reference`; add a deployable
baseline with the same information; add a mechanism-removal or matched-budget
comparison; if no non-circular baseline exists, delete the headline claim.

### F2. Leakage hidden inside the data constructor

Symptoms: the current item appears in its own candidate set; answer aliases or
source names appear in a "blind" input; test variants share a family, chapter,
or template; one candidate is always present or always in a fixed position.

Repair: define the split unit first; exclude the query item from its own
candidate pool; mask gold phrases and direct aliases; keep every paired variant
in the same split; add a validation assertion for each leak type.

### F3. Unequal candidate or information budgets

Symptoms: top-1 retrieval is compared with many-choice prompting; RAG removes
candidates and the paper attributes the gain to the model; the method receives
extra rule text or retries.

Repair: freeze candidate count, ordering, prompt information, and compute;
report a matched-information baseline; mark any candidate-count ablation.

### F4. Base-rate and source-prior inflation

Symptoms: one class dominates; a constant majority prediction beats the model;
raw accuracy changes rank while balanced accuracy and macro-F1 do not.

Repair: report macro-F1, balanced accuracy, per-class recall, and a prior-only
baseline; use a pre-defined balanced subset only with a clear scope statement.

### F5. Data, split, and count drift

Symptoms: abstract, table, contribution list, Limitations, and dataset card use
different counts; a new build changes `splits.json` but not the PDF macros; a
pilot or balanced slice is named as the test.

Repair: compute all counts from the final JSONL/CSV; generate result macros and
tables from the same run; run a cross-file assertion before compiling.

### F6. Truncation and parse failure treated as model error

Symptoms: a baseline hits the token limit; generation returns prose before the
requested format; the method and baseline use different parsers or budgets.

Repair: use a token ceiling from a real pilot; report parse, empty, and
truncation rates; use the same parser and retry budget for all conditions; run a
no-truncation check on the complete test.

### F7. Surface-pattern distortions treated as natural language

Symptoms: negative examples are obvious templates; a template matcher reaches
high F1; the paper calls them natural strawmen.

Repair: call them controlled distortions; add language-matched templates and
multiple construction mechanisms; report a template-aware upper bound; narrow
the claim to controlled fidelity.

### F8. Citation metadata without claim support

Symptoms: a well-formed BibTeX entry is cited for a claim it does not make; the
bibliography is complete but the citation audit is absent; a secondary
description is cited instead of the primary record.

Repair: audit authors, title, venue, year, pages, DOI/URL, and claim context;
record a support note and source passage; remove unsupported citations rather
than repair them with invention.

### F9. Source license and redistribution conflict

Symptoms: the data card says "no standard license" while the artifact
redistributes the full source; "public domain" is applied to a modern
digitization or presentation layer.

Repair: distinguish underlying text, edition, digitization, and repository
license; ship a pinned fetch script and hashes; release only derived records
when redistribution is unclear; rerun the anonymity and artifact scan.

### F10. Statistics and cost-definition drift

Symptoms: one model reports session-cumulative tokens, another only totals, and
another none; cached input is presented as unique work; elapsed time is zero.

Repair: name the accounting basis; record provider, model, price snapshot, and
time zone; mark missing usage `null`/`blocked`; never compare incompatible
scopes.

### F11. False completion states

Symptoms: `initialized`, `running`, `pilot`, `draft`, and `complete` are used
interchangeably; a short pilot is counted as a long paper; a broken PDF is
counted; self-review is presented as independent review.

Repair: use a state machine; only a readable PDF plus source, data, review,
artifact, and stats can reach `evidence_done`; keep accepted evidence distinct
from an ARR readiness verdict.

### F12. Anonymous package leakage

Symptoms: absolute local paths, usernames, API endpoints, or keys appear in
scripts or logs; a figure or data archive contains a private path; the paper
source includes a self-identifying repository link.

Repair: build archives from an explicit allow-list; sanitize logs and README
paths; scan zip members for absolute paths, usernames, keys, and private
directories; keep secrets in runtime environment only.

### F13. Image-generation or visual shortcut

Symptoms: an image API fails and the pipeline silently invents a "generated"
figure; the fallback has labels or arrows inconsistent with the Method; a
generated visual is treated as evidence.

Repair: record the API failure and fallback separately; use a deterministic
vector fallback tied to the actual method; verify labels, arrows, entities, and
numbers; never let a schematic carry a result claim.

### F14. GPU coordination mistakes

Symptoms: workers share a GPU by accident; a yielding process is killed; a fixed
occupant is treated as yielding; utilization is low without diagnosis.

Repair: inspect process ownership and memory first; use `gpu_plan.py` with the
correct neighbor policy; launch one planned worker per visible device; save
telemetry; reduce only our allocation after OOM; never terminate a neighbor.

### F15. Novelty mirage treated as research value

Symptoms: an idea wins an internal novelty comparison but has no executable
data route, baseline, or falsification test; reviewers reward persuasive
framing while the closest paper is still unread.

Repair: separate novelty, feasibility, testability, and expected evidence gain;
require primary-paper evidence and a concrete first experiment; record a
`silence` decision when the candidate cannot change a research judgment.

### F16. Implementation lottery presented as a stable ranking

Symptoms: two reasonable implementations reverse the apparent winner; one seed
or engineering choice becomes the contribution.

Repair: report seed and implementation sensitivity when it changes the decision;
freeze a comparison protocol before branching; keep failed implementations in
research state.

### F17. Oracle gaming or evaluator capture

Symptoms: the producing agent can influence prompts, labels, or the review
process; a repeated mock-review loop optimizes the reviewer rather than the
evidence; an automated judge is treated as an independent oracle.

Repair: keep confirmation data and acceptance metrics outside the producing
loop; record oracle independence and failure modes; add an external or
deterministic check for every headline claim.

### F18. Pipeline completion fallacy

Symptoms: a readable PDF is treated as scientific progress; the agent finishes
the pipeline without answering the stated question; more experiments are added
to look productive.

Repair: tie every experiment to a decision-if-supported and decision-if-refuted;
track supported and refuted claims, not only artifact counts; permit and record
`silence` and `abort`.

### F19. Missing research state and resource blindness

Symptoms: a new session cannot tell which branches failed or why; duplicate
experiments run because prior decisions lived only in chat; GPU cost is tracked
without the decision value of the computation.

Repair: maintain `logs/research_state.json`; record closest work, expected gain,
actual cost, evidence, and belief updates; compare cost with decision value
before launching the next batch.

### F20. Pre-committed negative result

Symptoms: the idea invents a proxy task that no community decision depends on;
the review records a negative-result framing before any experiment runs; the
result is near chance but novelty and artifact checks pass.

Repair: enforce the worthiness gate in `idea-and-data-gate.md`; forbid
pre-committing to a negative framing before evidence; record `silence` when
neither outcome changes a research decision.

## 3. Audit snapshot contract

Do not write an audit report until a machine-readable snapshot exists. The
snapshot must contain, for each idea:

```text
idea_dir
paper/main.pdf hash and pdfinfo/pdftotext status
body page count and References/Limitations locations
section word counts
tables/final and figures/final counts
stats JSON path, status, accounting basis
reviews: citation audit, mock reviews, compliance, blockers
artifact archive names and scan status
source manifest and license/redistribution status
```

Classify each unit as `PASS`, `REVISE`, `BLOCK`, or `NOT_VERIFIED`. Only `PASS`
may enter a cross-paper comparison. `evidence_done` is a research-artifact
state, not ARR submission completion.

## 4. Practical repair order

When several failures coexist, repair in this order:

1. unreadable or missing PDF/source;
2. data leakage, split drift, or source-license conflict;
3. oracle, shortcut, or unequal-information baseline;
4. count, metric, and citation drift;
5. page, Limitations, and anonymity format;
6. reviewer-risk closure;
7. only then statistics and cost presentation.

Do not spend a GPU hour on a new method while any of items 1-3 is unresolved.

## 5. Large-harness guards

- Silent stage skipping: `stage_gate.py` requires an artifact and accepted
  evidence for every non-skipped phase.
- Self-acquittal: `run_state.py` distinguishes `done` from `accepted`.
- Contaminated ground truth: `experiment_integrity.py` rejects model outputs and
  unlabeled proxies as dataset GT.
- Provider drift: `provider_probe.py` validates capabilities and fails closed.
- Runaway cost: `budget_guard.py` enforces token, money, GPU-hour, and
  reviewer-call limits.
- Long-run stalls: `run_state.py heartbeat` and `watchdog.py` detect staleness;
  the watchdog never judges quality.
- Routing pollution: keep one owning ACL workflow with local scripts and
  references rather than splitting every stage into a separately discoverable
  skill.
- Defensive prose leakage: keep integrity warnings in logs and apply
  `prose-quality.md` only to the final manuscript voice.

## 6. Boundary

This catalogue improves execution and evidence discipline. It does not prove
that an idea is novel, that a result generalizes, or that a paper will be
accepted. The live literature, the saved evidence, and independent review remain
decisive.
