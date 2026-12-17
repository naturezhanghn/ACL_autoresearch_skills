import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class ClusterInference(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "predictions.json"
        self.output = self.root / "result.json"

    def cli(self, name, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str,args)], text=True, encoding="utf-8", errors="replace", capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr)

    def risk(self, rows, *args, code=0):
        self.source.write_text(json.dumps(rows))
        self.cli("analyze_results.py","cluster-risk-bound", self.source,self.output,"--unit","id","--cluster","q","--score","score","--correct","correct","--unit-description","question variant", *args, code=code)

    def test_two_clusters_no_errors_cannot_certify_low_risk(self):
        self.risk([{"id":q,"q":q,"score":.95,"correct":1} for q in ("q1","q2")], "--thresholds",".9")
        row=json.loads(self.output.read_text())[0]
        self.assertGreater(row["cluster_ucb_risk"], .1)
        self.assertFalse(row["controls_risk"])

    def test_many_independent_clusters_and_multiplicity(self):
        rows=[{"id":i,"q":i,"score":.95,"correct":1} for i in range(1000)]
        self.risk(rows,"--thresholds",".9",".95","--num-hypotheses","1",code=2)
        self.risk(rows,"--thresholds",".9",".95")
        result=json.loads(self.output.read_text())
        self.assertEqual(result[0]["num_hypotheses"],2)
        self.assertTrue(result[-1]["controls_risk"])

    def test_mismatched_clusters_rejected(self):
        vals=[{"id":i,"q":i if m=="base" else (i+1)%3,"m":m,"v":i} for i in range(3) for m in ("base","new")]
        self.source.write_text(json.dumps(vals))
        self.cli("analyze_results.py","cluster-paired",self.source,self.output,"--unit","id","--cluster","q","--method","m","--baseline","base","--treatment","new","--value","v","--unit-description","prompt",code=2)
        self.assertFalse(self.output.exists())

    def contrast(self, rows, layout, code=0):
        self.source.write_text(json.dumps(rows))
        self.cli("analyze_results.py", "cluster-interaction", self.source, self.output, "--unit", "id",
                 "--cluster", "q", "--method", "m", "--treatment", "new", "--baseline", "base",
                 "--value", "v", "--condition", "view", "--focal", "odd", "--control", "even",
                 "--layout", layout, "--unit-description", "case within document", code=code)
        if not code:
            return json.loads(self.output.read_text())[0]

    def test_shared_cluster_interaction_preserves_pairing(self):
        # Heterogeneous clusters have the same effect shift under both views.
        rows = [dict(id=f"{q}-{j}", q=q, view=v, m=m,
                     v=(q + (v == "odd")) if m == "new" else 0)
                for q in range(4) for j in range(q+1) for v in ("odd", "even") for m in ("base", "new")]
        self.contrast(rows, "disjoint", code=2)
        self.contrast(rows[1:], "shared", code=2)
        result = self.contrast(rows, "shared")
        self.assertEqual((result["n_units"], result["n_clusters"]), (20, 4))
        self.assertEqual((result["focal_effect"], result["control_effect"]), (3, 2))
        for name in ("estimate", "low", "high"):
            self.assertAlmostEqual(result[name], 1.0)

    def test_disjoint_and_partial_sets(self):
        rows = [dict(id=q, q=q, view="odd" if q % 2 else "even", m=m, v=(q % 2) if m == "new" else 0)
                for q in range(8) for m in ("base", "new")]
        self.contrast(rows, "shared", code=2)
        partial = [dict(row, q=0) if row["q"] == 1 else row for row in rows]
        for layout in ("shared", "disjoint"):
            self.contrast(partial, layout, code=2)
        result = self.contrast(rows, "disjoint")
        self.assertEqual((result["estimate"], result["n_clusters"]), (1.0, 8))

    def test_macro_rejects_nonfinite_and_no_overwrite(self):
        self.source.write_text('[{"model":"Model 2","estimate":"nan"}]')
        macros=self.root/"metrics.tex"
        args=[self.source,macros,"--key-cols","model","--val-cols","estimate","--digits","3"]
        self.cli("export_macros.py",*args,code=2)
        self.source.write_text('[{"model":"Model 2","estimate":"1.2345e-2"}]')
        self.cli("export_macros.py",*args)
        self.assertIn(r"\newcommand{\ResModelTwoEstimate}{0.012}",macros.read_text())
        self.cli("export_macros.py",*args,code=2)
