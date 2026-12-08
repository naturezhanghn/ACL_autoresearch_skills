# Selective Answering And Learned Selectors

Use this reference for confidence gating, abstention, release policies,
calibration, learned selectors, LoRA rerankers, or train-only data flywheels.
For coverage and inherited-annotation definitions, read
[cultural-qa.md](cultural-qa.md) first when the paper uses an inherited
human-answer corpus.

## Baseline Order

Do not begin with training. First establish:

1. matched-coverage single-model confidence;
2. a risk-targeted threshold at the same all-item risk;
3. the strongest two-view or fixed-constituent policy;
4. dev-selected threshold stability;
5. cost per call and the break-even penalty.

A training section is justified by a measured decision gap, not by the presence
of a GPU.

## Learned-Selector Protocol

1. Build train-only candidate pairs; keep question or document IDs disjoint
   across splits.
2. Score complete train/dev/test splits with the frozen reranker.
3. Fit a lightweight selector on train, choose its threshold on dev, and read
   test once.
4. If the lightweight selector fails the promotion gate, record the negative
   result and stop.
5. Only then fine-tune a reranker with LoRA.
6. Merge or export the adapter, score dev, freeze one threshold, and score test
   once.

## LoRA Recipe For A Generative Reranker

When the project uses an ms-swift generative reranker, one starting
configuration is:

```text
--task_type generative_reranker
--loss_type listwise_reranker
--tuner_type lora
--lora_rank 16 --lora_alpha 32 --lora_dropout 0.05
--target_modules all-linear
--split_dataset_ratio 0
```

Use the full train and dev files, check the actual token distribution before
setting `--max_length`, and evaluate dev separately with the project's own
scorer. Verify the flags against the installed ms-swift version. For a model
that exposes a yes/no logit difference, use that score rather than generated
prose.

## Candidate Reranker Versus Release Selector

Keep the two learning targets distinct:

- **Candidate reranker**: learns which displayed candidate is correct. A
  listwise model may score absent candidates well and still fail top-1
  selection.
- **Release selector**: learns whether the current answer should be released
  from view agreement, confidence, candidate support, language, and other
  observable state.

A lower-coverage, higher-accuracy operating point is a trade-off, not a
replacement, unless it clears the stated coverage or utility constraint.

## Data Flywheel

A flywheel is a controlled train-only loop, not a way to reuse test errors.

1. Mine train-only candidate errors and hard negatives from saved scores.
2. Add one view at a time:
   - hard negatives ranked by a frozen selector;
   - train-only one-position present/absent lists;
   - language-balanced sampling.
3. Train the lightweight selector before LoRA.
4. Freeze one dev threshold and evaluate the complete test once.
5. Compare with the strongest empirical policy at matched coverage or utility.
6. Re-run the review panel.
7. Convert each concern into new evidence or a narrower claim.

Invariants:

- no test gold in training, hard-negative construction, or threshold selection;
- no synthesized answers merely to increase volume;
- no view forced into a trainer when it cannot represent all-negative lists;
- every round records train-view counts, dev threshold, test result, review
  scores, and keep/discard decision;
- a negative round cannot be presented as a successful method.

## Dense-View Augmentation Gate

A second retriever or dense view is a new policy, not a free relabel of the
original gate. Predeclare its candidate set, freeze one threshold on dev, and
read test once. Report:

- coverage, accuracy/agreement, all-item risk, answered-item risk, and utility;
- matched-coverage and matched-utility comparisons to the original policy;
- paired question-ID or item-level intervals;
- model-call count and the per-call cost crossover;
- leave-one-view-out utility and threshold sensitivity;
- parse/truncation rates and language/region slices.

If group-conditional calibration does not improve the worst-group risk, keep the
global threshold and report the negative diagnostic. A representative dense-view
run may improve both coverage and agreement yet reverse its advantage at a small
per-call penalty; report that trade-off instead of calling the extension free.

## Promotion Gate

Promote a learned policy only when the complete test shows a matched-coverage or
matched-utility gain with a paired interval excluding zero and no language,
region, or source slice collapse.

Required artifacts:

- exact train/dev/test counts;
- frozen candidate set and threshold;
- adapter checkpoint and merged-model path;
- LoRA target modules, rank, learning rate, and effective batch size;
- per-split score files;
- parse, length, retry, latency, and GPU-memory accounting;
- final keep/discard decision.

If the learned selector does not clear the gate, the paper keeps the simpler
policy and reports the negative result where it supports the contribution.
