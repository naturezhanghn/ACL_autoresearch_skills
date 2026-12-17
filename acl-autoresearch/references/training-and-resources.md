# Choose resources and bound the experiment

Use the lightest intervention that distinguishes the competing predictions. A fixed checkpoint and matched inference prompts can settle a measurement question. For a learning claim, demonstrate that the proposed change helps beyond a strong, intact comparator under a matched budget.

## Discover what is available

1. Identify the required modality, languages, data licence, acceptable export scope, context, latency, precision and scoring interface. Check what the user has already provided, including local guides, models, environments and spending limits. Separate data access from redistribution and permission to send data to a hosted service. Prefer local processing for restricted inputs.
2. In the **selected environment**, use installed metadata and the model's release card. Supply local directories via environment variables or a private external configuration. Use public aliases in the project. Never put an access token, personal path, API address or private service configuration into a prompt, committed file, printed traceback or release. Keep separate environments when tokenizer, CUDA or framework versions disagree. Pin the exact commit, package versions, data revision, chat template and inference configuration. Keep a record of any local patch.
3. Inventory with only the options that apply. `ACL_MODEL_DIR` points to one complete model directory, `TRAIN_SOURCE` to a reviewed Git checkout, and `PROJECT` to the experiment. Run from the installed `acl-autoresearch` directory. Set these variables in the calling environment. Change aliases for other candidates. These commands never install software.

```bash
mkdir -p "$PROJECT/logs"
python scripts/resource_probe.py --checkpoint candidate=ACL_MODEL_DIR \
  --source trainer=TRAIN_SOURCE > "$PROJECT/logs/resources.json"
nvidia-smi --query-gpu=index,name,memory.free,utilization.gpu --format=csv
```

The probe inspects metadata, Git HEAD, shard presence and the beginning of a safetensors header. A successful probe does not guarantee loadability. For a hub cache with symlinks outside a snapshot, use a materialized snapshot for the strict probe or verify the hub revision and actual blobs independently. Respect scheduler visibility and existing users. Never free another process's memory. Reserve per-worker memory before launch. A laptop or a CPU-only smoke test has a different execution scope from multi-GPU training.

For a hosted service, populate the environment variable names in [the provider example](../assets/provider-probe.example.yaml) from a trusted private source. Read only the fields needed, in memory. Validate the destination and its API compatibility before applying a credential. Run `python scripts/provider_probe.py check --config assets/provider-probe.example.yaml` for a static check. Only after reserving one request per listed provider and its token/cost allowance, add `--live` to send a fixed probe without study data. A text response establishes connectivity. Verify reported model identity, structured-output behavior, tokenizer, rate limits, filtering and task fit separately. Never silently substitute a model. Record unresolved aliases and unknown charges.

## Select an implementation

