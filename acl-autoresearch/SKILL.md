---
name: acl-autoresearch
description: "Develop a research idea into an evidence-grounded ACL paper. Route data acquisition, run a falsifiable pilot and matched experiments, check the scientific scope, and carry the manuscript through revision, independent mock review and an author-facing ARR report."
---

# ACL Autoresearch

Start here for a new idea. For an existing paper with reviews, start with [refinement](../acl-paper-refinement/SKILL.md). Match the requested contribution and paper type to an observable outcome. Preserve a requested long-paper target when evidence is thin: identify the missing experiment and either run it or report why it remains outstanding. When length is open, a focused single-setting finding may fit a four-page short paper.

## From question to scored evidence

1. **Scope and initialization.** Identify the closest primary work, its evaluation protocol, a meaningful competitor, the unit of inference and an outcome that could falsify the claim. Record the intended contribution and paper type in `logs/preflight.md`. If a simpler baseline already achieves the proposed result, inspect where the two disagree and design a discriminating comparison. Preserve informative negative results. Use [idea and data preflight](references/idea-and-data-gate.md) and [idea review](references/idea-lab.md). Initialize the project with `scripts/init_idea_run.py --idea-dir <project>` and install the bundled ACL template with `scripts/setup_acl_template.py --target <project>/paper --engine latex`. Reuse an existing project's sources and build command.
2. **Data.** Use the [data skill](../acl-data-collection/SKILL.md) for pinned public releases, local snapshots or bounded collection. Record licensing, population, splits, duplicate groups, contamination, exclusions and denominators. A designed human audit has no judgments until independent raters return valid sheets. Save the blind packet separately from the answer key. The [scientific-scale contract](references/scientific-scale-contract.md) distinguishes human evidence from programmatic witnesses.
3. **Pilot and experiment.** Freeze metrics, direction, splits, baselines and budget in the experiment contract. Compare the actual task outcome when the claim is about downstream utility. Log failures and parser, truncation and filtering rates on a small pilot before scaling. Use `scripts/experiment_runner.py` when repeated inference benefits from caching. Keep the evaluator and held-out population fixed across candidates. Compute coverage and runtime from observed records. Subsampling a cheap full split requires an explicit study-design reason. For mathematical claims read [derivation and executable checks](references/math-derivation.md).
4. **Analysis and paper type.** Choose the preflight contribution track. For a formal or primary qualitative paper, provide the study-specific evidence roles in the scientific-scale contract. For an empirical study, build `logs/experiment_matrix.yaml` from saved predictions, evaluation receipts and split records. Run the scientific-scale check below before the first full draft and again if evidence changes. Check practical effect size, clustered uncertainty, natural/deployed settings, strong baselines and model diversity where these test the stated claim. Multiple prompts of one checkpoint do not constitute independent families. Distinguish missing evidence from failed comparisons. If the long-paper design is unsupported, return to the relevant experiment, or report a supported short-paper option. The 40-point rubric is an internal diagnostic. Its value does not predict acceptance.

```bash
# Empirical: scale advisory. Formal/qualitative: evidence-role declaration check.
python scripts/check_experiment_scale.py --spec <project>/logs/experiment_matrix.yaml
# add --strict at the writing handoff to promote advisory gaps to errors
python scripts/check_scientific_scale.py check --spec <project>/logs/experiment_matrix.yaml --verify-dir <project> --output <project>/logs/scientific_scale_gate.json --record-stats
python scripts/score_acl_rubric.py --spec <project>/logs/experiment_matrix.yaml --verify-dir <project>
```

## From evidence to the final PDF

5. **Figures and writing.** The [figure skill](../acl-paper-figures/SKILL.md) owns teaser/framework schematics, statistical plots and exported tables/macros. Send the [writing skill](../acl-paper-writing/SKILL.md) the claim map, data version, denominators, captions, formulas and cited sources. Use the active LaTeX tree, including all literal inputs. Compile and inspect the rendered figures and tables. Audit cited claims against their sources with `scripts/check_citation_audit.py`.
6. **Review and repair.** Review the frozen PDF against its evidence. Have reviewers inspect different failure modes and independently recompute the headline result. Use [the feedback protocol](references/react-and-review.md). A method finding goes back to the pilot, a split issue to data, and a plotting issue to the verified table. Rerun every dependent comparison, regenerate tables, figures and prose, and obtain a new review on the rebuilt PDF. Record concrete blockers when the investigation cannot progress. Honor the review panel and score threshold specified for the run.
7. **First delivery.** For a new long paper, revise each paragraph, sentence and table against the motivation and evidence, then inspect both columns of page eight. Follow the [editorial record](references/section-by-section-authoring.md#first-delivery-revision) and run `scripts/check_arr_readiness.py --root <project> --first-delivery`. The latest review and editorial check must describe the same final PDF. A short paper uses its selected four-page target. Keep one canonical `paper/main.pdf`; archive prior builds outside the delivery directory.
8. **Handoff.** Complete the [ARR evidence record](references/arr-submission-compliance.md) and run `scripts/check_arr_readiness.py --root <project> --paper-type long --record-stats` (use `short` for the short route). Return the editable sources, PDF, reproducible data/code and local readiness report. Distinguish technical defects from outstanding author declarations. The author controls external submission.

For an appendix, use the [claim-linked appendix contract](references/appendix-contract.md). Full ARR readiness checks the compiled boundary and its supporting map.

## Optional execution modes

For several candidate ideas use [portfolio selection](references/portfolio-idea-synthesis.md). For an underspecified topic requiring the external IdeaScientist workflow, use the [optional bridge](references/ideascientist-integration.md). Consult the [scientific control plane](references/scientific-control-plane.md) when coordinating multiple research loops and the [failure catalogue](references/autoresearch-retrospective.md) when diagnosing a stalled run.

Use the [experiment loop](references/experiment-loop.md) and [fixed-budget single-GPU contract](references/program-driven-research.md) for bounded method search. Use [GPU telemetry](references/gpu-orchestration.md) for accelerator jobs. Use [persistent orchestration](references/acl-orchestrator.md), [worktrees](references/worktree-lab.md) or [recovery](references/run-control.md) when runs span sessions or isolated candidates. These facilities retain their existing commands and state formats. Read [statistics and logging](references/stats-and-logging.md) when recording time, resources or provider usage.
