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

    def test_macro_rejects_nonfinite_and_no_overwrite(self):
        self.source.write_text('[{"model":"Model 2","estimate":"nan"}]')
        macros=self.root/"metrics.tex"
        args=[self.source,macros,"--key-cols","model","--val-cols","estimate","--digits","3"]
        self.cli("export_macros.py",*args,code=2)
        self.source.write_text('[{"model":"Model 2","estimate":"1.2345e-2"}]')
        self.cli("export_macros.py",*args)
        self.assertIn(r"\newcommand{\ResModelTwoEstimate}{0.012}",macros.read_text())
        self.cli("export_macros.py",*args,code=2)
