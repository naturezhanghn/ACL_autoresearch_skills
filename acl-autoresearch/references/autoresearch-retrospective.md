# Autoresearch Retrospective: Observed Successes, Failures, and Gates

Use this reference when auditing an existing autoresearch run, recovering a stalled
idea, comparing several idea folders, or designing the next run after a portfolio
retrospective. It is a field guide, not a topic template. The examples are evidence
from the five-paper local portfolio; do not transfer a paper-specific claim to a new
domain.

## Source Reports Read

The following local reports were read for this reference:

- `auto_report_gpt.docx`: cross-model audit of generated ACL papers, idea reviews,
  token/time accounting, and audit-boundary recommendations.
- `auto_report_qwen.docx`: per-paper simulated ACL reviews, idea reviews, token/cost
  comparison, and skill-improvement proposals.
- `auto_report.docx`: the longest audit of 25 ideas and 13 readable PDFs, including
  completion-status definitions, oracle/shortcut analysis, artifact audits, and
  P0/P1/P2 gate recommendations.

Their consistent conclusion is more important than their score differences: an
autoresearch system fails when it treats a generated PDF as proof of a paper, a
search metric as proof of a claim, an invariant gold generator as a method, or a
session token total as comparable model cost.

## What Worked

### 1. Gate order: idea/data before compute

The strongest runs used a fixed order:

```text
problem and claim
→ closest-work subtraction
→ data/license/split/leakage
→ metric gold and baseline
→ real pilot
→ full experiment
→ result-driven paper
→ citation and PDF audit
→ independent review
```

This prevented a fluent paper draft from selecting the evidence after the fact.

### 2. Paired, programmatic gold

Paired variants with deterministic construction were the most defensible assets:
counterfactual cases, missing-evidence variants, multiple-choice distractors,
cross-lingual prompts, attribution swaps, and formula/source candidates. The
success came from keeping each variant with its base unit and reporting the
construction path, not from calling the generator a model contribution.

### 3. A strong sanity baseline beside the method

The useful baselines were often boring: first option, train-source prior, lexical
retrieval, majority vote, no-context direct prompting, and an evidence-matched
control. These baselines exposed when an apparent gain was caused by class
imbalance, candidate ordering, candidate availability, or output parsing.

### 4. Negative results retained in the paper

Several runs produced either a null result or a weak model result. The better
papers kept the null result and narrowed the claim to a diagnostic or benchmark.
This is publishable only when the null overturns a citable, widely-held belief or
invalidates a deployed practice, and the data, metric, and failure analysis are
real. A null on a self-invented proxy task that no community decision depends on
is not a contribution (F20; worthiness gate in
`references/idea-and-data-gate.md` §3.1). Hiding the null result behind a composite
score would have made the evidence untrustworthy.

### 5. Exact usage and reproducible artifact accounting

The most complete runs stored provider usage or a usage-aware wrapper, local model
usage, wall-clock timing, GPU telemetry, run IDs, code/data/figure/table archives,
citation audits, mock reviews, and a final validation file. A reader can recompute
the headline numbers from saved JSONL/CSV rather than trusting prose.

### 6. Independent review before calling a paper ready

The strongest review loops anchored each finding to a table, section, figure, or
artifact and closed the top rejection risks with a real edit or rerun. A second
mock-review round after the fix caught count drift, page-limit errors, and
claim/evidence misalignment.

## Failure Catalogue

### F1. Gold-generator circularity presented as a method

Symptoms:

- an executor, graph builder, parser, or top-1 retriever reports 100% or a near-ceiling
  score;
- the same code produced the gold or directly exposes the answer;
- the paper compares that component to an LLM as if both were methods.

Repair:

1. label the component `upper_bound` or `reference`, not a learned method;
2. add a deployable baseline with the same information and output schema;
3. add a mechanism-removal or matched-budget comparison;
4. if no non-circular baseline exists, delete the headline claim and keep the
   component as an implementation/validity check.

Common examples observed: a symbolic policy executor, a gold-program executor, a
structured top-1 retrieval branch, and a source-prior selector.

### F2. Leakage hidden inside the data constructor

Symptoms:

- the current turn appears in its own candidate set;
- answer aliases or source names appear in a “blind” input;
- test variants share a family, chapter, question, or rule template;
- one candidate is always present or always in a fixed position;
- the verifier reads a field that the evaluated model cannot see.

Repair:

- define the split unit before building variants;
- exclude the query/answer item from its own candidate pool;
- hash or mask the gold phrase and all direct aliases;
- keep every paired variant in the same split;
- add a validation assertion for each leak type;
- report a candidate-only and train-prior baseline.

### F3. Unequal candidate or information budgets

Symptoms:

- top-1 retrieval is compared with 12-choice prompting;
- RAG removes candidates, then the paper attributes the gain to the model;
- the method receives the rule text while the baseline does not;
- a model gets extra retries or a larger token budget.

Repair:

- freeze candidate count, candidate ordering, prompt information, and compute;
- report a matched-information baseline;
- if a branch uses one candidate, call the target score a pipeline/retrieval result;
- mark any candidate-count ablation explicitly.

### F4. Base-rate and source-prior inflation

Symptoms:

- one class dominates the test set;
- a constant majority prediction or train-source prior beats the model;
- raw accuracy changes rank while balanced accuracy and macro-F1 do not.

Repair:

- report macro-F1, balanced accuracy, per-class recall, and a prior-only baseline;
- use a stratified/balanced subset only if it is pre-defined and complete;
- never call raw accuracy a source-reasoning result;
- strengthen the claim to “diagnostic under this distribution” or lower it to
  `REVISE`.

### F5. Data/split/count drift

Symptoms:

- abstract, table, contribution list, Limitations, and dataset card use different
  counts;
- a new build changes `splits.json` but not the PDF macros;
- the reported “complete test” is actually a subset;
- a pilot, dev, or balanced slice is named as the test.

Repair:

- compute all counts from final JSONL/CSV;
- generate `results_macros.tex` and table files from the same run;
- run a cross-file assertion before compiling the PDF;
- treat every “complete test” label as a machine-checked field.

### F6. Output truncation and parse failure treated as model error

Symptoms:

- a baseline hits `max_new_tokens`;
- generation returns prose before the requested JSON;
- strict parser rejects otherwise recoverable output;
- the baseline and method get different parsers or token budgets.

Repair:

- use left padding and a token ceiling based on a real pilot;
- report parse rate, empty rate, and token-limit hits;
- use the same parser and retry budget for all conditions;
- run a no-truncation check on the complete test;
- if a single local failure remains, report it exactly and do not hide it.

### F7. Surface-pattern distortions treated as natural language

Symptoms:

- negative examples are obvious prefixes or template strings;
- a simple template matcher reaches high F1;
- irrelevant examples repeat the target;
- the paper calls them natural strawmen.

Repair:

- call them controlled distortions;
- add language-matched templates and multiple construction mechanisms;
- report a template-aware upper bound;
- retain a natural hard-case subset only when it actually exists and has audit evidence;
- narrow the claim to controlled fidelity.

### F8. Citation metadata without claim support

Symptoms:

- a well-formed BibTeX entry is cited for a claim it does not make;
- the bibliography is complete but the citation audit is absent;
- the paper cites a secondary description instead of the primary record.

Repair:

- audit title, authors, venue, year, pages, DOI/URL, and claim context;
- record a support note and claim-to-source passage;
- remove unsupported citations rather than repair them with invention;
- inspect concurrent and very recent work separately.

### F9. Source license / raw redistribution conflict

Symptoms:

- the data card says “no standard license”, while the artifact redistributes the
  full source;
- a “public domain” claim is applied to a modern digitization or presentation layer.

Repair:

- distinguish underlying text, edition, digitization, and repository license;
- ship a pinned fetch script, source URL/version/commit, file hashes, and only
  derived short records if redistribution is unclear;
- put the restriction in the data card, README, archive, and final validation;
- re-run the anonymous/artifact scan after rebuilding the data archive.

### F10. Statistics and cost口径 drift

Symptoms:

- one model reports session-cumulative tokens, another only total, another none;
- token totals include repeated cached context but are presented as unique work;
- elapsed time is zero or only directory age;
- local model usage is omitted while Codex usage is included.

Repair:

- name the accounting basis: provider usage, local inference usage, Codex session
  delta, cached input, wall-clock, active compute;
