---
name: acl-autoresearch
description: "Develop an NLP research question into an evidence-grounded ACL paper. Choose a falsifiable study, compare complete research methods under matched resources, plan compute and matched ablations, verify results from raw outputs, and carry the paper through revision, independent review and an author-facing ARR report."
---

# ACL Autoresearch

Start with the decision a finding would change. For an existing paper with reviews use [refinement](../acl-paper-refinement/SKILL.md). Honor the requested scope, language and paper type.

## Decide what would settle the question

1. **Read the closest work.** Inspect the full paper, supporting pages, release, metric and limitations. Write the strongest competing account. Predict one observable pattern under each account, the condition where a benefit could turn into harm, and an outcome that leaves the question open. One well-supported measurement gap can justify a study. Check [lessons from ACL papers](references/award-paper-decisions.md) for a design that fits the claim.
2. **Freeze the comparison.** Record the primary population, independent unit, minimal useful effect, uncertainty method and stop rule before looking at outcomes. Split by the original source before making variants. Separate selection on development data from confirmation. A change motivated by test feedback needs fresh confirmation or an explicit exploratory label. Retain negative results. Use equivalence or noninferiority margins chosen in advance for preservation claims.
3. **Choose resources from the task.** Inventory available weights, model services, training libraries, licences and GPU capacity at runtime. Use aliases and environment variables. Keep credentials, private inputs and endpoints out of project artifacts. Use a small pilot to check labels, masks, truncated outputs, scoring and save/reload. For training, [plan all runs](references/training-and-resources.md) before launch. Include the frozen system, strong alternatives, one-factor removals, paired seeds and unchanged inputs. Reserve updates, tokens, device time, memory, API costs, failures and evaluation. Stop before a launch that would exceed a limit.
   When the contribution is a research controller or workflow, read [method-level comparison](references/method-level-comparison.md). Compare complete methods on the same execution substrate under matched resource vectors. A ranking experiment over a fixed menu is a component ablation only; keep missing arms and result cells empty.
4. **Test the alternative explanation.** Match access to information and compute. Repeat the baseline to quantify noise. Distinguish fixed elapsed time from fixed training work. If the baseline received less budget, reopen the pilot and rerun the affected comparisons. A win over a damaged ablation alone cannot show improvement over the intact system. Examine losses, failures, subgroup denominators and sensitivity to plausible scoring choices.
5. **Verify before writing.** [Recompute scores](references/result-replay.md) from frozen labels and predictions. Pair the same items and resample whole independent clusters. Recompute corpus metrics inside each draw. Report variation across fits separately. Check both focal and control effects. Compare their difference directly before claiming they differ. Missing results remain unverified. If a requested long paper lacks scope, preserve the goal and identify or run the missing decisive test.

Before accepting a comparison, reconcile the counts. Partition ties, strict decisions and unresolved outcomes so each unit appears once. Report paired gains and losses on the same population, label constant controls separately and compare the full method with its strongest intact variant. For an abstaining system split changes in who receives an answer from changes in correctness when both respond. If a policy was chosen on development data, report how often the selection repeats when resampling whole parent groups. Keep thresholds fixed on test.

When choosing among fitted policies, use [paired selection](references/paired-selection.md). Draw parents once per replicate, share their multiplicities across candidates, then refit each rule. Distinguish selection frequency on development data from held-out performance. For a ranking change, follow the same comparisons through both rules and separate broken ties from strict reversals.

For abstention, [fit the coverage control](references/coverage-match.md) from the development target alone. Distinguish a frozen threshold, a fixed release mask and matching the held-out count. Give the sharp hit range when tied scores span a quota.

For distributions over listed choices, test a [position-only baseline](references/rank-baseline.md). Preserve the displayed order, fit on disjoint training questions and report what changes after a shuffle. Label any use of the target ranking as an oracle.

When multiple conclusions depend on a single reference, matching or adjudication rule, check [simultaneous outcomes](references/shared-outcomes.md). Keep one margin vector per feasible choice. A different maximizing assignment for each comparison cannot establish that all of them can win at once.

