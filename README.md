# ACL AutoResearch Skills

`run-autoresearch-paper/` is the canonical skill for running and auditing an evidence-first ACL long-paper workflow. It accepts a complete idea, an unfinished idea, or a topic and routes the work through idea review, related-work verification, data construction, mathematical formalization, implementation, training, experiments, figures, writing, appendices, citation audit, mock review, and artifact checks.

A fluent draft is never treated as a completed paper. Every number, formula, figure, table, citation, and conclusion must trace to a saved artifact. A final pass means research-artifact readiness for independent audit, not an acceptance guarantee.

## Layout

```text
run-autoresearch-paper/
  SKILL.md         entry point and phase contracts
  references/      research, evidence, writing, venue, and appendix rules
  scripts/         deterministic gates, audits, orchestration, and logging
  schemas/         machine-readable contracts
  assets/          ACL template and example configurations
```

## Input routes

- A complete idea is still audited for value, novelty, data, mathematics, and feasibility.
- An unfinished idea is repaired while preserving the research intent and recording each change.
- A topic can be expanded with the optional IdeaScientist bridge. Its candidates are retained and then re-checked by the local ACL evidence gates.

IdeaScientist is an ideation component, not a novelty oracle. A candidate must still have full-text literature evidence, a closest-work collision check, a community decision, a formal mathematical object, a data route, and a falsification experiment.

## Quick start

```bash
SKILL_ROOT=/path/to/ACL_autoresearch_skills/run-autoresearch-paper
IDEA_DIR=/path/to/idea

python3 "$SKILL_ROOT/scripts/init_idea_run.py" --idea-dir "$IDEA_DIR"
python3 "$SKILL_ROOT/scripts/setup_acl_template.py" --target "$IDEA_DIR/paper" --engine latex
```

Read [`run-autoresearch-paper/SKILL.md`](run-autoresearch-paper/SKILL.md) before running a phase. Do not start large experiments before the idea, data, metric, and pilot gates pass.

## Final gates

A complete artifact requires an ACL-template body of 7–8 pages, at least 12 measured appendix pages after References, recent full-text related-work evidence, non-decorative mathematics, formula-to-code-to-experiment linkage, reproducible data provenance and splits, strong baselines, mechanism ablations, uncertainty analysis, claim-linked figures and tables, citation verification, and independent mock review.

```bash
python3 "$SKILL_ROOT/scripts/check_appendix.py" check \
  --map "$IDEA_DIR/logs/appendix_map.json" \
  --claim-map "$IDEA_DIR/logs/claim_map.yaml" \
  --root "$IDEA_DIR" \
  --pdf "$IDEA_DIR/paper/main.pdf" \
  --output "$IDEA_DIR/logs/appendix_gate.json"

python3 "$SKILL_ROOT/scripts/check_acl_quality.py" \
  --idea-dir "$IDEA_DIR" \
  --output "$IDEA_DIR/logs/acl_quality_gate.json"
```

A failed strict gate keeps the run in `BLOCKED` or `REVISE`. It cannot produce `READY_FOR_SUPERVISOR_AUDIT`.

## Tests

```bash
cd run-autoresearch-paper
python3 -m unittest discover -s tests -v
python3 -m py_compile scripts/*.py
```

Tests validate the automation. Scientific validity still depends on the actual data, experiments, evidence, and independent review.
