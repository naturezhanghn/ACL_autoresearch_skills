# Worktree Lab for Fork-and-Flush Research

`scripts/worktree_lab.py` prepares isolated Git worktrees for parallel
fresh-context experiments. It manages Git topology and manifests only. The agent
must provide fresh-context workers and must not let branches share private
reasoning or an evaluation set.

## When to Use

- a metric loop has plateaued;
- a pilot needs several genuinely different implementations;
- compute can run branches in parallel;
- each branch can be evaluated under the same frozen protocol.

Do not use it to parallelize the final paper writer, citation audit, or human
approval gate.

## Create a Round

Check whether a round is due first:

```bash
python3 scripts/worktree_lab.py schedule \
  --iterations 30 \
  --current-iteration 10 \
  --last-fork-iteration 0 \
  --iterations-since-keep 0
```

The schedule uses the 33%/66% points for budgets of at least 12 iterations,
50% for smaller budgets, and an early trigger after five iterations without a
keep. The branch budget is approximately 6% of the total loop budget, with a
minimum of two iterations.

Pass `--base <incumbent-commit>` when the best evidence state is not `HEAD`.
Do not fork from an unverified candidate merely because it is the latest commit.

```bash
python3 scripts/worktree_lab.py create \
  --repo /path/to/repo \
  --root logs/fork-round-01 \
  --count 4 \
  --guided-fraction 0.5 \
  --iteration-budget 30 \
  --round-trigger scheduled \
  --split-hash "$SPLIT_HASH" \
  --evaluator-hash "$EVALUATOR_HASH" \
  --seed 13 \
  --assignment "replace scalar pooling with typed token routing" \
  --assignment "add an auxiliary retrieval objective" \
  --goal "improve held-out macro-F1" \
  --metric "heldout_macro_f1" \
  --direction higher_is_better
```

The script creates:

```text
fork-round-01/
├── manifest.json
├── _briefs/
│   ├── branch-01.md
│   └── ...
├── branch-01/       # git worktree
├── branch-02/
└── ...
```

Default split is two guided and two random branches. Random branches receive
only the task and repository artifacts. Guided branches receive exactly one
assigned experiment each.

The manifest records the frozen split hash, evaluator hash, seed, total
iteration budget, branch budget, and round trigger. A branch without those
fields is a manual exploratory round, not acceptance evidence.

## Worker Contract

For every branch, start a fresh agent context with:

- the brief path;
- the worktree path;
- the frozen data split and evaluation commands;
- the incumbent metric and results TSV;
- a branch-local iteration budget.

Do not provide:

- the leader's prior hypotheses or plan;
- another branch's hidden reasoning;
- test or holdout data for tuning;
- production credentials.

Each worker should run `metric_loop.py` inside its worktree and report:

```bash
python3 scripts/worktree_lab.py record \
  --manifest logs/fork-round-01/manifest.json \
  --branch-id branch-01 \
  --metric 0.684 \
  --commit <best-kept-commit> \
  --status keep \
  --notes "two keeps; Guard passed"
```

## Select

```bash
python3 scripts/worktree_lab.py select \
  --manifest logs/fork-round-01/manifest.json
```

Selection writes `winner.json`. It does not merge or delete anything. A human or
the main agent reviews the winner, confirms identical evaluation conditions, and
then merges the winning commits explicitly.

## Mandatory Equivalence Checks

Before comparing branches:

- same baseline commit;
- same train/dev/test or held-out split;
- same seeds and evaluation script;
- same model and data budget;
- same stop rule;
- same Guard;
- same split and evaluator hashes recorded in the manifest;
- no branch edits the evaluator;
- no branch sees another branch's score before final selection.

If a branch cannot satisfy these, mark it `blocked`; do not include it in
selection.

## Safety

The helper never pushes, publishes, deploys, merges, or removes worktrees. Git
branches and worktrees should be removed only after a separate explicit cleanup
decision. The final paper and submission always remain human-gated.
