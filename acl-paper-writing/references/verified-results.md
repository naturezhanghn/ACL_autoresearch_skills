# Draft from a measured contrast

Read the [replay protocol](../../acl-autoresearch/references/result-replay.md). Start with a current scientific gate receipt. Use this helper for a single replayed dataset or a registered conditional diagnosis. Run it from the writing skill with the whole collection installed.

```bash
python scripts/build_result_brief.py --root "$PROJECT" \
  --out "$PROJECT/reviews/result-draft.json" --language en --decimals 2
```

Use `zh` for Chinese. The output contains short statements and a candidate evidence map. Keep it outside the active map until you have checked the scope, denominator, comparator, precision, sensitivity analyses and the actual scientific interpretation. This helper refuses stale, blocked or unreplayed studies. A multi-corpus pooled score with only local intervals needs a separate analysis.

1. **Read the decision.** Look at `registered_decision`, if present, before quoting any individual estimate. A positive change relative to a model trained on corrupted labels can coincide with an unresolved effect relative to an intact comparison. Name the latter at the same point in the argument.
2. **Report the units.** If rates are 0.8125 and 0.8000, show 81.25% and 80.00%. The difference is +1.25 percentage points. Dividing the change by 0.8000 would instead give +1.5625% relative. Keep those quantities distinct. State the evaluated denominator, the number of independent groups and the rule for failed items. A BLEU change is in BLEU points.
3. **Preserve uncertainty.** A paired interval spanning meaningful gain and loss leaves direction unresolved. An equivalence argument needs a substantively justified, prespecified margin and an appropriate test. In an interval-based equivalence test, the relevant confidence interval must fall entirely **inside** the equivalence region. A wide interval containing both margins cannot show equivalence. Distinguish uncertainty for fixed fitted models from variation across their training seeds.
4. **Write the implication.** First describe what the primary contrast resolved. Then report a counterexample, protected condition or other comparison that limits it. Give the decision a reader can make. A formal contribution should name its assumptions, quantifier, conclusion and failure boundary. Do not borrow an empirical improvement for a theorem.
5. **Verify your edit.** Move the retained `claims` into the active claim map and give each a unique ID. Use `headline` only for a statement that warrants it. Retain every required primary, protective and registered reference comparison. Keep each quoted span on one physical body page. Escape LaTeX metacharacters in the manuscript. Run the strict map and [rendered-body checks](../../acl-paper-refinement/references/evidence-ledger.md#check-the-rendered-result) after editing.

### What gets checked

A generated `result_sentence` travels with its evidence. Keep its text and tag together. The checker regenerates that short statement from the two method names, metric, dataset, condition and six ordered result fields. It also checks the denominator and interval against the replay at delivery. This catches a swap of method names even if the claim map and PDF both show the same wrong names in the same order. Regenerate from the new receipt when a study changes. A complete generated brief also carries `brief_format`, the input hashes and the original benefit decision.

Use your own prose for interpretation. If you need a custom sentence, put an authored claim in the regular map and bind its numbers in reading order. Review the meaning independently, including which method got which score, what the difference subtracts and which condition limits the conclusion. The report lists such claims under `manual_semantic_review`. Editing the words in a tagged sentence invalidates its automated check.

The helper provides numerical scaffolding. The author must still interpret design choices, limitations, unresolved tests and the relevant prior work. A model-generated preference alone cannot substitute for independent review. See [judge controls](../../acl-data-collection/references/model-judge.md).
