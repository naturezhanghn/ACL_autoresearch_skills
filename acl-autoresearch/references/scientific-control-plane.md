# Scientific Control Plane

This is the ACL adaptation of Karpathy-style autoresearch and the upstream
Goal/Scope/Metric/Verify/Guard loop. The control plane decides what may run and
how evidence moves between stages. It does not decide whether a paper is
publishable.

Read this before changing `experiment_contract.py`, `metric_loop.py`,
`acl_orchestrator.py`, `worktree_lab.py`, `scientific_regression.py`, or
`evals_analyzer.py`.

## Non-Negotiable Separation

Keep four signals distinct:

```text
search signal      dev metric used to choose the next atomic change
guard signal       protocol, tests, leakage, split, and evaluator checks
acceptance signal  frozen held-out/test evidence used for paper claims
human decision     submission, deployment, and external stakeholder approval
```

An improved search metric is not a paper result. A green guard is not proof of
generalization. A holdout score is not permission to submit. The orchestrator's
`DONE` state only means its routing pipeline has no remaining internal unit; it
does not mean ARR submission is ready.

## Optional Proactive Research Layer

For long-running or multi-idea projects, add a research-agenda layer above the
metric loop. It answers a different question:

```text
Should this experiment, dataset, or claim be pursued at all?
```

Use `references/proactive-research.md` and `scripts/research_agenda.py`. The
layer records the standing goal, candidate questions, expected evidence gain,
cost, readiness, oracle, authority, decision, and belief update.

Do not merge this into `search_metric`. A search signal measures whether an
already-authorized change improves a metric. The agenda layer decides whether
the metric and experiment are worth spending resources on. It also preserves a
legitimate `silence` decision when expected evidence gain is too low.

## Unified Contract

Use `assets/experiment-contract.example.yaml` as the starting point. The
canonical fields are:

```yaml
goal: improve held-out robustness
scope:
  - code/train.py
  - code/model.py
search_metric: dev_macro_f1
acceptance_metric: heldout_macro_f1
direction: higher_is_better
verify: python code/evaluate.py --split dev --json
guard:
  - pytest -q tests/
  - python code/check_split.py
  - python code/check_evaluator_hash.py
holdout_verify: python code/evaluate.py --split test --json
success_predicate: heldout_macro_f1 >= 0.60 after independent verification
iterations: 12
min_delta: 0.002
metric_regex: '"metric"\s*:\s*([-+0-9.eE]+)'
forks: 4
guided_fraction: 0.5
```

`metric` is accepted as a legacy alias for `search_metric`. New contracts
should use `search_metric` so the search signal cannot be mistaken for the
paper metric. `guard` may be a single command or a list. Every guard must pass
for a candidate to be kept.

Validate and normalize before spending compute:

```bash
python3 scripts/experiment_contract.py validate \
  --contract experiment-contract.yaml --require-holdout

python3 scripts/experiment_contract.py normalize \
  --contract experiment-contract.yaml \
  --output logs/contract_snapshot.json \
  --require-holdout
```

The contract safety screen rejects destructive Git/ shell operations and
credential-like literals. It is a guardrail, not a security sandbox.

## Stage Pipeline

The ACL pipeline remains:

```text
idea_review
→ data_gate
→ pilot
→ experiment
→ analysis
→ figures
→ writing
→ paper_gate
→ citation_audit
→ independent_review
→ arr_readiness
```

The orchestrator adds:

```text
success_predicate   explicit completion definition, when one exists
predicate_status    pending / met / not_met / not_applicable
units_remaining     inspectable gap counter, never a quality score
pending_verify      search evidence has not yet passed independent acceptance
checkpoints/        per-cycle state snapshots
handoff.json        machine-readable output for the next stage or command
```

Create the state only after the idea/data gate has a concrete goal:

```bash
python3 scripts/acl_orchestrator.py init \
  --contract experiment-contract.yaml \
  --state logs/orchestrator-state.json \
  --idea-dir .

python3 scripts/acl_orchestrator.py next-hop \
  --state logs/orchestrator-state.json
```

Use `plan` for a dry-run of the derived archetype, pipeline, success predicate,
and human gates. Use `record --pending-verify` after a search-loop keep. The
next hop must be `verify` until a held-out or adversarial check is recorded.
When a predicate exists, `DONE` also requires `predicate_status: met`; a
`pending` or `not_met` predicate routes to `verify`.

## Experiment Loop

