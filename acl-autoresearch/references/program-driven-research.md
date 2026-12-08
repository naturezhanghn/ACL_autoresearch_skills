# Program-Driven Fixed-Budget Research

Use this optional mode for model-level research where a single GPU, one
editable training file, one fixed evaluation harness, and one wall-clock budget
make rapid experiments comparable. It is an adaptation of the protocol in
`karpathy/autoresearch` (README states MIT); no nanochat training code, data,
weights, or notebook is copied into this skill.

This is not the default ACL pipeline. Use the standard experiment contract for
dataset construction, annotation studies, multi-metric evaluations, and papers
whose contribution is not a model-training improvement.

## 1. Source audit and integration decisions

Every file in the upstream repository was read before deciding what to reuse.

| Upstream file | What it contributes | Decision |
| --- | --- | --- |
| `README.md` | Fixed-budget, single-file autonomous research idea | Keep the protocol as this reference; do not copy the narrative |
| `program.md` | Human-owned research-org instructions | Adapt into `assets/program.md.template` |
| `train.py` | The one file the agent edits | Represent as `editable_paths`; project supplies the actual file |
| `prepare.py` | Fixed data, tokenizer, dataloader, and evaluation harness | Represent as `readonly_paths`; do not copy the nanochat harness |
| `analysis.ipynb` | Progress and keep-rate analysis of `results.tsv` | Use `evals_analyzer.py` and `acl-paper-figures`; do not ship a fixed notebook |
| `pyproject.toml` | Project dependencies | Keep project-specific; never install packages inside an iteration |
| `uv.lock` | Reproducible dependency lock | Keep project-specific; record the lock hash in provenance when used |
| `.gitignore` | Keeps `results.tsv` and generated runs out of commits | Document the policy; the loop already keeps its ledger under `run_dir` |
| `.python-version` | Local Python pin | Keep project-specific |
| `progress.png` | Teaser image | Do not copy; use the project's own figure workflow |

## 2. When to use it

Use this mode only when all of the following are true:

- the experiment runs on one visible GPU or a comparably bounded device;
- the primary metric has a fixed evaluator and a known direction;
- the training or inference budget is a fixed wall-clock duration;
- the agent's edit surface is one file or a small explicit list;
- the data and evaluation harness can remain read-only;
- the metric is a search signal, not yet a paper claim.

Do not use it when the main work is corpus construction, annotation, human
evaluation, multi-task benchmarking, or a claim that needs several independent
metrics. Use the ordinary bounded experiment loop instead.

## 3. Human-owned program

Start from `assets/program.md.template`. The human owns the program file; the
agent reads it and must not modify it during an iteration. The program records:

- run identity and approved time/iteration budget;
- editable and read-only files;
- metric, direction, and acceptance evidence;
- baseline rule, keep/discard rule, and complexity rule;
- crash handling and stop conditions;
- handoff requirements for the paper.

The program is context, not an executable permission. The machine contract
below is the enforced subset.

## 4. Machine-enforced contract

Start from `assets/program-driven-contract.example.yaml` and validate it:

```bash
python3 scripts/experiment_contract.py validate \
  --contract program-driven-contract.yaml --require-holdout
```

The relevant fields extend the standard contract:

```yaml
program_file: program.md
editable_paths:
  - train.py
readonly_paths:
  - prepare.py
  - eval.py
  - data/
fixed_budget_seconds: 300
budget_tolerance_seconds: 30
search_metric: val_bpb
acceptance_metric: heldout_val_bpb
direction: lower_is_better
verify: python3 train.py
holdout_verify: python3 eval_holdout.py
metric_regex: 'val_bpb:\s*([0-9.]+)'
iterations: 100
min_delta: 0.0005
```

- `scope` and `editable_paths` are aliases; use one, not both.
- `readonly_paths` are checked against every tracked and untracked change.
- `program_file` is treated as read-only during the loop.
- `fixed_budget_seconds` makes successful runs comparable. The measured verify
  duration must fall inside `fixed_budget_seconds ± budget_tolerance_seconds`;
  a run that is much shorter or longer is reverted as `budget-error`. The timer
  covers the whole verify process, including startup and evaluation, so set the
  tolerance to cover that overhead.
- `holdout_verify` is separate acceptance evidence and is never used to choose
  a change.

## 5. Loop

```text
baseline
-> one scoped edit
-> fixed-budget verify
-> parse metric
-> guard checks
-> keep if the gain clears min_delta, otherwise revert
-> record results.tsv
-> repeat inside the approved budget
-> independent holdout
-> analysis and paper handoff
```

Commands:

```bash
python3 scripts/metric_loop.py init \
  --config program-driven-contract.yaml --run-dir logs/program-loop-001

python3 scripts/metric_loop.py run-iteration \
  --run-dir logs/program-loop-001 --description "change one mechanism"

python3 scripts/metric_loop.py finalize --run-dir logs/program-loop-001
python3 scripts/metric_loop.py summary --run-dir logs/program-loop-001
python3 scripts/evals_analyzer.py analyze \
  --tsv logs/program-loop-001/results.tsv
```

`metric_loop.py` keeps a failed experiment in Git history through `git revert`
and never rewrites history. The canonical ledger is
`logs/program-loop-001/results.tsv`; do not hand-edit it.

## 6. Keep, discard, and simplify

- Establish the unmodified baseline first.
- Keep only a real metric gain above `min_delta`.
- Prefer a simpler patch when the metric is equal or the gain is negligible.
- Treat a crash as a recorded outcome, not as a result.
- Do not add packages, change the evaluator, change the split, or change the
  budget during a run.
- Do not report a search-metric gain as a paper claim until the holdout,
  statistical, citation, and page gates pass.

## 7. Handoff to the ACL paper

The accepted program runs become evidence only after:

1. `metric_loop.py finalize` records the independent holdout;
2. `scientific_regression.py compare` checks metric and protocol invariants;
3. `acl-paper-figures` renders the progress or comparison figure from the saved
   ledger;
4. the claim map links the result to a body table or figure;
5. `acl-paper-refinement` runs the claim, citation, appendix, page, and ARR
   readiness gates.

The program loop is a research accelerator, not a submission action. It never
pushes a branch, publishes an artifact, or contacts a venue.
