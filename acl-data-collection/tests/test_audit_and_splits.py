import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
VALID = "VALID_OR_EQUIVALENT"
ERROR = "ERROR_OR_HALLUCINATION"


class DataWorkflows(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.d = Path(self.temp.name)
        self.src = self.d / "items.csv"
        with self.src.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["id", "condition", "prompt", "gold", "output"])
            for i in range(4):
                writer.writerow([i, "system_$A", 'First line, "quoted"\r\nsecond line', "β", f"answer {i}"])
        self.packet = self.d / "packet"
        self.run_cli("human_audit_kit", "sample", "--input", self.src, "--out-dir", self.packet, "--condition-col", "condition")
        self.key = self.packet / "blind_key_secret.json"

    def run_cli(self, tool, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPTS / (tool + ".py")), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result

    def form(self, slot):
        return self.packet / f"blind_sheet_annotator_{slot}.csv"

    def rate(self, slot, transform=None):
        path = self.form(slot)
        with path.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        for row in rows:
            row["human_label"] = VALID
        if transform:
            transform(rows)
        with path.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=rows[0])
            w.writeheader()
            w.writerows(rows)

    def compile(self, a, b, *extra, code=0):
        return self.run_cli("human_audit_kit", "compile", "--key", self.key, "--sheet-a", a, "--sheet-b", b, *extra, code=code)

    def test_disagreement_and_provenance(self):
        self.rate("A")
        self.rate("B", lambda rows: rows[0].update(human_label=ERROR))
        a, b = self.form("A"), self.form("B")
        tex = self.d / "table.tex"
        x = json.loads(self.compile(a, b, "--rater-a-id", "r1", "--rater-b-id", "r2", "--latex-out", tex).stdout)
        self.assertEqual(x["n_items"], 4)
        self.assertEqual(x["percent_agreement"], .75)
        self.assertEqual(x["cohens_kappa"], 0)
        self.assertEqual(len(x["disagreement_ids"]), 1)
        self.assertTrue(x["executed"])
        self.assertEqual(x["sheet_a_sha256"], hashlib.sha256(a.read_bytes()).hexdigest())
        self.assertEqual(x["source_sha256"], hashlib.sha256(self.src.read_bytes()).hexdigest())
        self.assertIn(r"system\_\$A", tex.read_text())
        self.assertGreater(x["by_condition"][0]["categories"][ERROR]["wilson_95ci"][1], 0)
        self.assertFalse(json.loads(self.compile(a,b).stdout)["executed"])

    def test_invalid_forms_constant_kappa(self):
        self.rate("A")
        self.rate("B")
        a, b = self.form("A"), self.form("B")
        self.assertIsNone(json.loads(self.compile(a,b).stdout)["cohens_kappa"])
        self.compile(a,a,code=2)
        self.compile(a,b,"--rater-a-id","r1","--rater-b-id","R1",code=2)
        self.rate("B", lambda rows: rows[0].update(output="wrong item's output"))
        self.compile(a,b,code=2)
        self.rate("A", lambda rows: rows.append(rows[0]))
        self.compile(a,b,code=2)

    @unittest.skipUnless(shutil.which("node"), "JavaScript runtime unavailable")
    def test_browser_multiline_roundtrip(self):
        html = (self.packet / "blind_workbench.html").read_text()
        script = re.search(r"<script>(.*?)</script>", html, re.S)[1]
        js = self.d / "workbench.js"
        js.write_text('const fs=require("fs"); const Blob=require("buffer").Blob; let blob; const document={getElementById:()=>({}), createElement:()=>({click(){}})}; const URL={createObjectURL:b=>{blob=b;return "test"}};\n' + script +
                      '\nparseCSV(fs.readFileSync(process.argv[2],"utf8")); rows.forEach(r=>r.human_label="VALID_OR_EQUIVALENT");exportCSV();blob.text().then(x=>fs.writeFileSync(process.argv[3],x));')
        path = self.d / "completed.csv"
        p = subprocess.run(["node", str(js), str(self.form("A")), str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.rate("B")
        self.compile(path, self.form("B"))

    def test_split_leakage(self):
        train, dev = self.d / "train.jsonl", self.d / "dev.jsonl"
        train.write_text('{"id":"x","doc":"d1","text":"NLP   Evaluation"}\n', encoding="utf8")
        clean = self.d / "clean.json"
        dev.write_text('{"id":"y","doc":"d2","text":"new"}\n', encoding="utf8")
        args = ["--split", "train="+str(train), "--split","dev="+str(dev),"--id-col","id","--group-col","doc","--text-col","text","--source","test corpus","--license","CC0","--revision","v1"]
        self.run_cli("check_leakage", *args, "--output",clean)
        record = json.loads(clean.read_text())
        self.assertEqual(record["status"], "PASS")
        self.assertEqual(record["splits"]["dev"]["sha256"],hashlib.sha256(dev.read_bytes()).hexdigest())
        dev.write_text('{"id":"y","doc":"d1","text":"nlp evaluation"}\n', encoding="utf8")
        self.run_cli("check_leakage", *args, "--output",self.d/"bad.json",code=1)
        self.assertEqual({x["field"] for x in json.loads((self.d/"bad.json").read_text())["overlap_counts"]},{"text","group"})

    def test_parent_ids_and_ambiguous_normalization(self):
        paths = [self.d / (s + ".jsonl") for s in ("train", "test")]
        rows = [
            {"id": "a", "text": "US", "label": 0, "doc": 1, "parent": "a", "speaker": 1},
            {"id": "b", "text": "us", "label": 1, "doc": 2, "parent": "b", "speaker": 2},
            {"id": "c", "text": "other", "label": 0, "doc": 3, "parent": "c", "speaker": 3},
        ]
        args = ["--split", "train=" + str(paths[0]), "--split", "test=" + str(paths[1]),
                "--id-col", "id", "--text-col", "text", "--label-col", "label", "--group-col", "doc",
                "--lineage-col", "parent", "--lineage-col", "speaker", "--license", "unknown",
                "--source", "test", "--revision", "v1"]
        paths[0].write_text("".join(json.dumps(x) + "\n" for x in rows[:2]))
        paths[1].write_text(json.dumps(rows[2]))
        report = self.d / "audit.json"
        self.run_cli("check_leakage", *args, "--output", report, code=1)
        body = json.loads(report.read_text())
        self.assertEqual(body["status"], "REVIEW")
        self.assertEqual(body["text_audit"]["groups_merging_distinct_strings"], 1)
        self.assertEqual(body["text_audit"]["groups_with_conflicting_labels"], 1)
        self.assertNotIn('"US"', report.read_text())
        self.assertEqual(body["splits"]["train"]["distinct"]["text"], 1)
        paths[1].write_text(json.dumps(dict(rows[2], parent="a", speaker=2)))
        output = self.d / "cross.json"
        self.run_cli("check_leakage", *args, "--output", output, code=1)
        result = json.loads(output.read_text())
        self.assertEqual(result["status"], "OVERLAP")
        self.assertEqual({x["field"] for x in result["overlap_counts"]}, {"lineage:parent", "lineage:speaker"})
        paths[1].write_text('{"id":"c","id":"other"}')
        self.run_cli("check_leakage", *args, "--output", self.d / "invalid.json", code=2)

    def test_snapshot_alias_and_license_failure_leave_retryable_paths(self):
        target, manifest = self.d / "data", self.d / "manifest"
        args = ("--source", self.src, "--source-id", "test", "--revision", "1", "--license", "CC0")
        self.run_cli("acquire_snapshot", *args, "--output", target, "--manifest", target, code=2)
        self.assertFalse(target.exists())
        self.run_cli("acquire_snapshot", *args, "--output", target, "--manifest", manifest,
                     "--license-file", self.d / "absent", code=2)
        self.assertFalse(target.exists())
        self.assertFalse(manifest.exists())
        self.run_cli("acquire_snapshot", *args, "--output", target, "--manifest", manifest)
        self.assertEqual(json.loads(manifest.read_text())["sha256"], hashlib.sha256(target.read_bytes()).hexdigest())

    def test_snapshot_rollback_on_second_publish(self):
        import os
        from unittest.mock import patch
        sys.path.insert(0, str(SCRIPTS))
        from acquire_snapshot import publish_pair
        target, manifest = self.d / "data", self.d / "manifest"
        for force in (False, True):
            if force:
                target.write_bytes(b"previous data")
                manifest.write_bytes(b"previous manifest")
            operation = os.replace if force else os.link
            def fail_manifest(src, dst):
                if Path(dst) == manifest:
                    raise OSError("injected second write failure")
                return operation(src, dst)
            with patch("acquire_snapshot.os." + ("replace" if force else "link"), side_effect=fail_manifest):
                with self.assertRaises(OSError):
                    publish_pair(target, b"new", manifest, b"new manifest", force)
            if force:
                self.assertEqual((target.read_bytes(), manifest.read_bytes()), (b"previous data", b"previous manifest"))
            else:
                self.assertFalse(target.exists())
                self.assertFalse(manifest.exists())
        publish_pair(target, b"new", manifest, b"new manifest", True)
        self.assertEqual((target.read_bytes(), manifest.read_bytes()), (b"new", b"new manifest"))

    def test_snapshot_acquisition_is_immutable_and_hash_bound(self):
        source = self.d / "release.jsonl"
        source.write_text('{"id":"one"}\n', encoding="utf-8")
        output = self.d / "data" / "release.jsonl"
        manifest = self.d / "data" / "acquisition.json"
        expected = hashlib.sha256(source.read_bytes()).hexdigest()
        self.run_cli(
            "acquire_snapshot",
            "--source", source,
            "--output", output,
            "--manifest", manifest,
            "--source-id", "fixture",
            "--revision", "v1",
            "--license", "CC0",
            "--expected-sha256", expected,
        )
        record = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(record["status"], "FROZEN_SNAPSHOT")
        self.assertEqual(record["sha256"], expected)
        self.assertEqual(output.read_bytes(), source.read_bytes())
        self.run_cli(
            "acquire_snapshot",
            "--source", source,
            "--output", output,
            "--manifest", manifest,
            "--source-id", "fixture",
            "--revision", "v2",
            "--license", "CC0",
            code=2,
        )
