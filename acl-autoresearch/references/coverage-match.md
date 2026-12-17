# Coverage, released sets and cutoff ties

A policy that abstains changes the answer on some prompts and whether anyone gets an answer on others. Separate three questions.

| Comparison | What remains fixed | Interpretation |
|---|---|---|
| Choose a confidence cutoff on development, then freeze | Training inputs and operating rule | The held-out release counts may differ |
| Keep the reference policy's actual release mask | Identities of answered prompts | Compare answer quality, including fixes and harms |
| Rank test scores to the reference test count | Number of prompts answered | Descriptive comparison using held-out information |

A target chosen from the test coverage of another policy leaks information even if no test labels enter the fit. Record when the original results were inspected. A repaired analysis on the same data is exploratory. If a deployed policy commits to a quota and observes an entire batch, specify the quota and tie breaker before scoring, and evaluate that distinct policy separately.

## Run the check

Use a complete roster per split drawn independently of the methods. Keep one record per original prompt with the source parent as cluster. Supply string IDs and align every candidate to that roster. The helper checks both item and parent disjointness. IDs must carry the same meaning in the two files. Do not prepend the split to hide a repeated source.

Each block below is one UTF-8 JSON Lines file. The example fits on three prompts. The reference releases two. The candidate's nearest available counts are one and three. The rule chooses three on this tie and freezes a cutoff of 0.4.

**dev-roster.jsonl**

~~~json
{"id":"a","cluster":"one","split":"dev"}
{"id":"b","cluster":"one","split":"dev"}
{"id":"c","cluster":"two","split":"dev"}
~~~

**dev.jsonl**

~~~json
{"id":"a","cluster":"one","score":"0.8","release":1}
{"id":"b","cluster":"one","score":"0.4","release":1}
{"id":"c","cluster":"two","score":"0.4","release":0}
~~~

~~~bash
python3 scripts/coverage_match.py fit --dev-roster dev-roster.jsonl --dev dev.jsonl > fit.json
~~~

The fit accepts no test file or correctness labels. Each positive target uses the nearest count at an observed development score. A zero target always abstains. The cutoff includes the whole tie block. Supply exact decimal or fraction strings if rounding changes ties. The score must increase with confidence. Preserve the inputs and the receipt before opening the held-out results.

**test-roster.jsonl**

~~~json
{"id":"d","cluster":"three","split":"test"}
{"id":"e","cluster":"three","split":"test"}
{"id":"f","cluster":"four","split":"test"}
~~~

**test.jsonl**

~~~json
{"id":"d","cluster":"three","score":"0.9","release":1,"correct":0,"reference_correct":1}
{"id":"e","cluster":"three","score":"0.3","release":0,"correct":1,"reference_correct":null}
{"id":"f","cluster":"four","score":"0.3","release":1,"correct":0,"reference_correct":1}
~~~

~~~bash
python3 scripts/coverage_match.py evaluate --dev-roster dev-roster.jsonl --dev dev.jsonl \
  --receipt fit.json --test-roster test-roster.jsonl --test test.jsonl
~~~

The candidate needs a scored answer on every prompt, including hypothetical abstentions. The reference needs a correctness value exactly when it releases. Decide how to score failures before fitting. Missing potential answers require a different estimand or sensitivity bounds. Never infer an unqueried answer by dropping its row. A new release order may change the generated text. Label cached early-exit results as replay and check agreement of release, normalized text and correctness for each prompt. Count calls and tokens separately from latency and cost.

## Read the evidence

The example has one fix on the shared prompt and one correct reference-only release. With the same mask as the reference, the candidate answers both incorrectly. At a test quota of two, the candidate can get zero or one correct. Ties make file order consequential.

For a quota of K, suppose h hits lie strictly above the cutoff. The tied block has b records, g correct, with r places to fill. The sharp range is h + max(0, r + g − b) to h + min(r, g). Uniform sampling inside the tie yields h + rg/b in expectation. This range varies only the tie order. It is not a confidence interval.

The tool validates the supplied records and recomputes the development receipt. Digests cannot certify that scores, choices or IDs were created without leakage. Inspect the selection code, preserve a dated input manifest and test the fit with test data unavailable. To assess uncertainty, resample parent groups jointly, recompute rates with their own denominators and report empty draws. Keep the cutoff fixed for conditional evaluation. For refitting uncertainty use a separate [paired selection](paired-selection.md) analysis.
