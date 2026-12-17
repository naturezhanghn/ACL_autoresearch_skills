# What evidence reaches the classifier?

This is a worked example of how to choose controls. The observations below apply to one corpus, feature family and preprocessing pipeline. Repeat the checks on the inputs and split relevant to the research question.

## Start from a reproducible comparison

Lin et al., [ACL 2023, Appendix I, Tables 12 and 13](https://aclanthology.org/2023.acl-short.160.pdf#page=11) report a one-vs-rest linear classifier with 85.3 micro-F1 and 84.6 macro-F1 on [20 Newsgroups by date](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.fetch_20newsgroups.html). Consult [Table 5 and Appendix B](https://aclanthology.org/2023.acl-short.160.pdf#page=7) for preprocessing and the objective. The [authors' repository](https://github.com/JamesLYC88/text_classification_baseline_code/tree/6436f567372f3c36547cd52da79516900e5a6148) gives linear settings for LexGLUE. It has no dedicated Appendix I configuration at this revision.

An independent scikit-learn 1.9.1 implementation used the official 11,314 training and 7,532 test messages with 20 labels. Fit the default unigram `TfidfVectorizer` on all training messages for each arm, followed by `LinearSVC(dual=False, C=1, loss="squared_hinge", tol=0.0001, random_state=1337)` with intercept. There was no validation search. The complete-input result matches both published numbers at the paper's precision. This checks an appendix baseline. It says nothing about whether its BERT results replicate.

## Intervene on the input in both training and evaluation

The original CPU plan bounded the work at 12 fits, two threads, 10 GiB address space and 1,200 seconds. Fit all eight subsets of header, footer and quotation removals, then header only, subject only, the rest of the header and full without intercept. Keep empty cases. Use the scikit-learn heuristics in header, footer, quote order. Score macro-F1 over a fixed 20-class inventory, counting an undefined class F1 as zero.

The following scores are percentages. The right column is a sensitivity population. Group messages sharing nonempty whitespace-normalized, case-folded stripped bodies or subjects after removing repeated reply prefixes. Take transitive closure across splits. Keep nonempty test bodies in components with no training message. This changes the population and may remove hard or easy topics. It cannot ensure independence of unseen authors, posts or related threads.

| Input | Official 7,532 | Sensitivity 4,951 |
|---|---:|---:|
| Full | 84.65 | 80.21 |
| Without header | 80.91 | 76.92 |
| Without footer | 84.02 | 79.65 |
| Without quoted lines | 80.99 | 77.35 |
| Body after all three removals | 68.09 | 68.70 |
| Header only | 73.27 | 64.13 |
| Subject only | 70.66 | 55.45 |
| Header without subject | 52.37 | 48.25 |

The ordering of header only and body reverses across populations. Full minus body is +16.56 points [15.29, 17.79] on the official split and +11.51 [10.17, 12.91] on the sensitivity set. The 95% percentile intervals use 2,000 paired draws of connected groups (3,568 and 2,890), seed 2027, recomputing corpus F1. The interval on each population does not test the difference between populations.

## Ask whether length alone could explain it

A subsequent **exploratory** control reserved six fits and 900 CPU wall seconds. Reproduce the body predictions, then keep the same number of analyzer tokens per message by uniform deletion without replacement (seeds 42, 137, 2027), prefix or suffix. Refit each treatment. The mean over random masks exceeds body by 5.74 points [4.63, 6.78] on the full test split and 2.63 [1.44, 3.80] on the restricted one. Intervals condition on these masks. Vocabulary coverage can still differ. Heuristic footer removal can delete legitimate content. Subjects are often useful topic evidence in deployment. This result does not identify cheating.

## Adapt the experiment

- Choose which cues are legitimately available at decision time. State whether the target is a new post in an existing thread, an unseen thread or an unseen author.
- If drop-one and keep-one disagree, inspect interactions. A removal can alter length, vocabulary, prompt position or label balance at once. Match the relevant nuisance factor and refit under equal budgets.
- Report the supplied split, the alternative population and the exclusion counts. Check per-label support, empty inputs and paired uncertainty. Keep any later sensitivity work visibly separate from the original analysis.
- Keep messages, personal headers and answer keys local. Reproduce from the documented source where permitted. Do not infer a dataset redistribution license from availability.
