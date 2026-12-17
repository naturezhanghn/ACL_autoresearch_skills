# Workflow and evidence handoffs

The README retains five public skill names. The three execution lanes below share one working project, one set of measurements and one final manuscript. Start in the row matching the requested output.

| Lane and entry | Working inputs | Output and next decision |
|---|---|---|
| [Research](../acl-autoresearch/SKILL.md) and [data](../acl-data-collection/SKILL.md) | Question, closest work, target paper type, source permissions, independent unit | Freeze the dataset, comparison and expected falsifier. Pilot, run matched experiments, audit failures and quantify the effect. Verify the experiment matrix against saved evidence before writing. |
| [Figures](../acl-paper-figures/SKILL.md) | Method diagram specification, matched raw outcomes, independent clusters and estimand | Render teaser/framework, measured comparisons and intervals. Export the table and repeated numbers from the same summary. Record inputs, commands and digests. |
| [Writing](../acl-paper-writing/SKILL.md) and [refinement](../acl-paper-refinement/SKILL.md) | Claim map, visual outputs, citations, editable TeX and review findings | Audit the active source tree, compile one PDF, resolve review findings and rerun every affected gate. For first delivery of a long paper, review every paragraph, sentence and table against the motivation and inspect both columns on page eight. |

## A new study

Initialize the working directory following the [orchestrator](../acl-autoresearch/SKILL.md). Pin the design before the pilot. The [scientific evidence contract](../acl-autoresearch/references/scientific-scale-contract.md) describes empirical, formal and qualitative studies. A declared matrix is suitable for planning. The writing handoff reopens the evidence and verifies the saved receipt. When a comparator matches or beats the proposed method, review the mismatched cases, change the method if justified, or report the scoped negative result. Claims about downstream utility require a downstream comparison.

For early review, `check_experiment_scale.py` evaluates empirical scope or checks the declared evidence roles for formal and qualitative projects. Use `check_scientific_scale.py audit-idea --idea-dir "$PROJECT" --output "$PROJECT/logs/scientific_scale_gate.json"` for a measured audit before drafting.

Select an [ACL design precedent](../acl-autoresearch/references/award-paper-decisions.md), then read the closest actual work. Use a [registered framework comparison](../acl-autoresearch/references/training-and-resources.md) when fitting models. Trace each headline to [recomputed scores, denominators and effects](../acl-autoresearch/references/result-replay.md). Scope a controlled diagnostic to the systems actually evaluated. Report contrary conditions and intact references even if the aggregate looks favorable.

## Revision and delivery

For an existing manuscript, begin with the reviewer concern, locate the affected text and measured comparison, and record the closure criterion. A data problem reopens splitting. A method problem reopens the pilot and subsequent experiments. Regenerate dependent analysis, figures, macros and paragraphs. Review the revised PDF. The [review protocol](../acl-autoresearch/references/react-and-review.md) defines findings, scores and prior-round retention. Record unresolved questions and their missing evidence.

Run the [ARR check](../acl-paper-refinement/references/arr-readiness-gate.md) on the canonical PDF. It reports the target body length, section boundaries, reviewed PDF hash, technical status and outstanding author declarations. Page-only commands inspect layout. Portal declarations belong to the authors.

For multi-session jobs use [persistent run control](../acl-autoresearch/references/run-control.md). For bounded model search use the [fixed-budget loop](../acl-autoresearch/references/program-driven-research.md). A self-contained drafting or plotting request can start at its specialist entry point.

## Which schemas validate instances?

The [collection validator](../tools/validate_collection.py) checks schema definitions against Draft 2020-12. It validates distributed examples for experiment contracts, claim maps, derivations, figure specifications, idea reports, math checks, providers and training plans. Scripts also maintain the following records.

| Records | Implementation |
|---|---|
| acl_orchestrator_state, run_state, stage_evidence | acl_orchestrator.py, run_state.py, stage_gate.py |
| budget_guard, provider_probe, research_agenda | budget_guard.py, provider_probe.py, research_agenda.py |
| experiment_integrity, experiment_loop, evals_report | experiment_integrity.py, metric_loop.py, evals_analyzer.py |
| math_verification, scientific_regression, worktree_lab_manifest | check_math_verification.py, scientific_regression.py, worktree_lab.py |

The owning command enforces its own checks. A successful schema-definition check alone gives no verdict on an individual run.

For reproducibility, record the package versions actually used and any installation actions in the [run statistics](../acl-autoresearch/references/stats-and-logging.md). After setting up a new paper, run its selected TeX engine and record the result separately from template copying.