| Study | Useful starting point | Minimal test and fair comparison |
|---|---|---|
| Prompt, decoding or translation | Local inference with the documented task class and release template, or a compatible hosted model | Test the prompt, padding, generation stop, maximum length, truncation and parser on separate development cases. Compare an ordinary baseline, an intervention and a matched placebo. For a dedicated translation model verify source and target languages and preserve documents. |
| Supervised adaptation or parameter-efficient tuning | [TRL](https://github.com/huggingface/trl) with PEFT, [ms-swift](https://github.com/modelscope/ms-swift) or [LlamaFactory](https://github.com/hiyouga/LLaMA-Factory) according to model and trainer support | Verify the loader against the actual architecture. Decode one collated batch, inspect the supervised tokens, trainable parameter set, step count and gradients. Compare frozen, a tuned intact baseline, the candidate, and one-factor removals. Two front ends on one checkpoint do not provide two model families. |
| Preference learning | Pairwise training in a compatible trainer, [verl](https://github.com/verl-project/verl) for a justified rollout or distributed study | Check reward signs, invariance to padding, group IDs, zero-variance groups and reward hacking on a CPU fixture. Test a bounded rollout, replay, checkpoint and restart before scaling. Hold prompts, number of draws, output-token budget, model access and evaluator fixed. Include an SFT reference. Unit tests alone cannot establish RL performance. |
| Small-model learning dynamics | [MiniMind](https://github.com/jingyaogong/minimind) or a small architecture in the selected trainer | Preserve the initialization. Compare pretraining then SFT against direct SFT and an exposure-matched alternative. Match tokens and document ordering. Record runs that did not converge. |
| Image or audio | [MiniMind-V](https://github.com/jingyaogong/minimind-v), [MiniMind-O](https://github.com/jingyaogong/minimind-o) or the task's native processor | Confirm modalities against the pinned revision. Verify image or audio features, mask, projector gradients, sample pairing and loader. Compare aligned, modality removed and modality shuffled with the same text and evaluation IDs. A projection test cannot establish perception quality. |

If a dependency is missing and download is authorized, resolve the official project, licence and pinned revision. Check disk and expected bytes, complete a checksum verification and isolate the environment. Inspect executable code before running it. Revalidate current documentation when a guide describes a different release. Keep the data acquisition and model selection reproducible without redistributing restricted assets.

## Plan before running a framework

State which effect the available observations could distinguish. For a paired accuracy study on independent items and fixed systems, [plan the independent sample and compare costs](../../acl-paper-figures/references/paired-accuracy-budget.md). For clustered endpoints or uncertainty across training runs, budget and simulate at those levels.

Before choosing a schedule, fill in the [comparison worksheet](comparison-budgets.md) when information or cost may differ. Count training, validation and screening labels, choice of tuning set, number of search trials, expert effort and reusable preprocessing. Distinguish first use from later runs. Give the intact comparator the same accessible evidence. A second baseline can spend its validation labels on training under a precommitted rule. See [what changed in published comparisons](resource-and-evaluation-lessons.md).

Write down what will be decided, by which evidence and at which budget. Register every arm, including the full system and an intact baseline. Select one primary comparison and population. State the alternative explanation each ablation can distinguish. Explain any unequal information or cost. Hold all other factors fixed, including tuning opportunities. If changes interact, add the corresponding factorial cells or narrow the claim. Select models by the question and their eligibility, never by inspecting the final scores.

- **Budget the whole study.** Name search, pilot, failed attempts, training, evaluation, review and confirmation separately. For fixed updates, preallocate `fits = fitted arms × seeds`. Bound padded training positions by `(fits × updates + reserved pilot updates) × effective batch × maximum length`. Count GPUs times allocated seconds including evaluation and overhead. Reserve storage, input/output tokens, calls, retries and currency when applicable. Keep launch overhead outside a trainer-only stopwatch visible. A peak is the maximum across sequential jobs. For concurrent jobs, add the overlapping memory and allocated device time. Two cards do not double a fixed budget.
- **Match the work.** Same seed within an arm pair, identical examples and input order, common initialization where possible, same optimizer and schedule, evaluation and selection rules. Rotate order across seeds. Track non-padding and supervised tokens as well as padded slots. Equal steps need not imply equal FLOPs. For time claims distinguish fixed elapsed time from fixed work. Repeat a baseline to estimate noise. A second card can test a replication or an independent rival within the same reservation.
- **Protect confirmation.** Split by parent before augmentation. Keep gold labels out of prompts, selection, feature construction and live logs. Use development data for loader, parser and optimization checks. A previously viewed test set remains exploratory after a redesign. For transfer, pin both the new population and the new checkpoint before viewing their outcomes.
- **Stop conditions.** Check masks, optimizer progress, tails of the loss distribution, memory, clipping, parsing and precise save/reload. On a discrepancy, hold further training. Match evaluation mode, dtype, autocast wrappers, hooks, batch/padding/positions, adapter configuration and model identity. Compare per-example score vectors on identical inputs before and after reload. Disable adapters to verify the frozen reference. Preserve failures with their cost. Never choose a run because its metric is better after an undocumented retry.
- **Interpretation.** A benefit over a damaged shuffle can coexist with no gain over frozen. Report the intact comparison, the matched training comparison and the diagnostic ablation. Keep per-seed differences and sample dispersion. A bootstrap over examples for these fits excludes variation from future training runs. If a control condition must be preserved, justify its noninferiority margin and decision criterion before measurement.

For generic jobs, keep a budget file with keys such as `max_api_calls`, `max_total_tokens`, `max_cost_usd`, `max_gpu_hours` and `max_peak_memory_mib`. Both the usage and next-job files use the corresponding keys without `max_`, including zeroes. Update a single protected ledger before simultaneous launches. Unknown billing is unresolved. Without a reliable price, use explicit quantity limits and state why no dollar total was computed. The checker performs arithmetic on the supplied values. A scheduler or client must enforce reservations and process limits.

```bash
python scripts/budget_guard.py check --budget "$PROJECT/budget.json" \
  --usage "$PROJECT/logs/usage.json" --reserve "$PROJECT/next-job.json"
```

Exit 0 means under the warning threshold, 1 is a warning within limits, and 3 blocks exceeding a limit or missing usage. Input errors also require correction. Count timeouts and transport failures conservatively even if the provider reports no usage.

## Runnable example for a two-option diagnostic

Use this route only for a binary chat classifier with two one-token labels. Modify the [example plan](../assets/trl-binary.example.yaml) in your project before freezing. Set the question, prompts, data description, family, model tier when known, primary dataset, thresholds with a reason, seeds and budget. Match `mapping_study.populations[].name` to the actual evaluation rows. `original_total` counts original items eligible **before** expanding them to two prompts. The two thresholds are illustrative, never a conference standard.

The example fits a balanced option order, removes balancing while retaining correct labels, then separately permutes gold within source and order while retaining balancing. The frozen base has no updates. Nine fits × 48 updates plus six pilot updates at effective batch 16 and length 128 bound training to 438 updates and 897,024 padded positions. Nine timeouts × 400 seconds plus a 480-second pilot and a 1,320-second evaluation reserve 5,400 seconds on one GPU. A 52 GiB per-device cap and zero API calls apply. Change all derived limits together. Sizing these against your local hardware is part of design.

1. Use three UTF-8 JSONL files in `$PROJECT/data` named `train.jsonl`, `dev.jsonl` and `evaluation.jsonl`. Each row needs nonempty string fields `id`, `text`, `group`, `source` and integer `gold` (0 or 1). Each evaluation row also needs `dataset`. Use unique IDs per file, group related texts together and check semantic overlap independently. Training uses the first `effective_batch × updates` rows in the supplied order. Freeze the order or a stratified sample before fitting.
2. The example requires a local, reviewed safetensors causal model with a supported chat template, single-token A and B, distinct padding and EOS, a compatible BF16 GPU, PyTorch, Transformers, PEFT, Accelerate, Datasets and TRL with SFTTrainer, PyYAML and NumPy. Test in the chosen isolated environment. The driver does not enable remote model code or use a hosted service.
3. Set `ACL_MODEL_DIR` and `CUDA_VISIBLE_DEVICES` in the caller. Use one allocated GPU. The CPU inspection hashes model and input files and checks both mappings without reporting evaluation labels or scores. Inspect the clipping and duplicate counts before allocation. Input truncation is opt-in. The driver checks for overlap after tokenization. It is the researcher's responsibility to check semantic label mappings, licenses and parent IDs.

```bash
python scripts/trl_binary.py --inspect "$PROJECT" --spec "$PROJECT/plan.yaml" \
  > "$PROJECT/logs/inspection.json"
python scripts/training_plan.py freeze --spec "$PROJECT/plan.yaml" \
  --inputs "$PROJECT/logs/inspection.json" --out "$PROJECT/logs/training_plan.json"
python scripts/training_run.py --root "$PROJECT" --stage schedule
```

Between scheduling and the pilot, [register the actual population](population.md) when using the collection's split scanner. Use `projection: binary_order` for this two-view driver. The job runner rechecks registered inputs before and after every launch. Use local equivalents for formats outside the scanner's scope.

```bash
python scripts/training_run.py --root "$PROJECT" --driver scripts/trl_binary.py --stage pilot
```

Review the pilot receipt and `logs/training_jobs/job-000/trace.json`. Confirm the number, length, order and supervision of examples. Check for non-finite loss, input collisions or changes in task interpretation. The local driver verifies gradients, adapter off/on behavior and equality of reloaded decision scores. The wrapper only launches the explicitly selected Python driver after matching its digest. It rotates arms, runs sequentially and enforces process timeouts. It stops on a changed trace, incomplete job, unpaired fit, abnormal exit or budget violation. It cannot police the internals of a different driver. Do not delete a partial job to retry. Account for the cost and register a recovery under a new plan.

```bash
python scripts/training_run.py --root "$PROJECT" --driver scripts/trl_binary.py --stage fit
python scripts/training_run.py --root "$PROJECT" --driver scripts/trl_binary.py --stage evaluation
python scripts/training_plan.py audit --root "$PROJECT" \
  --frozen "$PROJECT/logs/training_plan.json" --ledger "$PROJECT/logs/training_ledger.json"
python scripts/mapping_report.py --root "$PROJECT"
python scripts/check_scientific_scale.py audit-idea --idea-dir "$PROJECT" \
  --output "$PROJECT/logs/scientific_scale_gate.json"
```

The export creates a **new** `logs/experiment_matrix.json` and `results/mapping`. Keep one active matrix. `scores.json` has matched condition scores, differences and intervals. `effects.json` adds numbers correct, tied logits, variation by seed, tie sensitivity, clipping and reasons if the criterion fails. The gate recomputes the effects. Inference is restricted to A and B, with A chosen on an exact tie. Alternative checks prefer B or award half credit. They cannot establish general free-generation behavior.

For the registered primary dataset, the primary effect against **both** fixed and frozen must be positive in every measured seed. Each lower endpoint of the paired 95% item-cluster interval for the seed mean must exceed `min_primary_gain_pp` on the focal condition and exceed negative `max_control_loss_pp` on the protected condition. Positive focal direction must survive the alternative tie rule. Reversal of either contrast under B ties precludes success. Report all datasets, including any contrary outcomes. A process or evidence `PASS` can coexist with `meets_criterion: false`. Use the observed trade-off, restrict the claim or collect the next decisive evidence. Do not relabel the control as primary.

### Confirm with the same fitted models

If a contrast emerged after inspecting a result, mark it as exploratory. A new test should state what could refute it, include every relevant fit and preserve the original settings. Before the new outcomes exist, bind the new sample and its inclusion rules to the prior data and to the actual saved model hashes. Use a separate evaluation ledger. Check old train, development and evaluation inputs for duplicated content and shared parents. If the new dataset omits identifiers needed for those checks, state what remains unknown. Never describe reuse of a public corpus as proof that a model has never seen it.

For example, a short-review follow-up could take the first eligible review per movie in a fixed hash order. Require both prompts to fit every tokenizer. Define cap, minimum number of distinct movies and exclusion order before observing scores. Count over-length reviews, repeated films and administrative subsampling separately. Keep a frozen base and every adaptation. With 1,200 titles, two orders, three training arms and three seeds, that is `1,200 × 2 × (1 + 3 × 3) = 24,000` predictions per checkpoint, plus separately budgeted reload probes. Reusing one base prediction in several paired comparisons does not multiply the independent sample size.

Resample the movies, preserving all paired differences. Show the direct and reversed contrasts for each seed, including the intact comparator. Recheck tie handling and [output failures](result-replay.md#could-output-failures-change-the-interpretation). Keep the new decision separate from the source study. A narrow selection changes the target population, even if a directional test succeeds.

## Another trainer or task

Adapt [the generic matched plan](../assets/training-plan.example.yaml) to a different trainer. Freeze it with `training_plan.py freeze --spec … --out …` before running. Use the selected framework's own pinned CLI and scheduler. Supply the ledger to `training_plan.py audit`. For the external-ledger route the step and token caps cover fitted arms. Pilot updates are bounded separately by `overhead.pilot_updates`. Record the pilot token cost and apply a study-wide guard for any combined cap. Include pilot, failed attempts, loading, validation and testing in measured overhead.

- The ledger records `plan_sha256` from the frozen summary, `data_sha256`, `evaluator_sha256`, `reference`, `pilot`, `fits`, `evaluation` and `overhead`. Each pilot, fit and evaluation needs its own project-relative `trace` and `trace_sha256`. Retain raw logs privately. Trace hashes establish file identity. Independently inspect recorded commands, attempted jobs, checkpoints and measurements.
- The pilot supplies `healthy`, `reload_verified` and `updates`. Each fit supplies `arm`, `seed`, `recipe`, `factors`, `input_order_sha256`, `initial_state_sha256`, `checkpoint_sha256`, `updates`, `training_tokens`, `wall_seconds` and `peak_memory_mib`. Evaluation supplies `arms` in reference, candidate, then removal order, `seeds` and `predictions_sha256`. For exact-label paired replay add `labels_sha256` and `output_fields` mapping arms to columns. Overhead supplies `gpu_hours`, `wall_seconds`, `peak_memory_mib` and `api_calls`.
- To use the local wrapper with another offline Python driver, freeze `execution` with its hash and pilot/evaluation timeouts. The driver runs from the project root with `--request FILE --trace FILE`. Echo the scheduled fields, add measured `peak_memory_mib` and `api_calls`, and the stage fields above. Include pilot `training_tokens` and relative file names `predictions` and `labels` for the evaluation. The wrapper builds the ledger from job receipts. See [the driver](../scripts/trl_binary.py) and [subprocess tests](../tests/test_training_run.py).
- Link `training_evidence.frozen` and `training_evidence.ledger` in the matrix for supported trained exact-label comparisons. Training-specific matched-seed replay presently covers this categorical setting. For an unsupported estimator, keep the training audit alongside an independent task-specific reanalysis and document the limit. See [result replay](result-replay.md).
