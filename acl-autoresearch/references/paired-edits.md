# Does a controlled edit change the measured variable?

A list can lose its only exact alias and still contain a token sequence that the scorer credits. Conversely, a string admitted by the list builder can fail the scorer's normalization. Preserving all but one slot establishes which text changed. Check coverage under the scoring rule separately.

1. **Freeze the population.** Build the roster from the unmodified evaluation split. Retain parent IDs, all languages and repeated views. Verify that both conditions used the same prompt, context, length and model settings except for the specified edit. Check any truncation after rendering.
2. **Replay the construction.** Inspect the actual generator, fallback pool, ordering, seed and normalization. Compare the two lists in order and verify the intended before and after states using the generator's own rule. Direction in this check runs from coverage absent to present.
3. **Run each scorer on every candidate.** Use the reference and tokenizer actually applied to the answers. Save a before and after coverage bit per scorer, along with both response hit bits for every system. Compare the full normalized response in the after condition with the replacement value. Overlap cannot identify how the system produced the text.
4. **Account for all observations.** Report the complete paired change and the contrast restricted to verified switches, including losses, the denominator and each discrepancy. A conditional contrast on switches is a separate estimand. If there is another plausible scorer, both its own switches and comparisons at a fixed mask may be useful. Keep the same parent multiplicities across views, rules and systems in any bootstrap. Resample the declared parent frame and recompute the denominators in every draw. Report missing or zero denominators explicitly.
5. **Match the wording to the design.** A difference under a one-slot replacement includes the effects of both the inserted and removed strings. An edit based on test references is a diagnostic. A deployment claim needs a rule that can select candidates without access to test answers.

## Small example

Run in a temporary directory with Python 3.10 or later. Set SKILL to the installed skill directory. Here the same intervention produces a gain and a loss in two views of one parent. Only one view changes coverage under the response scorer.

~~~bash
cat > roster.json <<'EOF'
{"slots":2,"parents":{"a":"q","b":"q"},"rules":["containment"],"systems":["m"]}
EOF
cat > edits.jsonl <<'EOF'
{"id":"a","parent":"q","built":[0,1],"before":["x","y"],"after":["x","a b"],"scores":{"containment":{"coverage":[0,1],"outcomes":{"m":[0,1,1]}}}}
{"id":"b","parent":"q","built":[0,1],"before":["a b c","z"],"after":["a b c","a b"],"scores":{"containment":{"coverage":[1,1],"outcomes":{"m":[1,0,0]}}}}
EOF
python3 "$SKILL/scripts/paired_edits.py" --roster roster.json \
  --observations edits.jsonl --out report.json
~~~

The script checks the paired item IDs, parent mapping, slot count, single changed position, direction and complete binary tables. It checks supplied indicators. It cannot infer or verify the scorer from a list of aliases. Validate those indicators independently against the raw inputs. Use distinct printable IDs and raw candidate strings or local digests that preserve exact raw equality. Never upload confidential prompts for this check.

Each three-bit outcome is the before hit, the after hit and whole-string equality of the after response with the inserted text. Each state key is before then after, so 01 is an intended coverage switch, 10 is a reverse switch and 00 and 11 preserve coverage. The full response margin is zero in this example, despite a positive margin on 01. The script returns null for an undefined proportion. It records input hashes and never overwrites a report.