For alternative optimal matchings, [verify the witnesses](references/matching-replay.md) against the same graph and score definition. Recompute both bounds before claiming optimality. Recheck any secondary claim that depends on which edges were chosen.

For a one-slot intervention, [check paired edits](references/paired-edits.md) under both the construction rule and the actual scoring rule. Report gains, losses and how many intended coverage changes occur.

## Build the research record

Initialize a new project in an existing directory. Commands below run from the installed skill directory. Set `PROJECT` to the current project. Use the pre-existing sources and build command for a manuscript already underway.

```bash
python scripts/init_idea_run.py --idea-dir "$PROJECT"
python scripts/setup_acl_template.py --target "$PROJECT/paper" --engine latex
```

- Write the question, claim, alternatives, contribution track and paper type in `logs/preflight.md`. Follow [idea and data preflight](references/idea-and-data-gate.md) and [idea review](references/idea-lab.md). A template, citation count or model rating cannot verify novelty.
- Use the [data skill](../acl-data-collection/SKILL.md) to record rights, provenance, eligibility, related inputs and exclusions. Distinguish prepared blind sheets, actual ratings and programmatic checks.
- Use [bounded search](references/experiment-loop.md) for iterative improvement or [fixed-budget training](references/program-driven-research.md) for a small editable program. For cached inference use `scripts/experiment_runner.py` and change the namespace with the model, prompt, parser or preprocessing. Account for coverage, runtime and failed calls.
- Choose the evidence route in the [scientific-scale contract](references/scientific-scale-contract.md). A method needs fair comparisons. A scoped diagnostic can test rival predictions on named systems. Formal and qualitative studies require the appropriate source records. For mathematical claims see [executable verification](references/math-derivation.md).

For a new study, check the measured matrix before drafting and whenever evidence changes. Use the actual matrix extension. The early advisory and the local 40-point rubric describe evidence coverage. Neither predicts acceptance.

```bash
python scripts/check_experiment_scale.py --spec "$PROJECT/logs/experiment_matrix.yaml"
python scripts/check_scientific_scale.py audit-idea --idea-dir "$PROJECT" --output "$PROJECT/logs/scientific_scale_gate.json"
python scripts/score_acl_rubric.py --auto-audit "$PROJECT"
```

## From evidence to the final PDF

1. Send the [figure skill](../acl-paper-figures/SKILL.md) verified estimates, uncertainty and source records. Send the [writing skill](../acl-paper-writing/SKILL.md) the claim map, denominators, captions, definitions and source passages. Inspect the active LaTeX inputs and the rendered pages. Audit cited facts with `scripts/check_citation_audit.py`.
2. Use [independent review and repair](references/react-and-review.md). A split error reopens data. An unfair comparison reopens experiments. A rendering error returns to the verified table. Recheck dependent results, regenerate figures and prose, then review the current PDF. Never create reviewer identities or scores to satisfy a threshold.
3. For a new long paper apply the [first-delivery revision](references/section-by-section-authoring.md#first-delivery-revision) and check `scripts/check_arr_readiness.py --root "$PROJECT" --first-delivery`. Follow the [appendix contract](references/appendix-contract.md) if applicable. This collection's delivery targets are eight body pages for long and four for short. Recheck the current venue call.
4. Complete the [ARR evidence record](references/arr-submission-compliance.md). Run `python scripts/check_arr_readiness.py --root "$PROJECT" --paper-type long --record-stats`, choosing `short` for that route. Return one canonical `paper/main.pdf`, editable sources, reproducibility materials and outstanding author declarations. Only the author controls external submission.

## Optional workflows

Use [portfolio selection](references/portfolio-idea-synthesis.md) for several candidates, the [IdeaScientist bridge](references/ideascientist-integration.md) for its specific workflow, [coordination](references/scientific-control-plane.md) for multiple loops and the [failure catalogue](references/autoresearch-retrospective.md) when blocked.

For longer jobs see [GPU telemetry](references/gpu-orchestration.md), [orchestration and resumption](references/acl-orchestrator.md), [worktrees](references/worktree-lab.md), [recovery](references/run-control.md) and [statistics and logging](references/stats-and-logging.md).
