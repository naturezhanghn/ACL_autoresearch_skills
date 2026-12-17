# Which comparisons can hold at once?

Use this check when several reported comparisons depend on the same unknown decision, such as choosing a label source, repairing a matching or retaining a reference. Give every admissible choice an identity before looking at the winners.

1. State which choices must be shared and which can vary independently. Generate complete feasible assignments with the original constraints. Keep the generator, input hashes, expected total and a way to recover an actual assignment from a compressed profile.
2. Fix the panel roster, sign convention and treatment of exact ties. Use integer margins in compatible units. Exact rationals can be scaled by a common positive denominator. Do not round real values into ties or turn missing predictions into zeros.
3. Compute **every** panel under each **same** assignment. Reconcile the IDs against the independent roster. No join on just the successful cases. If two assignments have identical full margin vectors, either keep both in assignments mode or combine them into one histogram row with an exact count.
4. Compare how many panels can each win separately with the largest number that win together. Repeat allowing ties. Inspect an attaining row and replay the underlying labels before reporting a concrete policy. An external proof or trusted enumeration must establish that all intended scenarios were considered.

## Runnable example

Run in a fresh directory with the skill directory in `$SKILL`. The positive direction favors the proposed system in both panels. Two labels are possible.

```bash
cat > roster.json <<'EOF'
{"mode":"assignments","panels":["short","long"],"counts":{"first":1,"second":1},"total":2}
EOF
cat > margins.jsonl <<'EOF'
{"id":"first","margins":{"short":2,"long":-1}}
{"id":"second","margins":{"short":-1,"long":1}}
EOF
python3 "$SKILL/scripts/shared_outcomes.py" --roster roster.json \
  --scores margins.jsonl --pair short long --out report.json
```

Each panel can win, yet neither choice wins both. The maximum sum of the two margins is positive even though simultaneous success is impossible. A negative maximum sum is sufficient to rule out two nonnegative margins. To decide the converse use the joint count.

## Input and interpretation

- The roster is one JSON object with exactly the four fields shown. In `assignments` mode each ID has count one. In `histogram` mode require one row per distinct **full** vector and positive integer multiplicities summing to the declared total. A histogram of separate per-panel scores has lost the dependence needed for this analysis.
- Each UTF-8 JSON Lines record has one ID and the complete mapping from panel names to exact signed integer margins. Use distinct printable strings for IDs. The tool rejects duplicate fields, missing panels, surplus IDs and inconsistent counts. The optional pair flag is repeatable. The output includes input hashes. Omitting the output flag prints JSON. A named destination must be new.
- `by_panel` gives marginal endpoints and weighted counts of losses, ties and wins. `simultaneous` gives individual possibilities, simultaneous maxima, the gap, the minimum number of failing panels and one witness per threshold. `attaining` counts assignments reaching that maximum. A histogram ID identifies a profile, so use the generator to find the original decision. The joint table keeps wins and ties separate.
- Counts describe the declared support. Translating them to probabilities requires a defensible distribution over assignments. Sampled or partial support can demonstrate feasibility but cannot certify global impossibility. A ledger rebuilt from the scores themselves can check arithmetic and schema only.
- A comparison of two policies across the same unknown answers is also paired. Compute the difference in each common scenario. Combining extreme outcomes from different scenarios can inflate the claimed range.

## Cross two changes on one feasible assignment

When two design choices can move together, compute the original score, each one-change control and the result with both changes under the same assignment. Use one sign convention and one denominator. For scores J00, J10, J01 and J11, the interaction is J11 − J10 − J01 + J00. Compute it per assignment before taking extrema. Save the four values from the assignment attaining the headline result. Separately optimized endpoints can describe incompatible cases.

A crossed product of recorded item outcomes can be meaningful even when the two items were never displayed as one test. Label it a diagnostic and distinguish it from a new model response or a causal estimate. If a control needs an unobserved answer, report that dependency and bound the value or collect a permitted observation. For one-sided evidence, replay what the search can actually return. A guaranteed positive or negative oracle may overstate how many decisions it resolves.
