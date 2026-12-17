import contextlib
import copy
import hashlib
import io
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import paired_edits as pe


def example():
    spec = dict(slots=2, parents={"i":"q", "j":"q", "k":"r"}, rules=["wide","narrow"], systems=["m"])
    rows = []
    for item, state, score in [("i",[0,1],[0,1,1]), ("j",[1,1],[1,0,0]), ("k",[0,0],[0,1,0])]:
        rows.append(dict(id=item, parent=spec["parents"][item], before=["hello","x"], after=["hello","y"],
                         built=[0,1], scores=dict(wide=dict(coverage=state,outcomes={"m":score}),
                                                  narrow=dict(coverage=[0,1], outcomes={"m":[0,0,0]}))))
    return spec, rows


class EditTests(unittest.TestCase):
    def setUp(self):
        self.spec, self.rows = example()
        self.r = self.rows[0]

    def reject(self):
        with self.assertRaises(ValueError):
            pe.compare(self.spec, self.rows)

    def test_construction_is_distinct(self):
        res = pe.compare(self.spec, self.rows)
        self.assertEqual((res["items"],res["parents"]), (3,2))
        self.assertEqual(res["rules"]["wide"]["switches"],1)
        self.assertEqual(res["rules"]["narrow"]["switches"],3)
        self.assertEqual(res["rules"]["wide"]["coverage"], {"01":1,"00":1,"11":1,"10":0})

    def test_all_rows_and_switches(self):
        z=pe.compare(self.spec,self.rows)["rules"]["wide"]["outcomes"]["m"]
        self.assertEqual(z["01"]["net_pp"],100.)
        self.assertEqual(z["all"]["equal_gain_pct"],50.)
        self.assertEqual(z["all"]["net_pp"],100/3)
        self.assertEqual(z["all"]["other_gains"],1)
        self.assertEqual(z["11"]["losses"],1)
        self.assertIsNone(z["10"]["net_pp"])
        self.assertIsNone(z["11"]["equal_gain_pct"])

    def test_all_binary_patterns(self):
        states = list(itertools.product((0,1),repeat=5))
        spec = dict(slots=1,parents={str(i):"q" for i in range(len(states))},rules=["r"],systems=["m"])
        rows = [dict(id=str(i),parent="q",before=["a"],after=["b"],built=[0,1],
                     scores={"r":dict(coverage=[l,r], outcomes={"m":[a,b,s]})})
                for i,(l,r,a,b,s) in enumerate(states)]
        out = pe.compare(spec, rows)["rules"]["r"]
        for k in ("00","01","10","11"):
            sub = out["outcomes"]["m"][k]
            self.assertEqual((sub["both"],sub["neither"],sub["gains"],sub["losses"]), (2,2,2,2))
            self.assertEqual((sub["equal_gains"],sub["other_gains"]),(1,1))

    def test_permutations(self):
        res = pe.compare(self.spec,self.rows)
        for p in itertools.permutations(self.rows):
            self.assertEqual(pe.compare(self.spec,p),res)

    def test_missing_item(self):
        self.rows.pop()
        self.reject()

    def test_duplicate_or_unregistered_item(self):
        for key in ("j","other"):
            self.r["id"]=key
            self.reject()

    def test_wrong_parent(self):
        self.r["parent"]="r"
        self.reject()

    def test_exactly_one_edit(self):
        for arr in (["hello","x"], ["a","b"], [None,"y"], ["hello",""], ["x"], ["hello","x","y"]):
            self.r["after"]=arr
            self.reject()

    def test_orientation(self):
        for a in ([1,0],[0,0],[1,1],[0,True]):
            self.r["built"]=a
            self.reject()

    def test_unexpected_scores(self):
        for x in ([0,2,1],[1,1,0.0],[False,0,0],[],None, [0,1,1,0]):
            self.r["scores"]["wide"]["outcomes"]["m"]=x
            self.reject()

    def test_invalid_coverage(self):
        for x in ([1,1.0],[0,False],[-1,0],[1,0,1],{}):
            self.r["scores"]["wide"]["coverage"]=x
            self.reject()

    def test_missing_scores(self):
        del self.r["scores"]["wide"]["outcomes"]["m"]
        self.reject()

    def test_unknown_system(self):
        self.r["scores"]["wide"]["outcomes"]["extra"]=[0,0,0]
        self.reject()

    def test_missing_rule(self):
        del self.r["scores"]["narrow"]
        self.reject()

    def test_unexpected_field(self):
        self.r["noise"]=1
        self.reject()

    def test_manifest_schema(self):
        for k,v in [("slots",2.),("rules",["wide","wide"]),("systems",["m","m"]),("parents",{}),("systems",[])]:
            spec = copy.deepcopy(self.spec)
            spec[k]=v
            with self.assertRaises(ValueError):
                pe.compare(spec, self.rows)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            s,r,out=p/"spec",p/"rows",p/"out"
            s.write_text(json.dumps(self.spec),encoding="utf-8")
            r.write_text("".join(json.dumps(v)+"\n" for v in self.rows),encoding="utf-8")
            args=list(map(str,["--roster",s,"--observations",r,"--out",out]))
            self.assertEqual(pe.main(args),0)
            result=json.loads(out.read_text())
            self.assertEqual(result["sha256"]["observations"],hashlib.sha256(r.read_bytes()).hexdigest())
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                pe.main(args)
            self.assertEqual(json.loads(out.read_text()),result)
            r.write_text(r.read_text().replace('"id":', '"id": "a", "id":'),encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate JSON"):
                pe.audit(s,r)


if __name__=="__main__":
    unittest.main()
