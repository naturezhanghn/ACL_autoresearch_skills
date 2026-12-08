# ACL Culture Paper Contract

Use this contract for cultural-QA, multilingual retrieval, coverage/selection,
and inherited human-cluster papers. If the paper also has a release policy or
selective-answering claim, read
[selective-answering.md](selective-answering.md) after this file.

## What belongs in the paper

For a cultural-QA resource or diagnostic layer derived from an existing
human-answer corpus, identify the primary object before writing:

1. the inherited human clusters and votes;
2. the derived interface, splits, coverage labels, and release protocol;
3. the model-panel observations;
4. the selective-release policy.

The human annotations are inherited unless the paper explicitly reports new
annotation work. Call the combined object an evaluation layer or diagnostic
protocol when the human content is inherited.

## Coverage and score definitions

- Coverage is a prompt-level predicate: at least one candidate surface matches
  at least one collected human cluster.
- Cluster-level recall is a different quantity; do not call prompt coverage
  cluster recall.
- Human-cluster agreement (HCA) is agreement with collected aliases under a
  stated matcher. It is not cultural correctness, semantic validity, or a lower
  bound on human validity.
- Identify inherited labels in the method. If absent human validation limits the headline, qualify it there and explain the consequence in Limitations.
- A permissive lexical matcher is a mechanical sensitivity check, not a human
  audit.

## Comparison contract

- Paired effects use the same item IDs and question-ID clustering.
- Candidate present/absent comparisons hold the candidate prompt fixed.
- Direct-vs-CQ comparisons are descriptive when prompt format and response
  schema change.
- A matched one-position manipulation identifies candidate state only for the
  models actually manipulated.
- All thresholds are selected on dev and the test set is read once.
- Report selection stability when choosing one of several dev gates.

## Selective answering contract

Separate:

- release coverage;
- HCA on released items;
- abstention-zero wrong-returned risk;
- selective risk among answered items;
- per-release utility \(U=C(A-c)\);
- actual model-call, latency, and monetary cost.

A gate that ties its strongest constituent is a release-set construction, not
an answer aggregator. If the paper cannot show a matched-coverage advantage
over a deployable single-model confidence rule, keep that boundary explicit.

## Minimum evidence

For a main-conference claim, prefer:

- full train/dev/test or a clearly stated frozen-pool protocol;
- complete test read after dev freeze;
- matched-coverage and risk-targeted baselines;
- item-level paired intervals;
- candidate-budget and at least one second lexical retrieval condition;
- calibration by score level;
- a human semantic audit or a written statement that it is unexecuted;
- provider/date/version and retry accounting.

For Findings, retain the same distinctions but scope the headline to the
measured interface rather than a universal cultural-retrieval claim.

## Second-retriever and dense-view contract

- Run the coverage check and the conditional present/absent panel for each
  family that is reported; a coverage-only rerun does not establish a
  model-effect replication.
- Label a second retriever as a retriever-shift control, not an external-domain
  transfer study.
- A dense-view gate is a new policy. Predeclare its candidate set, select one
  threshold on dev, and read test once.
- Report call count, token cost, the per-call cost crossover, leave-one-view-out
  utility, parse/truncation rates, and language/region slices.
- If group-conditional calibration fails to improve worst-group risk, keep the
  global threshold and report the negative diagnostic.

## Hard exclusions

If a user excludes a model, dataset, endpoint, or prior result, enforce the
exclusion in the manuscript, tables, figures, captions, claims, and review
score rationale. Scan the PDF text after the final build. Internal negative
artifacts may remain outside the publication package, but must not support a
paper claim.
