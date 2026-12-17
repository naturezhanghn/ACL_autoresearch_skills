# Can the evaluation budget answer the question?

Use before collecting outcomes. This optional planner is for **one binary correctness decision per independent item per fixed system**. The original labels can be multiclass. The endpoint must be accuracy. All systems answer the same items. Freeze any parser, tie rule and failure policy. Common participants, documents, repeated prompts, translations or multiple fits can invalidate the independence assumption.

## Decide what is worth detecting

Specify the smallest plausible positive change worth designing for in percentage points. Choose a range of discordance probabilities from independent prior evidence or a pilot, with the source and uncertainty. Discordance is the fraction of items where exactly one method is correct. Two different wrong answers are concordant for this purpose. Do not plug a finished study's observed effect into a post hoc power argument. Use its effect interval.

From the installed `acl-paper-figures` directory, with NumPy and SciPy available, try the [example](../assets/paired-accuracy.example.json). Copy it to the project and replace the assumptions.

```bash
python scripts/plan_paired_accuracy.py --plan assets/paired-accuracy.example.json
```

- `grid` lists candidate counts of independent items. The script evaluates those options only. `caps`, `fixed` and `per_item` must have identical cost keys. Include pilot jobs, scoring, tuning and failure allowances. Predict a shared candidate once when comparing it to multiple rivals. Record measurement time and labor. Use the [comparison worksheet](../../acl-autoresearch/references/comparison-budgets.md) for budgets by arm.
- `gain_pp` is the true difference assumed under the planning alternative. Each `discordance` value is a probability between the gain as a fraction and one. The script plans a test against **zero difference**, not against a nonzero margin. It cannot establish equivalence or noninferiority.
- An exit code of 0 selects the smallest listed feasible count. Exit 3 means no listed count reaches the target within the stated caps under the lower-bound calculation. Inspect cost and power separately. This can mean the bounds are conservative, the grid is too coarse or the study needs more information. Consider a sharper question, a more precise measure, more independent cases or an exploratory designation. Exit 2 indicates invalid input. Respect the actual expenditure limits.
- For dialogue turns, participant ratings or prompt variants, plan a cluster simulation preserving cluster sizes and dependence. For corpus BLEU and macro-F1 recompute the entire estimator. For variable fits, model training variance separately. Validate false-positive rates and expected precision under the design that will actually be run. Repeated looks require a separate sequential design.

## Calculation and independent check

For n independent identically distributed items, let q be the discordance probability and d the assumed accuracy difference as a fraction. The count of discordant items M is binomial with n trials and probability q. Given M, candidate wins are binomial with M trials and probability (q + d) / (2q). Under equal accuracy this probability is 1/2. The planner finds the upper rejection region of the exact two-sided McNemar test at the Bonferroni-adjusted level and averages over M. A wrong-direction rejection never counts toward power. See the [exact test definition](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html) and the [binomial test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html).

Each primary comparison uses its least favorable **listed** probability. For the probability that all comparisons reject in the correct direction, subtract the sum of marginal failure probabilities from one and floor at zero. This union bound allows dependence between comparisons. It is conditional on the assumptions. It cannot guarantee power under an unlisted distribution.

In the example, predicting a candidate and two comparators on 3,000 documents costs 9,300 predictions including the pilot, 1,900 GPU seconds and 3,000 annotations. The joint power lower bound is 0.841, compared with 0.614 for 2,000 documents. These are illustrative reserves for a synthetic design.

An independent simulation shared a candidate with accuracy 0.80. The two comparators were conditionally independent given candidate correctness. Discordance probabilities were 0.25 and 0.20, with gains of 3 and 4 percentage points. At 3,000 items, 100,000 simulated studies gave 0.84134 joint success. Under equal accuracy, at least one false two-sided rejection occurred in 4.39% of studies. Repeating each item four times and treating those copies as independent raised that frequency to **43.59%**. This example explains why sample counts must follow the independent unit. It cannot estimate inflation on a new dataset.
