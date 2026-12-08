# Bounded ACL Experiment Metric Loop

Use this layer for one measurable experimental sub-goal: implement a method,
raise a valid metric, reduce an error count, or improve a validated proxy. It is
the ACL adaptation of Karpathy's constraint + metric + fast verification loop.

The loop never decides whether a paper is publishable. It only ranks local
changes. `holdout_verify`, independent analysis, and human review decide whether
the final evidence survives.

## Required Configuration

```yaml
goal: improve_dev_macro_f1
scope:
  - code/train.py
  - code/model.py
  - configs/**
search_metric: dev_macro_f1
acceptance_metric: test_macro_f1
direction: higher_is_better
verify: python code/evaluate.py --split dev --json
guard:
  - pytest -q tests/
  - python code/check_split.py
  - python code/check_evaluator_hash.py
holdout_verify: python code/evaluate.py --split test --json
success_predicate: test_macro_f1 >= 0.60 after independent verification
iterations: 15
min_delta: 0.002
metric_regex: '"metric"\s*:\s*([-+0-9.eE]+)'
command_timeout_sec: 1800
forks: 4
guided_fraction: 0.5
```

- `metric` is accepted as a legacy alias for `search_metric`.
- `scope` is enforced against all tracked and untracked changes.
- `editable_paths` is an alias for `scope`; use one of the two.
- `readonly_paths` must not change during an iteration.
- `program_file` is treated as read-only during the loop.
- `fixed_budget_seconds` and `budget_tolerance_seconds` make successful runs
  comparable within a fixed wall-clock window. The timer covers the whole
  verify process, including startup and evaluation; set the tolerance to cover
  that overhead.
- `verify` must emit one finite number.
- Every `guard` command must exit 0 for a keep.
- `holdout_verify` is acceptance evidence and must not be used to choose changes.
- `min_delta` suppresses noise-sized "improvements".
- When a candidate ties the incumbent metric, prefer the simpler patch only if
  the agent can justify it from the diff; the helper itself keeps only a metric
  gain above `min_delta`.

### Program-driven fixed-budget mode

For a single-GPU model-training loop with a small edit surface and a fixed
wall-clock budget, use
[`assets/program-driven-contract.example.yaml`](../assets/program-driven-contract.example.yaml)
with [`assets/program.md.template`](../assets/program.md.template). The machine
contract adds `program_file`, `editable_paths`, `readonly_paths`,
`fixed_budget_seconds`, and `budget_tolerance_seconds`; `metric_loop.py`
rejects read-only edits and reverts successful-looking runs whose duration falls
outside the budget window. Read
[`program-driven-research.md`](program-driven-research.md) for when this mode
is appropriate and how it hands off to the paper.

The example is also available at `assets/experiment-contract.example.yaml`.
Validate the contract first with
`scripts/experiment_contract.py validate --require-holdout`. Commit the config
before initializing the baseline, or keep it outside the Git repository.
`init` intentionally refuses a dirty working tree.

## Commands

Initialize a clean Git repository and record the baseline:

```bash
python3 scripts/metric_loop.py init \
  --config experiment-loop.yaml \
  --run-dir logs/metric-loop-001
```

The agent then makes one scoped change and calls:

```bash
python3 scripts/metric_loop.py run-iteration \
  --run-dir logs/metric-loop-001 \
  --description "add a regularized pair scorer"
```

`run-iteration` performs:

1. reject changes outside Scope;
2. commit only the current changes with an `experiment:` message;
3. run Verify and optional Guard;
4. parse the metric;
5. keep a score improvement above `min_delta`;
6. revert every crash, guard failure, metric error, or non-improvement.

Run independent holdout acceptance only after the loop:

```bash
python3 scripts/metric_loop.py finalize --run-dir logs/metric-loop-001
python3 scripts/metric_loop.py summary --run-dir logs/metric-loop-001
python3 scripts/evals_analyzer.py analyze --tsv logs/metric-loop-001/results.tsv
```

## Output

```text
logs/metric-loop-001/
├── config_snapshot.json
├── loop_state.json
├── results.tsv
├── handoff.json
├── holdout.json
├── summary.json
└── logs/
    ├── iteration-000-verify.log
    ├── iteration-001-verify.log
    ├── iteration-001-guard-1.log
    └── holdout-verify.log
```

TSV rows preserve baseline, metric, delta, guard, status, commit, description,
elapsed time, and exit code. Failed experiment commits remain in Git history
through `git revert`; do not rewrite history with `git reset --hard`.

## Acceptance Boundary

Use the search metric only to choose the next change. Before a paper claim:

- rerun on held-out data or a fresh adversarial workload;
- verify the final change in isolation;
- compare against the strongest baseline under the same budget;
- run `scientific_regression.py compare` against the baseline and frozen
  split/evaluator hashes;
- update the evidence matrix and claim-to-result links;
- record token, wall-clock, GPU, and artifact provenance.

An improved dev metric is not a paper claim. A green Guard is not proof that all
behavior is preserved. A holdout score is not proof of general capability.
