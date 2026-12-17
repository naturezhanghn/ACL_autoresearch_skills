# Evidence Ledger

Use this for a long review loop or a revision after simulated reviews. The
ledger prevents a later score increase from losing the denominator, comparison,
or provenance that justified an earlier result.

## One row per claim

| Field | Meaning |
|---|---|
| Claim / decision | The sentence or policy being defended. |
| Frozen comparison | The paired or matched alternative. |
| Denominator | Exact number of prompts, pairs, question IDs, or annotations. |
| Estimate / interval | Point estimate and paired/cluster interval. |
| Evidence file | JSON/CSV/table that can be recomputed. |
| Paper location | Section, table, figure, or appendix label. |
| Review outcome | Keep, scope, negative, or blocked. |
| Reason | Why the result is admissible or why it is not. |

Keep full-pool, subgroup, and interface-shift evidence separate. Do not label a
second model, retriever, or prompt as an external-domain transfer study.

## Check the rendered result

After changing a result paragraph in a project with a verified study, run the following from the refinement skill directory. Install the sibling research skill and a PDF text reader. Use a project-relative PDF name.

```bash
python scripts/check_rendered_results.py --root "$PROJECT" --pdf paper/main.pdf
```

The check recomputes the registered study and locates the active map's linked spans in the compiled body before References. For a standalone excerpt without References, supply `--draft` and inspect the reported page scope. This command reads the PDF without changing it. It does not decide readiness. For a full manuscript use the [ARR readiness report](arr-readiness-gate.md).

Inspect `claim_pages` against the typeset text. For `verified_result_sentences`, [the writing helper](../../acl-paper-writing/references/verified-results.md) supplies an exact statement from the saved comparison. For `manual_semantic_review`, explicitly match reader-facing method names, metric, sign, condition, population and wording strength to the sources. A paragraph can reproduce a sentence correctly and still omit a more competitive baseline or a critical exception. Check the surrounding text as well.

For an older project without a study receipt, [check selected phrases against frozen JSON results](revision-numbers.md). Record the source field, page and interpretation in this ledger. Distinct methods can round to the same number, so trace the code that produced the field before choosing it.

## Round table

Record each round with:

- PDF hash/version;
- five role scores and mean;
- main objections;
- evidence added or claim narrowed;
- keep/rewrite/defer decision;
- remaining blockers.

This is the internal counterpart to the manuscript; it should not introduce
new claims into the paper.
