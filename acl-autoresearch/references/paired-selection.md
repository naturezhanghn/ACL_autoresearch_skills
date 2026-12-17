# Paired selection and changes of order

Use this audit when several candidate policies compete on the same development set, or when a change to a score or eligibility rule can alter a ranking. For an interval for a fixed two-system result, use [result replay](result-replay.md).

## Select on a common draw

Choose the independent parent before making variants. A paper can contain many claims, a question many translations. Freeze a separate roster after applying the stated eligibility rule. Compare **each** candidate with it. A check across candidates alone misses an item dropped for everyone. If eligibility depends on outputs, record exclusions and test sensitivity to missing decisions before interpreting the result.

Run from the skill directory. The commands take UTF-8 JSON Lines. Each panel row needs an arm name, an item ID and a cluster ID. Use the same ID type throughout a column. Preserve genuine failures explicitly or declare a common exclusion rule. Each item occurs once per candidate. Use a separate roster with one row per item and the two fields id and cluster.

~~~json
{"arm":"first","id":"i1","cluster":"u","value":1}
{"arm":"other","id":"i1","cluster":"u","value":0}
{"arm":"first","id":"i2","cluster":"v","value":0}
{"arm":"other","id":"i2","cluster":"v","value":1}
~~~

~~~bash
python scripts/paired_selection.py means panel.jsonl --arm-order first other --roster roster.jsonl --draws 1000 --seed 41
~~~

The means command maximizes the average per observation, retaining all children of a parent, including repeated draws. A parent with more children contributes more observations. Use a project-specific score for equal parent weighting, corpus metrics or any fitted rule. The bootstrap needs NumPy.

For a fitted policy use the Python function. The example assumes your own fitting routine returns a function on rows. Define how to handle an empty selection, an absent class or a failure to fit. Freeze those rules before evaluation.

~~~python
from paired_selection import check_disjoint, select

# One development resample, used for fitting and comparing on that resample.
def criterion(arm, sample):
    release = fit_rule(arm, sample)
    accepted = [r for r in sample if release(r)]
    hits = sum(int(r["correct"]) for r in accepted)
    return 2 * hits - len(accepted), len(accepted)

receipt = select(panel, criterion, roster=roster, draws=1000, seed=41,
                 arm_order=declared_names, observe=write_local_record)
~~~

Add the scripts directory to the Python import path. A callback receives a tuple of isolated read-only mappings. Work on derived copies if fitting needs mutation. Return a finite number or a pair of numbers to maximize in order. In the example each correct release earns one, an error loses one, abstention earns zero and greater coverage breaks ties. The denominator is identical across candidates on a draw. Exact ties left after all criteria go to the first declared candidate, in lexical order by default. Report primary ties and how much the ordering matters. Use signed integer counts when possible. Record the draw seed, the observed item counts and the receipt. The observer receives sampled_parents in draw order and scores by arm. For fixed means, divide the reported numerators by score_denominator. Callback scores are reported directly. Keep observer logs private. The digests fingerprint ID membership and the draw schedule only. Preserve independent input, code and result hashes.

**Selection frequency is a development diagnostic.** To estimate performance after selection, keep all related records together. In each outer split call check_disjoint(selection=..., calibration=..., evaluation=...) with the appropriate sequences of parent IDs if those roles are intended to be separate. Pick a rule on the selection set, refit on the calibration set, then score on the held-out parents. Record overlap across repeated splits and any previous inspection of test labels. Selection on one draw and evaluation on that same draw cannot estimate prospective performance.

If the threshold tracks another policy’s coverage, trace the target back to its split, including the numerator and denominator. A fit can leak the test distribution through that target even without answer labels. Use [coverage matching](coverage-match.md) for a two-step replay with an independent roster and a tie analysis.

## Check a saved sampling routine

For an existing cluster bootstrap, log one row per candidate per draw. Record every sampled parent once per occurrence **before** expanding to child observations. The following two rows agree despite different order.

~~~json
{"arm":"first","draw":0,"parents":["v","u"]}
{"arm":"other","draw":0,"parents":["u","v"]}
~~~

~~~bash
python scripts/paired_selection.py check-trace panel.jsonl draws.jsonl --arm-order first other --roster roster.jsonl --draws 1
~~~

Number draws from zero. Supply the complete frozen candidate list via --arm-order. Otherwise a candidate absent from both files escapes detection. This checks equal multiplicities for a whole-cluster bootstrap with as many draws as source clusters in each replicate. It detects missing arms, unknown parents, duplicates and unequal parent frequencies. Compare multiset_sequence_sha256 with the selection receipt for a replay with the same parent IDs. This digest ignores order within a draw. It cannot verify which rows a fitting routine actually used, that draws were random, or order-sensitive fitting. Also compare realized sample IDs, repeated counts and raw scores with the saved run. If only the seed survives, label a reconstructed schedule as a replay.

## Follow a signed contrast when a rule changes

Hold item eligibility fixed before changing a scorer. Next let eligibility change and show both estimates. Likewise, compare a common decision threshold and independently calibrated thresholds on identical outer test groups. Separate changes in score from changes in which items are released.

~~~json
{"id":"a","before":2,"after":-1,"count":4}
{"id":"b","before":0,"after":1}
~~~

~~~bash
python scripts/paired_selection.py transitions paired.jsonl
~~~

Each row pairs two signed margins with the same direction and a unique ID. Start from the same underlying comparison. Use count only for exact positive integer multiplicities of identical transitions. The example has four strict reversals and one broken tie. A zero margin is an exact tie. A confidence interval crossing zero is unresolved and cannot be coded as a tie. Report the nine cells when marginal counts could hide which comparisons changed. Keep conditional repair frequencies separate by original reference, population and selection rule. Never infer a joint distribution from two lists of separate endpoints.
