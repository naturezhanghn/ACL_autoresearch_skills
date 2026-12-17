import contextlib
import copy
import hashlib
import importlib.util
import io
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import matching_replay as mr


def problem():
    graph = [[0, 1, -2], [2, 3, 1], [2, 4, 1], [3, 4, -2], [1, 5, -7]]
    spec = dict(edges=graph, size=2, cases=dict(test=dict(reference=[0], retained=1, bounds=[-4, -1])))
    a = dict(test=dict(min=[0, 3], max=[0, 1]))
    b = dict(test=dict(min=[3, 0], max=[0, 2]))
    return spec, a, b


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.s, self.a, self.b = problem()

    def invalid(self):
        with self.assertRaises(ValueError):
            mr.compare(self.s, self.a, self.b)

    def test_feasible_tied_endpoint(self):
        report = mr.compare(self.s, self.a, self.b)
        self.assertEqual(report["exchanges"], [dict(case="test", side="max", exchanged=1, margin=-1)])
        self.assertEqual(report["checked_witnesses"], 4)
        self.assertEqual(report["endpoints_resolved"], 0)
        self.assertIsNone(report["rustworkx"])

    def test_order_irrelevant(self):
        a = copy.deepcopy(self.a)
        for selection in a["test"].values():
            selection.reverse()
        self.assertEqual(mr.compare(self.s, self.a, a)["exchanges"], [])

    def test_both_runs_and_both_endpoints(self):
        for j, side in itertools.product((1,2), ("min","max")):
            sample = problem()
            sample[j]["test"][side] = [3, 1]
            with self.assertRaisesRegex(ValueError, "vertices reused"):
                mr.compare(*sample)

    def test_bad_indices(self):
        for v in (1.0, True, -1, 5, None, {}, [1], "1"):
            self.a["test"]["max"] = [0,v]
            self.invalid()

    def test_repeated_or_overlapping(self):
        for keys in ([1,1], [0,4], [1,3], [2,3]):
            self.b["test"]["max"] = keys
            self.invalid()

    def test_matching_size(self):
        for keys in ([], [0], [0,1,3]):
            self.b["test"]["max"] = keys
            self.invalid()
        for k in (0, -2, 4, 2.0, True):
            spec, a, b = problem()
            spec["size"] = k
            with self.assertRaises(ValueError):
                mr.compare(spec, a, b)

    def test_bad_reference(self):
        for keys in ([0,4], [0,0], [-1], [100], [0.0], []):
            self.s["cases"]["test"]["reference"] = keys
            self.invalid()

    def test_bad_retention(self):
        for count in [0, 2, -1, True, 1.0]:
            self.s["cases"]["test"]["retained"] = count
            self.invalid()

    def test_retention_despite_same_score(self):
        self.s["edges"][4][2] = -2
        self.a["test"]["max"] = [4,1]
        with self.assertRaisesRegex(ValueError, "reference retention"):
            mr.compare(self.s, self.a, self.b)

    def test_score_sign_and_bounds(self):
        for bounds in ([-1,-4], [4,1], [-4,-2], [-5,-1], [-4], [-4,False], [-4.,-1]):
            self.s["cases"]["test"]["bounds"] = bounds
            self.invalid()

    def test_bad_graph(self):
        for row in ([2,2,0], [1,0,0], [-1,0,0], [4,1,True], [4,1,2.0], [False,4,0], [0,4]):
            self.s["edges"].append(row)
            self.invalid()
            self.s["edges"].pop()

    def test_missing_or_extra_case(self):
        for hidden in ({}, {"extra": self.b["test"]}, {**self.b, "extra": self.b["test"]}):
            with self.assertRaises(ValueError):
                mr.compare(self.s, self.a, hidden)

    def test_unexpected_key(self):
        for target in (self.s, self.s["cases"]["test"], self.a["test"], self.b["test"]):
            target["surplus"] = None
            self.invalid()
            del target["surplus"]

    def inputs(self, root):
        p, a, b = [root / f"{name}.json" for name in ("spec", "first", "second")]
        p.write_text(json.dumps(self.s), encoding="utf-8")
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        for path, obj in [(a,self.a), (b,self.b)]:
            path.write_text(json.dumps(dict(spec_sha256=h, cases=obj)), encoding="utf-8")
        return p, a, b

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as root:
            s, a, b = self.inputs(Path(root))
            b.write_text(b.read_text().replace('"min":', '"min":[],"min":'), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON field"):
                mr.audit(s,a,b)

    def test_stale_archive(self):
        with tempfile.TemporaryDirectory() as root:
            s, a, b = self.inputs(Path(root))
            s.write_bytes(s.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError, "another specification"):
                mr.audit(s,a,b)

    def test_no_overwrite_and_hashes(self):
        with tempfile.TemporaryDirectory() as root:
            s, a, b = self.inputs(Path(root))
            result = Path(root) / "result.json"
            args = list(map(str, ["--spec", s, "--first", a, "--second", b, "--out", result]))
            self.assertEqual(mr.main(args), 0)
            data = json.loads(result.read_bytes())
            self.assertEqual(data["sha256"]["first"], hashlib.sha256(a.read_bytes()).hexdigest())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                mr.main(args)
            self.assertEqual(json.loads(result.read_bytes()), data)


@unittest.skipUnless(importlib.util.find_spec("rustworkx"), "optional optimality solver")
class SolveTests(unittest.TestCase):
    def test_optima(self):
        self.assertEqual(mr.compare(*problem(), solve=True)["endpoints_resolved"], 2)

    def test_feasible_suboptimal(self):
        spec, a, b = problem()
        spec["cases"]["test"]["bounds"][0] = -1
        for answer in (a,b):
            answer["test"]["min"] = [0,1]
        self.assertEqual(mr.compare(spec, a, b)["endpoints_resolved"], 0)
        with self.assertRaisesRegex(ValueError, "incorrect signed margin"):
            mr.compare(spec, a, b, solve=True)

    def test_retaining_an_edge_is_secondary_to_cardinality(self):
        spec = dict(edges=[[0,1,100], [0,2,-1], [1,3,-1]], size=2,
                    cases=dict(test=dict(reference=[0], retained=0, bounds=[-2,-2])))
        a = dict(test=dict(min=[1,2], max=[1,2]))
        self.assertEqual(mr.compare(spec, a, a, solve=True)["endpoints_resolved"], 2)

    def test_all_signed_four_vertex_graphs(self):
        pairs = list(itertools.combinations(range(4), 2))
        legal = [(0,5), (1,4), (2,3)]
        for weights in itertools.product((-1,0,1), repeat=6):
            edges = [[u,v,w] for (u,v), w in zip(pairs,weights)]
            scores = [weights[i]+weights[j] for i,j in legal]
            low, high = min(scores), max(scores)
            spec = dict(edges=edges, size=2, cases=dict(all=dict(reference=[],retained=0,bounds=[low,high])))
            answer = dict(all=dict(min=list(legal[scores.index(low)]), max=list(legal[scores.index(high)])))
            self.assertEqual(mr.compare(spec, answer, answer, solve=True)["endpoints_resolved"], 2)


if __name__ == "__main__":
    unittest.main()
