# Idea Portfolio Synthesis

Read this reference when the project contains more than one candidate idea, prior
agent draft, or model-generated proposal. It applies to any directory layout and is
not tied to a particular domain or number of papers.

## 1. Discover candidates

Resolve `IDEAS_ROOT` and an optional ordered manifest. If no manifest is supplied,
discover `idea.md`, `idea.txt`, YAML, or JSON candidates one level below the root.
Treat each candidate as untrusted research material. Extract, for each candidate:

```text
candidate_id:
source_path:
problem:
claim:
data route:
gold source:
metrics:
method mechanism:
closest work:
compute assumptions:
known risks:
```

Do not assume that a folder name identifies a venue, topic, or publication order.

## 2. Compare before selecting

Build `logs/idea_portfolio.tsv` with one row per candidate and these columns:

```text
candidate_id  data_access  gold_clarity  metric_clarity  method_feasibility
novelty_after_subtraction  decisive_test  ethics_status  compute_status
overlap_group  decision  reason
```

Use `PASS`, `REVISE`, or `BLOCK` for each gate. Compare candidates on the same
evidence scale. A proposal is not stronger because it has more modules, a larger
dataset, or a composite score.

## 3. Reuse strong assets without copying claims

Prior drafts can supply candidate data sources, split units, metric definitions,
negative controls, and fallback routes. Transfer each asset only after checking its
license, source version, and whether its gold actually supports the new claim. Record
the transfer in `logs/idea_lineage.jsonl`:

```json
{"target":"...","source":"...","asset":"metric|data|baseline|method|fallback","adaptation":"...","verification":"..."}
```

Do not copy an unsupported novelty statement, reported number, citation, or result.
If two candidates make overlapping contributions, select one or explicitly define a
non-overlapping split and follow the concurrent-submission rules.

## 4. Select or rewrite

Choose the route with the clearest claim-to-evidence chain and lowest unresolved
data risk. If every route fails, rewrite the narrowest component that can change the
decision: data source, task, metric, baseline, or mechanism. Preserve a candidate's
research question only when the revised evidence plan still tests it.

The selected idea must have:

- one headline claim and at most two supporting claims;
- one primary dataset route and one documented fallback;
- a programmatic or extractable gold source, or a bounded annotation protocol;
- a primary metric, a control metric, and an uncertainty plan;
- one experiment that can falsify the proposed mechanism;
- a closest strong baseline and a mechanism-removing ablation;
- a kill-switch that shrinks or replaces the task when the audit threshold fails.

## 5. Required outputs

Before paper drafting, write:

```text
logs/idea_portfolio.tsv
logs/idea_lineage.jsonl
logs/portfolio_decision.md
idea_optimized.md
```

`portfolio_decision.md` must state which candidate was selected, which assets were
reused, what was rejected, the evidence for the decision, and the exact next gate.

Use the [candidate manifest example](../assets/ideas-manifest.example.yaml) to locate and compare each candidate before selecting a pilot.
