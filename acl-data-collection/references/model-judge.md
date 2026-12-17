# Can an automated evaluator rank the answers?

Before using a judge model for a paper claim, decide what a reliable judgment would look like. Keep names and treatment labels hidden, balance display order and store a separate key. Use cases from the actual task, including hard near-ties. For subjective quality, check independent human agreement on a representative sample. A synthetic positive example tests a narrow behavior.

**Plan.** Reserve calls, tokens, model versions, decoding options, timeouts and failed requests. Choose criteria and thresholds before judging. Include three disjoint strata.

| Kind | Design | Counted as satisfactory |
|---|---|---|
| `preference` | A clearly correct and an incorrect answer of comparable length. Record expected canonical A or B. | Correct choice in both orders |
| `identical` | Two copies of the same answer. Include weak and strong answers. | Both displays judged tied |
| `test` | The actual scientific comparison. Never discard difficult or unstable pairs. | Same canonical choice after swapping, including a stable tie |

**Files.** The plan JSON includes a `rule` object. For instance, testing 20 designed preferences, 40 identical answers and 80 study pairs might use `{"rule":{"preference_n":20,"preference_min_both":18,"tie_n":40,"tie_min_both":36,"test_n":80,"stable_min":64}}`. These are example thresholds. Justify them for the intended decision. Keep a dated record, the prompt file, its digest and the answer key outside the editable output folder.

For each pair save one JSONL object with string `pair_id`, `kind`, `first_sha256` and `second_sha256` of the two canonical UTF-8 answers. Include `expected` only for preference controls. After eliciting responses, supply two observation rows per pair. Each has `pair_id`, `judge`, Boolean `swapped`, the two answer hashes **as displayed** and `choice` equal to `A`, `B`, `tie` or `invalid` in display coordinates. Record failure as invalid. Use one frozen judge configuration per file. Confirm that the entire displayed prompt, apart from answer placement, remains identical.

```bash
python scripts/audit_pair_judge.py --plan plan.json --pairs pairs.jsonl \
  --observations observations.jsonl --out counts.json
```

Exit 3 preserves the results and flags a failed reliability check. Exit 2 means the inputs are incomplete or inconsistent. Exit 0 means the declared controls passed. Inspect the full counts, the effect of answer length, class imbalance, judge family and clustered prompts. Reduce the scope of the claim if the ranking changes with the evaluator. Keep automated judgments separate from the [human audit](frozen-splits-and-human-audit.md).

In an internal software exercise two local judges each recognized all 40 identical-answer ties. On 80 real answer pairs, only 50 and 38 pairs respectively retained the same canonical preference or tie across orders. Neither cleared the example threshold. Perfect performance on trivial controls alone is insufficient.
