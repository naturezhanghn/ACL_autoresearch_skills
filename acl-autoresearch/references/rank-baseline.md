# Can the order alone predict the answer distribution?

Use this check for a menu that has a reference count at each position. It answers a specific question. How well could a predictor do with only the length and displayed order, without seeing the question or the option text?

## Preserve the presentation

1. Trace the order from raw records through filtering and prompt construction. Check the actual positions in each prompt, including the language, deleted options, ties, and any fallback category. If positions are shuffled, apply the identical permutation to the reference counts. Tell the reader what the predictor can see.
2. Export the evaluation roster from the split manifest independently of the counts. A cluster identifies the question or other parent that must remain on one side of the split. Use one ID per evaluated menu. This audit weights each menu equally. Repeated presentations change the weighting if they enter as separate menus.
3. Pass nonnegative integer counts in displayed order. Zero-count options belong in the vector if they are real alternatives. A special failure bin that never participates in the shuffle requires separate treatment. State the mass assigned to it and verify the loss on the full support.
4. Compare the uniform predictor, two profiles learned on training questions at each length and the optional minimax profile. Check the original order, a reference-sorted oracle and the exact mean over random position assignments. Report actual shuffled prompt outcomes separately when investigating a language model.

## Example

Run in a new directory with the skill directory in $SKILL. The last menu is reversed on purpose.

~~~bash
cat > roster.jsonl <<'EOF'
{"id":"a","cluster":"q1","split":"train"}
{"id":"b","cluster":"q1","split":"train"}
{"id":"z","cluster":"q2","split":"test"}
EOF
cat > menus.jsonl <<'EOF'
{"id":"a","counts":[3,1]}
{"id":"b","counts":[2,2]}
{"id":"z","counts":[1,3]}
EOF
python3 "$SKILL/scripts/rank_baseline.py" --roster roster.jsonl \
  --menus menus.jsonl --minimax --out audit.json
~~~

The training mean assigns 5/8 to position one. Its total variation (TV) distance is 3/8 in displayed order, 1/8 if allowed to see which reference count is larger, and 1/4 averaged over both orders. The uniform vector has TV 1/4. Passing --require-ranked rejects this example. Use that flag only when the source claims decreasing counts for every menu. The checker rejects missing or repeated IDs, parent leakage and test lengths with no training examples. Plan how to handle novel lengths before examining outcomes.

## What is being estimated?

TV is half the sum of absolute errors. At each length, fit on descending training shares. The mean estimates the expected share at each rank. For the empirical TV minimizer, sort each coordinate across training menus. At the first common order statistic where the coordinate sum reaches one, interpolate every coordinate with the preceding order statistic using the same weight. The resulting normalized vector has a shared absolute-loss subgradient across coordinates, which certifies optimality under the sum constraint. The rule fixes one solution when several are optimal.

For any fixed profile q and reference p of length K, the expected shuffled TV is the sum of |p_i − q_j| over all i,j divided by 2K. Marginally each position receives each weight with probability 1/K. Convexity makes this expectation at least the uniform TV. An improvement for the displayed order can therefore reflect position information.

The optional minimax calculation protects against all decreasing probability vectors at a fixed length. Every such vector is a mixture of uniform distributions on prefixes. It suffices to test those vertices. For decreasing q with cumulative mass Q, a radius r is feasible when Q(m) − Q(j) ≥ 1 − j/m − r for every 0 ≤ j < m ≤ K. Adding the inequalities along a partition of 0 through K gives a lower bound on r. The script maximizes this bound by dynamic programming, constructs the least concave majorant of the required cumulative masses and verifies the resulting vector at every vertex with rational arithmetic. Work grows cubically in K. A minimax objective can have several optimizers with very different average TV.

The JSON contains the input digests, fitted vectors, diagnostics by length and test means. It provides no evidence of model behavior, source leakage or statistical generalization by itself. Use question-level uncertainty on paired losses when making population comparisons. If multiple claims share an ambiguous ranking, see [simultaneous outcomes](shared-outcomes.md).
