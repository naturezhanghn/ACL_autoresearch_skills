import argparse
import importlib.util
import json
import tempfile
import unittest
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('analysis',ROOT/'scripts/analyze_results.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)


def options(mode,**kw):
    d=dict(mode=mode,group=[],unit='id',value='v',method='m',baseline='base',treatment='new',score='s',correct='c',truth='g',prediction='p',labels=['A','B','C'],seed=1,bootstrap=100,confidence=.95,bins=2)
    return argparse.Namespace(**(d|kw))


class AnalysisTest(unittest.TestCase):
    def test_paired_constant_shift_and_reproducibility(self):
        rows=[{'id':str(i),'m':name,'v':i+(2 if name=='new'else 0)}for name in ['base','new']for i in range(5)]
        out=m.analyze(rows,options('paired'))
        self.assertEqual(out[0]['estimate'],2);self.assertEqual(out[0]['low'],2);self.assertEqual(out[0]['high'],2)
        self.assertEqual(out,m.analyze(rows,options('paired')))
        with self.assertRaises(ValueError):m.analyze(rows[:-1],options('paired'))
    def test_dependent_rows_are_not_independent_units(self):
        with self.assertRaises(ValueError):m.analyze([{'id':'a','v':1},{'id':'a','v':2}],options('mean'))
        with self.assertRaises(ValueError):m.analyze([{'id':'a','v':1}],options('mean'))
    def test_nonfinite_and_invalid_outcome_rejected(self):
        with self.assertRaises(ValueError):m.analyze([{'id':'a','v':float('nan')},{'id':'b','v':1}],options('mean'))
        with self.assertRaises(ValueError):m.analyze([{'id':'a','s':.5,'c':.5}],options('reliability'))
    def test_risk_coverage_tie_blocks_and_denominators(self):
        out=m.analyze([{'id':str(i),'s':s,'c':c}for i,(s,c)in enumerate([(.9,1),(.9,0),(.2,1)])],options('risk-coverage'))
        self.assertEqual(len(out),2);self.assertAlmostEqual(out[0]['coverage'],2/3)
        self.assertEqual(out[0]['risk'],.5);self.assertAlmostEqual(out[0]['wrong_returned_rate'],1/3)
        self.assertEqual(out[1]['coverage'],1)
    def test_calibration_empty_bin_and_score_one(self):
        out=m.analyze([{'id':'a','s':1,'c':1}],options('reliability'))
        self.assertIsNone(out[0]['accuracy']);self.assertEqual(out[0]['count'],0)
        self.assertEqual(out[1]['accuracy'],1);self.assertEqual(out[1]['ece'],0)
    def test_confusion_missing_class_is_not_zero_rate(self):
        out=m.analyze([{'id':'a','g':'A','p':'B'}],options('confusion'))
        self.assertEqual(len(out),9)
        self.assertEqual(next(r for r in out if r['truth']=='A'and r['prediction']=='B')['rate'],1)
        self.assertIsNone(next(r for r in out if r['truth']=='C')['rate'])
        with self.assertRaises(ValueError):m.analyze([{'id':'a','g':'X','p':'B'}],options('confusion'))


class ConceptPublicationTest(unittest.TestCase):
    def test_png_decoding_and_receipt_collision(self):
        import base64
        import hashlib
        from io import BytesIO
        from PIL import Image
        sys.path.insert(0, str(ROOT / "scripts"))
        from render_concept import publish_png
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "framework.png"
            receipt = output.with_suffix(".metadata.json")
            buf = BytesIO()
            Image.new("RGB", (32, 16)).save(buf, "PNG")
            png = buf.getvalue()
            for data, size in [(b"plain text", "32x16"), (png, "16x16"), (png[:40], "32x16")]:
                with self.assertRaises((ValueError, OSError, SyntaxError)):
                    publish_png(base64.b64encode(data), output, size, {})
                self.assertFalse(output.exists())
                self.assertFalse(receipt.exists())
            receipt.write_text("old receipt")
            with self.assertRaises(FileExistsError):
                publish_png(base64.b64encode(png), output, "32x16", {})
            self.assertFalse(output.exists())
            self.assertEqual(receipt.read_text(), "old receipt")
            receipt.unlink()
            publish_png(base64.b64encode(png), output, "32x16", {})
            self.assertEqual(output.read_bytes(), png)
            self.assertEqual(json.loads(receipt.read_text())["image_sha256"], hashlib.sha256(png).hexdigest())


class ExportTest(unittest.TestCase):
    def call(self, name, *args):
        return subprocess.run([sys.executable,str(ROOT/'scripts'/name),*map(str,args)],capture_output=True,text=True, encoding="utf-8", errors="replace")
    def test_half_up_display_in_both_exports(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "data.csv"
            src.write_text("id,delta\nA,2.675\nB,-1.125\nC,-0.0002\n")
            for name, opts in (("table", ["--columns", "id", "delta"]),
                               ("macros", ["--key-cols", "id", "--val-cols", "delta"])):
                path = root / (name + ".tex")
                value = self.call(f"export_{name}.py", src, path, "--digits", "2", *opts)
                self.assertEqual(value.returncode, 0, value.stderr)
                for n in ("2.68", "-1.13", "0.00"):
                    self.assertIn(n, path.read_text())
                self.assertNotIn("-0.00", path.read_text())
                receipt = json.loads(path.with_suffix(".tex.json").read_text())
                self.assertEqual(receipt["rounding"], "ROUND_HALF_UP")
    def test_export_rejects_nonfinite_and_rounds_csv(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);p=d/'data.json';p.write_text('[{"value": NaN}]')
            out=d/'table.tex';bad=self.call('export_table.py',p,out,'--columns','value')
            self.assertNotEqual(bad.returncode,0);self.assertFalse(out.exists())
            p=d/'data.csv';p.write_text('value\n0.1234567\n1e2e3\n001\n')
            good=self.call('export_table.py',p,out,'--columns','value','--digits','2')
            self.assertEqual(good.returncode,0,good.stderr);self.assertIn('0.12',out.read_text());self.assertNotIn('0.1234567',out.read_text());self.assertIn('1e2e3',out.read_text());self.assertIn('001',out.read_text())
            again=self.call('export_table.py',p,out,'--columns','value')
            self.assertNotEqual(again.returncode,0)
    def test_missing_source_has_clean_failure(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);v=self.call('render_data.py','hist',d/'missing.csv',d/'fig.pdf','--x','value')
            self.assertNotEqual(v.returncode,0);self.assertNotIn('Traceback',v.stderr);self.assertFalse((d/'fig.pdf').exists())

if __name__=='__main__':unittest.main()