- record model/provider/price snapshot and time zone;
- mark missing usage `null`/`blocked`;
- never compare cost across incompatible scopes;
- include model inference and lifecycle totals separately.

### F11. False completion states

Symptoms:

- `initialized`, `running`, `pilot`, `draft`, `READY_FOR_SUPERVISOR_AUDIT`, and
  `complete` are used interchangeably;
- a 2–4-page pilot is counted as a long paper;
- a broken or unreadable PDF is counted;
- a self-review is presented as independent review.

Repair:

- use a state machine; only a readable PDF plus source, data, review, artifact,
  and stats can reach `ready_for_supervisor_audit`;
- keep `submission-ready` distinct from `research-artifact-pass`;
- label self-review and independent review separately;
- make a missing PDF/source/stats file block completion.

### F12. Anonymous/package leakage

Symptoms:

- absolute local paths, usernames, API endpoints, or keys appear in scripts/logs;
- a figure or dataset archive contains a private path;
- the paper source includes a self-identifying repository link.

Repair:

- build archives from an explicit allow-list;
- sanitize logs and README paths;
- scan zip members for absolute paths, usernames, keys, and private directories;
- keep secrets in runtime environment only;
- record both archive inventory and scan result.

### F13. Image-generation or visual shortcut

Symptoms:

- an image API fails due quota and the pipeline silently invents a “generated”
  figure;
- the fallback figure has labels or arrows inconsistent with the Method;
- a generated visual is treated as evidence.

Repair:

- record the API failure and fallback separately;
- use a deterministic vector fallback tied to the actual method;
- verify labels, arrows, entities, and numbers;
- never let a schematic carry a result claim.

### F14. GPU coordination mistakes

Symptoms:

- two workers accidentally share the same GPU;
- a yielding `gpu_busy.py` process is killed;
- a fixed occupant is treated as yielding;
- utilization is low for three minutes without diagnosis.

Repair:

- inspect process ownership and memory first;
- use `gpu_plan.py` with the correct neighbor policy;
- launch one planned worker per visible device;
- save telemetry and exit status;
- reduce only our allocation after OOM; never terminate the neighbor.

### F15. Novelty mirage treated as research value

Symptoms:

- a model-generated idea wins an internal novelty comparison but has no
  executable data route, baseline, or falsification test;
- LLM reviewers reward persuasive framing while human reviewers would ask for
  feasibility and evidential leverage;
- the agent keeps generating variants instead of checking the closest paper.

Repair:

- separate novelty, feasibility, testability, and expected evidence gain;
- require primary-paper evidence and a concrete first experiment;
- record a `silence` decision when the candidate cannot change a research
  judgment.

### F16. Implementation lottery presented as a stable ranking

Symptoms:

- two reasonable implementations of the same idea reverse the apparent winner;
- one seed or one engineering choice becomes the paper's contribution;
- the agent selects a branch before checking implementation variance.

Repair:

- report seed and implementation sensitivity when it changes the decision;
- freeze a comparison protocol before branching;
- keep failed implementations in research state instead of erasing them.

### F17. Oracle gaming or evaluator capture

Symptoms:

- the producing agent can influence prompts, labels, or the reviewer process;
- a repeated mock-review loop optimizes the reviewer rather than the evidence;
- an automated judge is treated as an independent experimental oracle.

Repair:

- keep confirmation data and acceptance metrics outside the producing loop;
- record oracle independence and failure modes;
- add an external or deterministic check for every headline claim.

### F18. Pipeline completion fallacy

Symptoms:

- a readable PDF is treated as scientific progress;
- the agent finishes literature review, experiments, and writing but does not
  answer the stated question;
- more experiments are added to look productive rather than to change a belief.

Repair:

- tie every experiment to a decision-if-supported and decision-if-refuted;
- track supported and refuted claims, not only artifact counts;
- permit and record `silence` and `abort`.

### F19. Missing research state and resource blindness

Symptoms:

- a new session cannot tell which branches failed or why;
- duplicate experiments are run because prior decisions were only in chat;
- the agent tracks GPU cost but not the decision value of the computation.

Repair:

- maintain `logs/research_state.json`;
- record closest work, expected gain, actual cost, evidence, and belief updates;
- compare actual cost with the decision value before launching the next batch.

