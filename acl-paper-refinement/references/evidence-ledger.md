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
