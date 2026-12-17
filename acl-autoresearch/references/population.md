# Freeze the population used to answer the question

For a row-level study, specify the sampling unit, how items become eligible and which inputs may be shared. A date-based split can share threads. A paraphrase can have a new ID and the same parent. See [feature and length controls](feature-controls.md).

## Registration

The optional verifier uses the installed sibling [split scanner](../../acl-data-collection/scripts/check_leakage.py). Save `logs/population.json` before a pilot. Use a fresh project when inputs change. Study paths must be project-relative. The [offline fixture](../assets/replay-demo/population.json) covers an evaluation-only design. Here is a template for a direct prediction task. Replace every example with actual information.

```json
{
  "version": 1,
  "source": "dataset release identifier",
  "revision": "immutable version or archive digest",
  "license": "licensed research use. See basis file",
  "use_basis_file": "data/terms-and-use.md",
  "release": "aggregate_only",
  "scope": "Classify new threads excluded from fitting and selection",
  "unit": "thread",
  "columns": {"id": "id", "group": "thread", "gold": "label", "text": "text", "lineage": ["post_id"]},
  "splits": {"train": "data/train.jsonl", "dev": "data/dev.jsonl", "evaluation": "data/test.jsonl"},
  "datasets": {"topic": {"total": 510, "excluded": {"ineligible before prediction": 10}}}
}
```

1. Write down the terms, attribution, intended use, privacy protections and distribution limits in the basis file. Choose `aggregate_only`, `derived_only` or `data_permitted` after review. A saved digest tracks the basis document. The script cannot grant permission or verify that a declared license covers a use.
2. Register one connected source pool with globally distinct item IDs. Each split file needs the declared columns. Each evaluation row also needs `dataset`. Use the same ID, parent, typed gold label and any design condition in the scoring file. Dataset `total` counts eligible and subsequently excluded items before scoring. Give positive counts by mutually exclusive reason. Use `{}` if all are evaluated. Count failures according to the prespecified scoring policy. Exclusions must not depend on a favorable prediction.
3. Combine related examples into one group for sampling. Declare additional parent columns in `lineage` for separate checks. Use a single, stable identifier for each parent across files. `unit` must match `statistics.cluster_unit`. When the task contains only coded labels, omit `text` and supply a `text_check_limit` explanation. For evaluation only, use just the `evaluation` file with `evaluation_only: true`. No claim about train contamination follows.
4. With the [two-option training example](training-and-resources.md), freeze the training plan first. Use `projection: binary_order`, the three split keys `train`, `dev` and `evaluation`, and columns `id`, `group`, `gold` and `text`. Count base cases before expanding to both mappings. The mapping check reconstructs both rows for each base item. For another trainer using this verifier, the plan's `data_sha256` is the digest from `training_plan.digest` of the object mapping each split name to its file SHA-256.

```bash
python scripts/verify_population.py --root "$PROJECT" --freeze
python scripts/verify_population.py --root "$PROJECT"
```

The first invocation creates `logs/data_gate.json` once. Registered inputs are rechecked at the data, pilot and experiment stages, in the local runner and against the matrix during scientific handoff. Use `--check-gates` with the orchestrator to perform stage checks. Preserve a copy of the plan and receipt outside the editable project for independent timing and provenance. These files alone cannot prove when a plan was made.

## What to do with an overlap

Use [check_leakage.py](../../acl-data-collection/references/frozen-splits-and-human-audit.md) to inspect the original splits privately. Review normalization collisions against the originals. If the labels differ by design, preserve the cases, record the decision and use `collision_review` to name the local review document. Do not remove legitimate contextual distinctions. A known overlapping benchmark can be reported as supplied with explicit limitations. This optional independent-split verifier will reject cross-split overlap. Use it on a separately named eligible subset with the original denominator and reasons for each exclusion, and compare both results. It does not check close paraphrases, undeclared identities or pretraining exposure. For other study types attach the appropriate evidence directly and review it with the authors.
