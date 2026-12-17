# When a validation set changes the preferred method

A worked example for the [budget worksheet](comparison-budgets.md). Choose a study-specific design for new work. This is a diagnostic on one dataset and one prototype classifier, inspired by [the validation-label question in Zhu et al.](https://aclanthology.org/2023.acl-long.796.pdf#page=6).

## Ask two questions

1. With fixed training and validation pools, does adding a weakly labeled class prototype help?
2. If we have paid for both clean pools, could a simpler system do better by training on all those labels?

A positive answer to the first question can coexist with a positive answer to the second. Include both alternatives before starting.

## Freeze the information and work

- **Data.** [BANKING77 by Casanueva et al.](https://aclanthology.org/2020.nlp4convai-1.5/) from [the public release](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data), CC BY 4.0. Normalize with NFKC, case folding and joined word tokens. Retain the first of each normalized training key, leaving 9,972 of 10,003 rows. Primary evaluation removes 25 train-key collisions from 3,080 test cases. Preserve the remaining 3,055 cases and group them by 3,051 text keys. Repeat with all official cases. Near paraphrases can remain.
- **Information.** All methods know the 77 category names. Five disjoint draws in a fixed hash order each receive A and B, two pools of 154 clean labels. This costs 308 accessible labeled examples per draw and 1,540 distinct examples across the study. For refitting, list B in both validation and training, charging each label once. Fit both TF-IDF vocabularies on training inputs alone. Reserve the remaining 8,432 training inputs as a shared pool with no gold access. Use similarity to category names to assign 5,957 pseudo-labels above common score and margin cutoffs.
- **Method.** Combine word unigrams and bigrams with within-word character 3–5 grams. For each representation sum similarity to the normalized clean class centroid, half the similarity to the class name and, in the weak arm, half the similarity to the pseudo-labeled centroid. The shuffled condition permutes those pseudo-labels while retaining their counts. A missing class centroid contributes zero. Select the weight on the character representation from 0.50, 0.25 and 0.75 using B, in that tie order. Fixed methods use 0.50. A separate reference scores category names alone.
- **Allocation.** Five selected arms × three configurations × five draws give 75 trials. Eight arms × five draws × 3,080 test cases give 123,200 scored cases. These include repeated items and a deterministic reference. Reuse the predictions for both test populations. No gradient steps, GPU time, manual screening or API calls. Allow 900 CPU seconds for the study and independently for the statistical audit. Run on one numerical thread. Stop on a mismatch, nonfinite value, incomplete output or exceeded limit. Save choices and predictions before reading test outcomes.
- **Decision.** Predeclare a comparison with the intact clean arm and another with direct training. For a practical advantage in this exercise require positive differences in each of the five draws and both lower 95% endpoints above 0.50 macro-F1 points. This floor was chosen for the exercise. Estimate uncertainty by resampling normalized texts 2,000 times. Recompute the 77-class macro-F1 within every draw for every arm, then average the paired differences across the five fitted samples. This conditions on these fits. It does not quantify variation across future training sets.

## Observe the reversal

| Arm | Final gold fit | Selection | Macro-F1 on 3,055 cases |
|---|---|---|---:|
| Category names | None | Fixed | 45.95 |
| Clean, fixed | A | Fixed | 46.82 |
| Clean, selected | A | B | 46.41 |
| Shuffled pseudo-labels | A | B | 45.91 |
| Weak, selected | A | B | 52.53 |
| Clean, direct | A + B | Fixed | 58.72 |
| Clean, refit | A + B | B | 58.64 |
| Weak, refit | A + B | B | 59.24 |

The selected weak arm exceeded its clean counterpart by **6.12** points [5.42, 6.81] and the shuffled arm by **6.62** [5.95, 7.28]. Yet it trailed direct clean training by **6.19** points, with a signed interval of [−6.97, −5.43]. All five draws had these directions. On the official split the difference from direct training was −6.26. The practical advantage criterion failed.

After refitting both selected methods with A and B, the weak-minus-clean difference was +0.61 [−0.08, 1.25]. The exploratory change in that contrast was −5.51 [−6.16, −4.81]. Fitting on the labels used for validation invalidates B as a final estimate. Here both methods are evaluated on the separate test population.

One possible explanation is class coverage. Of 385 class-by-draw pairs, 44 had no gold examples in A. Those pairs contributed 2.40 of the original 6.12 points of improvement, using the full confusion counts. This analysis followed inspection of the outcomes. To study the mechanism, register a new comparison controlling coverage separately from the number of labels, and charge any oracle used to balance classes.

**A defensible conclusion.** The weak prototypes improved the classifier on a fixed clean split. With the same 308 clean labels, direct fitting performed better than reserving half for validation. After using all labels to refit both methods, the remaining effect was uncertain. These observations are specific to this simple classifier, dataset and annotation regime.