`metric_loop.py` is the only layer allowed to commit experimental code changes
inside the loop. Its contract is:

```text
one scoped change
→ commit
→ Verify
→ Guard list
→ keep only a real improvement above min_delta
→ revert everything else
→ results.tsv + handoff.json
```

The loop uses a clean Git repository and refuses scope violations. Failed
candidate commits remain in history through `git revert`; they are not erased.
`finalize` runs `holdout_verify` once and clears the loop's own
`pending_verify`; the ACL orchestrator may still require its independent
verification hop.

For a single-GPU, single-file training loop with a fixed wall-clock budget, use
the optional program-driven contract fields (`editable_paths`,
`readonly_paths`, `fixed_budget_seconds`, `budget_tolerance_seconds`) described
in `program-driven-research.md`. The same metric loop enforces the edit surface
and budget window.

After the loop:

```bash
python3 scripts/evals_analyzer.py analyze \
  --tsv <run-dir>/results.tsv \
  --plateau-window 5 \
  --output <run-dir>/evals.json
```

The analyzer reports status counts, best iteration, plateau length, anomalies,
and a `CONTINUE / FORK_OR_STOP / STOP` recommendation. It does not generate
paper claims.

## Fork-and-Flush

Use `worktree_lab.py schedule` before creating branches:

```bash
python3 scripts/worktree_lab.py schedule \
  --iterations 30 \
  --current-iteration 10 \
  --last-fork-iteration 0 \
  --iterations-since-keep 0
```

The round is due at the scheduled 33%/66% points (or 50% for budgets under 12)
or after five iterations without a keep. The branch budget is approximately
6% of the total loop budget, with a minimum of two iterations. A create call
must record the split hash, evaluator hash, seed, total budget, branch budget,
and trigger in the manifest:

```bash
python3 scripts/worktree_lab.py create \
  --repo . --root logs/fork-round-01 \
  --base <incumbent-commit> \
  --count 4 --guided-fraction 0.5 \
  --iteration-budget 30 --round-trigger scheduled \
  --split-hash "$(sha256sum data/splits.json | cut -d' ' -f1)" \
  --evaluator-hash "$(sha256sum code/evaluate.py | cut -d' ' -f1)" \
  --seed 13 \
  --goal "improve development macro-F1" \
  --metric dev_macro_f1 --direction higher_is_better \
  --assignment "typed token routing" \
  --assignment "retrieval auxiliary objective"
```

Every branch must use the same frozen split, evaluator, seed policy, stop rule,
and budget. Random branches receive only the task and artifacts. Guided
branches receive one concrete experiment each. No branch may see the test or
holdout labels, another branch's score, or the leader's hidden reasoning before
selection.

The script creates worktrees and records candidates; it does not spawn agents,
merge winners, push, or delete branches. Merging the selected winner is an
explicit main-agent action.

## Scientific Regression

Use `scientific_regression.py compare` after the candidate exists. The spec
compares named metrics and protocol invariants:

```yaml
direction: higher_is_better
metrics:
  heldout_macro_f1:
    baseline: 0.612
    candidate: 0.628
    min_delta: 0.002
  latency_ms:
    direction: lower_is_better
    baseline: 24
    candidate: 21
invariants:
  split_hash:
    baseline: "sha256:..."
    candidate: "sha256:..."
  evaluator_hash:
    baseline: "sha256:..."
    candidate: "sha256:..."
  test_leakage:
    baseline: false
    candidate: false
```

The gate returns:

- `STABLE`: no metric crossed the regression tolerance and no invariant changed;
- `REVISE`: a metric regressed or a protocol invariant changed;
- a non-zero exit code for `REVISE`, so CI or a caller can block promotion.

`STABLE` is still not paper acceptance. It only says the measured candidate did
not break the frozen comparison.

## Handoff and Human Gate

`metric_loop` and `acl_orchestrator` write `handoff.json` with the current
evidence and next action. Downstream commands should read that artifact rather
than reconstruct state from conversational memory.

For long multi-phase runs, use `references/run-control.md` and
`scripts/run_state.py` as the authoritative `done/accepted` ledger. The
orchestrator chooses the next evidence gap; the run-control state records
whether that gap was actually accepted.

The final `arr_readiness` hop is a read-only report. It tells the author whether
the paper is ready to take to ARR or must continue revising. ARR service
contributors, author identities, domain/legal review, citation verification,
and the submission decision remain external responsibilities. Never convert an
orchestrator `DONE` or readiness verdict into an automatic submission.
