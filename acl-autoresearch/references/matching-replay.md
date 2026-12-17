# Replaying tied matching optima

Use this check when each vertex may occur once and the objective is lexicographic. First maximize matching cardinality, then retain as many edges from a valid reference matching as possible. At that size and retention, minimize and maximize the sum of the specified signed edge margins. Run a separate check for each graph or margin definition. Empty reference lists allow an unrestricted maximum-cardinality comparison.

Freeze the graph, index map, score direction, reference roster and constraints before checking either run. Verify that both runs used the same inputs and model outputs. Preserve the two raw files. Reordered or alternative optimal edges can be legitimate. A changed edge can also alter a secondary comparison such as subgroup coverage. Recompute each quantity cited in the paper when it depends on which edges were selected.

## Runnable example

Set SKILL to the skill directory and run in a new folder with Python 3.10 or later. An edge is a triple containing two nonnegative integer vertex IDs and a signed integer contribution. Edge IDs are zero-based positions in the same frozen list.

~~~bash
python3 - <<'PY'
import hashlib, json
from pathlib import Path
spec = dict(edges=[[0,1,-2],[2,3,1],[2,4,1],[3,4,-2],[1,5,-7]], size=2,
            cases=dict(demo=dict(reference=[0], retained=1, bounds=[-4,-1])))
path = Path("graph.json")
path.write_text(json.dumps(spec), encoding="utf-8")
digest = hashlib.sha256(path.read_bytes()).hexdigest()
for name, selected in [("first",1),("second",2)]:
    result = dict(spec_sha256=digest, cases=dict(demo=dict(min=[0,3], max=[0,selected])))
    Path(name+".json").write_text(json.dumps(result), encoding="utf-8")
PY
python3 "$SKILL/scripts/matching_replay.py" --spec graph.json \
  --first first.json --second second.json
~~~

The minimum uses the same two edges. At the maximum the two runs exchange one edge. The default check verifies all four matchings for membership, vertex disjointness, size, retention and the signed objective. The output lists only changes to the selected sets. The optional output argument requires a new file.

## Optimality

Feasibility alone cannot show that an endpoint is sharp. To solve again with the optional rustworkx package, tested at 0.17.1, append the flag below.

~~~bash
python3 "$SKILL/scripts/matching_replay.py" --spec graph.json \
  --first first.json --second second.json --solve --out independent.json
~~~

The solver first maximizes cardinality. Let K be half the number of incident vertices rounded down and C the largest absolute edge contribution. A bonus of 2KC + 1 per retained edge dominates the largest possible margin difference at fixed size. Both objective directions use a positive retention bonus. The check verifies the solver result against the supplied bounds and records how many endpoints it recomputed.

Use a simple undirected graph without loops or parallel edges. The reference list contains the surviving disjoint edges from the original matching. The retained count must be maximal at the declared maximum size. If the problem imposes other constraints, use a solver and witness checker that implement them. This check cannot validate a missing edge, an unrecorded change in upstream predictions, or the frequency of attainable outcomes across different optima. A SHA-256 digest binds the recorded files. For converted historical records document how each was mapped to the frozen graph.
