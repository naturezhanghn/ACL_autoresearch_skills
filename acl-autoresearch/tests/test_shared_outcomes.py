import contextlib
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shared_outcomes as so


def example():
    roster = dict(mode="histogram", panels=["left", "right", "fixed"],
                  counts={"p": 5, "q": 2, "r": 3}, total=10)
    rows = [dict(id=key, margins=dict(zip(roster["panels"], vals)))
            for key, vals in [("p", [2, -3, 1]), ("q", [-2, 1, 2]), ("r", [0, -1, 2])]]
    return roster, rows


class SharedOutcomeTests(unittest.TestCase):
    def test_separate_maxima_not_joint(self):
        obj = so.summarize(*example(), pairs=[("left", "right")])
        self.assertEqual(obj["pairs"], [dict(panels=["left", "right"], maximum_sum=-1,
                                                witness_id="p", both_positive=0, both_nonnegative=0)])
        self.assertEqual(obj["by_panel"]["left"], dict(minimum=-2, maximum=2, negative=2, tie=3, positive=5))
        pos, nn = (obj["simultaneous"][q] for q in ("positive", "nonnegative"))
        self.assertEqual((pos["maximum"], pos["gap"], pos["attaining"]), (2, 1, 7))
        self.assertEqual((nn["maximum"], nn["minimum_failing"], nn["attaining"]), (2, 1, 10))
        self.assertEqual(pos["witness_id"], "p")
        self.assertEqual(sum(q["count"] for q in obj["joint_counts"]), 10)

    def test_row_order_and_key_order(self):
        spec, rows = example()
        first = so.summarize(spec, rows)
        for entry in rows:
            entry["margins"] = dict(reversed(tuple(entry["margins"].items())))
        for order in itertools.permutations(rows):
            self.assertEqual(first, so.summarize(spec, order))

    def test_exhaustive_small_tables(self):
        vecs = list(itertools.product([-1, 0, 1], repeat=2))
        spec = dict(mode="assignments", panels=["x","y"], counts={"0":1,"1":1}, total=2)
        for a,b in itertools.product(vecs, repeat=2):
            items = [{"id":str(i),"margins":dict(x=s,y=t)} for i,(s,t) in enumerate([a,b])]
            report = so.summarize(spec, items, [("y","x")])
            for name, op in (("positive", lambda x: x > 0), ("nonnegative", lambda x: x >= 0)):
                stats = report["simultaneous"][name]
                both = sum(all(map(op,v)) for v in (a,b))
                best = 2 if both else int(any(map(op,a+b)))
                self.assertEqual(stats["maximum"], best)
                self.assertEqual(report["pairs"][0]["both_"+name], both)
                self.assertEqual(len(stats["individually_possible"]), sum(op(max(c))for c in zip(a,b)))
                self.assertEqual(stats["margins"], items[int(stats["witness_id"])]["margins"])

    def test_zero_and_large_counts(self):
        n=10**25
        spec=dict(mode="histogram", panels=["zero"], counts={"unresolved":n},total=n)
        report=so.summarize(spec,[dict(id="unresolved",margins={"zero":0})])
        self.assertEqual(report["by_panel"]["zero"]["tie"],n)
        self.assertEqual(report["simultaneous"]["positive"]["maximum"],0)
        self.assertEqual(report["simultaneous"]["nonnegative"]["maximum"],1)

    def test_nonnegative_sum_does_not_imply_coexistence(self):
        spec, rows = example()
        rows[0]["margins"]["left"] = 7
        obj = so.summarize(spec, rows, [("left", "right")])["pairs"][0]
        self.assertEqual((obj["maximum_sum"],obj["both_nonnegative"]),(4,0))

    def test_bad_roster_rejected(self):
        for edit in [dict(panels=[]),dict(panels=["x","x"]),dict(panels=[" "]),dict(total=True),
                     dict(total=11),dict(counts={}),dict(counts={"a":True},total=1),
                     dict(counts={"a":-2,"b":12}),dict(counts={"a":10.0}),
                     dict(counts={"x ":10}),dict(mode="assignments"),dict(mode="samples"),
                     dict(invented=0)]:
            spec, rows = example()
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                so.summarize(dict(spec,**edit),rows)

    def test_incomplete_or_duplicated_ids(self):
        spec, rows=example()
        for seq in ([],rows[1:],rows+[rows[1]],rows[:-1]+[dict(rows[0],id="new")],
                    rows[:-1]+[dict(rows[0],id="r")],rows[:-1]+[dict(rows[2],id=3)]):
            with self.assertRaises(ValueError):
                so.summarize(spec,seq)

    def test_unmatched_panels_and_invalid_margins(self):
        for val in (True,False,"1",1.0,1.5,None,float("inf"),float("nan"),{},[]):
            spec, rows=example()
            rows[0]["margins"]["left"]=val
            with self.assertRaises(ValueError): so.summarize(spec,rows)
        for bad in (dict(left=2),dict(left=1,right=0,fixed=2,new=3),None):
            spec, rows=example()
            rows[1]["margins"]=bad
            with self.assertRaises(ValueError): so.summarize(spec,rows)

    def test_inconsistent_pairs(self):
        for pairs in [[("left","x")],[("left","left")],[("left","right"),("right","left")],[("left",)]]:
            with self.assertRaises(ValueError): so.summarize(*example(),pairs=pairs)

    def test_cli_sha_and_non_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            spec, rows=example()
            a,b,o=[Path(d)/name for name in ("roster","scores","report")]
            a.write_text(json.dumps(spec))
            b.write_text("".join(json.dumps(r)+"\n"for r in rows))
            args=["--scores",str(b),"--roster",str(a),"--out",str(o),"--pair","left","right"]
            self.assertEqual(so.main(args),0)
            orig=o.read_bytes()
            self.assertEqual(json.loads(orig)["sha256"]["scores"],hashlib.sha256(b.read_bytes()).hexdigest())
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                so.main(args)
            self.assertEqual(o.read_bytes(),orig)
            b.write_text(b.read_text().replace('"left": 2,','"left": 1,"left": 2,'))
            with self.assertRaises(ValueError): so.audit(a,b)
            a.write_text(json.dumps(spec).replace('"total": 10','"total": 5, "total": 10'))
            with self.assertRaises(ValueError): so.audit(a,b)