### F20. Self-invented proxy task and pre-committed negative result

Symptoms (observed in the Venue Signals demo paper):

- the idea invents a proxy task no community decision depends on (e.g. separating
  main-conference from Findings papers using only title/abstract);
- the idea review records `accept-to-develop for a negative measurement study`
  before any experiment runs, pre-committing to a null framing;
- the result is near chance, and the paper claims a "guardrail" against a shortcut
  nobody actually takes;
- novelty, feasibility, and artifact checks all pass, so the gate releases a
  scientifically empty paper.

Repair:

- enforce the contribution worthiness gate (`idea-and-data-gate.md` §3.1):
  `community_decision`, `worthiness`, `venue_contract`, and `established_belief`
  for a null headline;
- forbid pre-committing to a negative-result framing before evidence;
- record `silence` when neither outcome changes a research decision;
- `check_idea_report.py` blocks a selected idea missing these fields.

## Five-Paper Portfolio Lessons

These are case-level examples, not universal topic claims.

- **Economics / FinDecouple:** a null collision exposure and a near-ceiling
  executor are useful diagnostics only when labeled as such. Keep the executable
  reference out of the model-method headline.
- **Area studies / CultureRecall:** candidate recall and final answer accuracy are
  different estimands. Report candidate coverage, an oracle upper bound, and
  per-country/per-language slices; do not call complete-test accuracy a full
  benchmark if only a subset is used.
- **Public administration / PolicyCaseBench:** Decision-CF, Amount-CF, and Joint-CF
  must be reported separately. A conjunction metric can be zero almost by
  construction when amount parsing is weak; it does not prove counterfactual
  reasoning failure by itself.
- **Philosophy / PhilSteel-C:** when a method exposes one candidate, its target
  score is a retrieval/pipeline score, not model selection. Attribution flip is
  undefined for a one-candidate branch. Natural strawmen and external-tradition
  coverage require separate evidence.
- **History / KaoyiTrace:** a train-source prior can dominate raw accuracy; report
  macro/balanced metrics and per-source recall. A same-source synthetic copy
  stress measures the constructor/lineage control, not natural stemma. Raw source
  redistribution requires a license decision and a fetch/hash route.

## Gate Contract for Future Audits

An audit report should not be written until a machine-readable snapshot exists.
The snapshot must contain, for each idea:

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

After the snapshot, classify each unit as:

```text
PASS
REVISE
BLOCK
NOT_VERIFIED
```

Only `PASS` may enter a cross-paper comparison. `READY_FOR_SUPERVISOR_AUDIT` is a
research-artifact state, not ARR submission completion.

## Practical Repair Order

When several failures coexist, repair in this order:

1. unreadable/missing PDF or source;
2. data leakage, split drift, or source-license conflict;
3. oracle/shortcut or unequal-information baseline;
4. count, metric, and citation drift;
5. page/Limitations/anonymity format;
6. reviewer-risk closure;
7. only then statistics/cost presentation.

Do not spend a GPU hour on a new method while any of items 1–3 is unresolved.

## Large-Harness Issue Hardening

Public large research harnesses repeatedly fail in the same operational ways.
Keep these guards in the ACL workflow:

- silent stage skipping → `stage_gate.py`: every non-skipped phase needs an
  artifact and accepted evidence;
- self-acquittal → `run_state.py`: `done` is execution; `accepted` needs a
  deterministic, cross-family, or human verdict;
- contaminated ground truth → `experiment_integrity.py`: model outputs and
  unlabeled proxies cannot serve as dataset GT;
- provider/CLI drift → `provider_probe.py`: validate capabilities and fail
  closed instead of silently switching to a default or expensive model;
- runaway cost → `budget_guard.py`: token, money, GPU-hour, and reviewer-call
  limits are execution gates;
- long-run stalls → `run_state.py heartbeat` and `watchdog.py`: detect
  staleness and nudge; the watchdog never judges quality;
- skill-routing pollution → keep one owning ACL workflow with local
  scripts/references; do not split every stage into an implicitly discoverable
  skill;
- defensive prose leakage → keep integrity warnings in logs and apply
  `prose-quality.md` only to the final manuscript voice.

