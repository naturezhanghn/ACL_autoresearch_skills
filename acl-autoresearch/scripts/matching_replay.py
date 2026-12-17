#!/usr/bin/env python3
"""Check both witnesses at both ends of each maximum-matching comparison.

The signed margin is optimized after cardinality and retained edges.
Use --solve to establish optimality on the supplied integer graph.
See references/matching-replay.md for the contract and limitations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from shared_outcomes import fields, label, require, unique


def graph_spec(spec):
    fields(spec, ("edges", "size", "cases"))
    edges, k, cases = spec["edges"], spec["size"], spec["cases"]
    require(isinstance(edges, list) and edges, "need a nonempty list of edges")
    pairs, nodes = set(), set()
    for e in edges:
        require(isinstance(e, list) and len(e) == 3 and all(type(t) is int for t in e),
                "edges must be triples of integer vertex IDs and an exact signed integer margin")
        a, b, _ = e
        require(a != b and min(a, b) >= 0, "self-loop or negative vertex ID")
        pair = (min(a, b), max(a, b))
        require(pair not in pairs, "parallel or repeated edge")
        pairs.add(pair)
        nodes.update(pair)
    require(type(k) is int and 0 < k <= len(nodes)//2, "impossible matching size")
    require(isinstance(cases, dict) and cases, "need a nonempty case roster")
    for name, row in cases.items():
        label(name)
        fields(row, ("reference", "retained", "bounds"))
        ref = matching(edges, row["reference"])
        retained = row["retained"]
        require(type(retained) is int and 0 <= retained <= min(len(ref), k), "impossible retention count")
        bounds = row["bounds"]
        require(isinstance(bounds, list) and len(bounds) == 2 and all(type(x) is int for x in bounds)
                and bounds[0] <= bounds[1], "expected ordered integer endpoints")
    return edges, k, cases


def matching(edges, keys):
    require(isinstance(keys, list) and all(type(i) is int and 0 <= i < len(edges) for i in keys),
            "a matching must be a list of in-range integer edge IDs")
    chosen = set(keys)
    require(len(chosen) == len(keys), "duplicate edge ID")
    require(len({v for i in chosen for v in edges[i][:2]}) == 2*len(chosen), "vertices reused")
    return chosen


def check(edges, keys, k, reference, retained, target):
    chosen = matching(edges, keys)
    require(len(chosen) == k, "matching has wrong size")
    require(len(chosen & reference) == retained, "incorrect reference retention")
    require(sum(edges[i][2] for i in chosen) == target, "incorrect signed margin")
    return chosen


def optimizer(edges):
    """Build once. Maximize cardinality, then retention, then the signed objective."""
    try:
        import rustworkx as rx
    except ImportError as exc:
        raise ValueError("--solve requires rustworkx, tested with version 0.17.1") from exc
    nodes = {v: i for i, v in enumerate(sorted({x for e in edges for x in e[:2]}))}
    limit = len(nodes)//2
    span = max(abs(e[2]) for e in edges)
    bonus = 2*limit*span + 1
    require((bonus+span)*max(limit, 1) < 2**54, "integer range too large for this solver")
    graph = rx.PyGraph(multigraph=False)
    graph.add_nodes_from([None]*len(nodes))
    graph.add_edges_from([(nodes[u], nodes[v], i) for i, (u,v,_) in enumerate(edges)])

    def solve(reference, direction):
        weight = [bonus*(i in reference)+direction*e[2] for i,e in enumerate(edges)]
        result = rx.max_weight_matching(graph, max_cardinality=True, weight_fn=weight.__getitem__,
                                        verify_optimum=True)
        return [graph.get_edge_data(u,v) for u,v in result]
    return solve, rx.__version__


def compare(spec, first, second, solve=False):
    edges, k, cases = graph_spec(spec)
    fields(first, cases)
    fields(second, cases)
    optimize, version = optimizer(edges) if solve else (None, None)
    changes = []
    for key in sorted(cases):
        row = cases[key]
        ref = set(row["reference"])
        a, b = first[key], second[key]
        fields(a, ("min", "max"))
        fields(b, ("min", "max"))
        for side, direction, target in zip(("min","max"), (-1,1), row["bounds"], strict=True):
            try:
                left, right = [check(edges, obj[side], k, ref, row["retained"], target) for obj in (a,b)]
                if optimize is not None:
                    check(edges, optimize(ref, direction), k, ref, row["retained"], target)
            except ValueError as exc:
                raise ValueError(f"{key} {side}: {exc}") from exc
            if left != right:
                changes.append(dict(case=key, side=side, exchanged=len(left-right), margin=target))
    return dict(cases=len(cases), checked_witnesses=4*len(cases), exchanges=changes,
                endpoints_resolved=2*len(cases) if solve else 0, rustworkx=version,
                scope=("Optimality checked for the supplied graph under the declared priorities." if solve
                       else "Feasibility and signed margins checked. Optimality remains unverified."))


def audit(spec, first, second, solve=False):
    hashes = {}
    def read(key, path):
        raw = Path(path).read_bytes()
        hashes[key] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    graph = read("spec", spec)
    def results(key, path):
        obj = read(key, path)
        fields(obj, ("spec_sha256", "cases"))
        require(obj["spec_sha256"] == hashes["spec"], f"{key} refers to another specification")
        return obj["cases"]
    out = compare(graph, results("first", first), results("second", second), solve=solve)
    out["sha256"] = hashes
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("spec", "first", "second"):
        p.add_argument("--" + key, required=True, type=Path)
    p.add_argument("--solve", action="store_true")
    p.add_argument("--out", type=Path, help="new output path, defaults to standard output")
    args = p.parse_args(argv)
    try:
        result = audit(args.spec, args.first, args.second, args.solve)
        text = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.out:
            with args.out.open("x", encoding="utf-8") as f:
                f.write(text)
        else:
            sys.stdout.write(text)
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        p.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
