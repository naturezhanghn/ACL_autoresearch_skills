"""Small adversarial fixtures for revision checks. No network or model is needed."""
import importlib.util
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_revision_numbers.py"
SPEC = importlib.util.spec_from_file_location("checker", SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def entry(*paths, operation="value", **kwargs):
    return dict(source="saved", paths=[list(p) if isinstance(p, tuple) else [p] for p in paths],
                operation=operation, **kwargs)


class ExactTest(unittest.TestCase):
    def test_exact_display(self):
        src = dict(saved=checker.read_json(b'{"q":"69/4","x":0.065,"y":-0.075,"z":472320}'))
        for path, places, style, text in [("q", 2, "fixed", "17.25"), ("x", 2, "signed", "+0.06"),
                                          ("y", 2, "signed", "-0.08"), ("z", 0, "grouped", "472,320")]:
            self.assertEqual(checker.render(entry(path, places=places, style=style), src), text)

    def test_arithmetic(self):
        src = {"saved": {"a": 5, "b": [3, 1], "d": 14}}
        cases = [("ratio", [("b", 1), "d"], "fraction", "1/14"),
                 ("sum", ["a", ("b", 0), ("b", 1)], "words", "nine"),
                 ("difference", [("b", 0), "a"], "fixed", "-2")]
        for op, paths, style, expected in cases:
            self.assertEqual(checker.render(entry(*paths, operation=op, style=style), src), expected)
        self.assertEqual(checker.render(entry(("b", 0), "a", operation="reduction", scale=100), src), "40")

    def test_reject_invalid_data(self):
        for blob in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"v":Infinity}'):
            with self.assertRaises(ValueError):
                checker.read_json(blob)
        for v in (True, False, "1e1234", "1/0", "NaN", "3 cats", {}, None):
            with self.assertRaises((ValueError, ArithmeticError)):
                checker.lookup({"a": v}, ["a"])

    def test_strict_paths_and_options(self):
        src = {"saved": {"a": [1], "b": 0}}
        for field in (entry(("a", -1)), entry(("a", True)), entry(("a", "0")), entry(("a", 1)),
                      entry("missing"), entry("b", "b", operation="ratio"), entry("b", places=True),
                      entry("b", scale=2), entry("b", style="other"), entry("b", place=0)):
            with self.assertRaises(ValueError):
                checker.render(field, src)

    def test_no_numeric_substrings(self):
        for value in ("+17", "-17", "0.17", "17.5", "17,000", "170", "17th", "17/23", "117"):
            self.assertEqual(checker.locate("value was " + value + " correct", "value was {n} correct",
                                            {"n": "17"})[1], 0)
        for value in ("+17", "-17", "0.17", "17.5", "17,000", "170"):
            self.assertEqual(checker.locate(value + " acceptable cases", "{n} acceptable cases", {"n": "17"})[1], 0)
            self.assertEqual(checker.locate("answers numbered " + value, "answers numbered {n}", {"n": "17"})[1], 0)

    def test_explicit_percent_and_separated_sign(self):
        self.assertEqual(checker.locate("score reached 17%", "score reached {x}", {"x": "17"})[1], 0)
        self.assertEqual(checker.locate("score reached 17%", "score reached {x}%", {"x": "17"})[1], 1)
        self.assertEqual(checker.locate("- 17 points gained", "{x} points gained", {"x": "17"})[1], 0)

    def test_length_needs_array(self):
        data = {"saved": {"p": [1, 3, 3], "d": "abc"}}
        self.assertEqual(checker.render(entry("p", operation="length"), data), "3")
        with self.assertRaises(ValueError):
            checker.render(entry("d", operation="length"), data)

    def test_margin_hyphen_and_signs(self):
        self.assertEqual(checker.normalize("The diﬀer-\nence is −0.075"), "The difference is -0.075")
        self.assertEqual(checker.locate("Wins were 3–5", "Wins were {a}–{b}", {"a": "3", "b": "5"})[1], 1)

    def test_context_and_tokens(self):
        for phrase in ["{a}", "from {a}", "number of choices {a} and {a}", "other choices {b}",
                       "other choices {a} {unused}", "chosen number {{a}}"]:
            with self.assertRaises(ValueError):
                checker.locate("other choices 1", phrase, {"a": "1"})


@unittest.skipUnless(importlib.util.find_spec("pymupdf"), "requires PyMuPDF")
class ManifestTest(unittest.TestCase):
    def setUp(self):
        import pymupdf
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.doc = self.root / "paper.pdf"
        self.results = self.root / "results.json"
        self.manifest = self.root / "checked.json"
        with pymupdf.open() as doc:
            p = doc.new_page()
            p.insert_text((54, 54), "The difference is +25.0% on four tests.")
            p.insert_text((54, 81), "All models pass four tests.")
            p.insert_text((54, 99), "All models pass four tests.")
            doc.new_page().insert_text((54, 54), "The difference is -25.0% on four tests.")
            self.doc.write_bytes(doc.tobytes())
        self.results.write_bytes(b'{"passes":1,"total":4}')
        self.row = dict(id="R1", page=1, phrase="The difference is {rate}% on {n} tests.",
                        values=dict(rate=entry("passes", "total", operation="ratio", scale=100,
                                               places=1, style="signed"), n=entry("total", style="words")))
        self.spec = dict(pdf=self.ref(self.doc), sources=dict(saved=self.ref(self.results)), claims=[self.row])

    def ref(self, p):
        return dict(path=p.name, sha256=sha256(p.read_bytes()).hexdigest())

    def check(self):
        self.manifest.write_text(json.dumps(self.spec), encoding="utf-8")
        return checker.audit(self.root, self.manifest.name)

    def test_read_only_check(self):
        result = self.check()
        self.assertEqual(result["status"], "LOCATED")
        self.assertEqual(result["selected_values"], 2)
        self.assertEqual(self.spec["pdf"], self.ref(self.doc))

    def test_wrong_page_and_sign(self):
        self.row["page"] = 2
        self.assertEqual(self.check()["unresolved"], ["R1"])
        self.row["page"] = 1
        self.row["values"]["rate"]["style"] = "fixed"
        self.assertEqual(self.check()["status"], "BLOCKED")
        self.row["page"] = True
        with self.assertRaises(ValueError):
            self.check()

    def test_stale_pdf_and_source(self):
        for fi in (self.doc, self.results):
            before = fi.read_bytes()
            fi.write_bytes(before + b" ")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                self.check()
            fi.write_bytes(before)

    def test_changed_operand_fresh_hash(self):
        self.results.write_bytes(b'{"passes":2,"total":4}')
        self.spec["sources"]["saved"] = self.ref(self.results)
        report = self.check()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertEqual(report["references"][0]["values"]["rate"], "+50.0")

    def test_ambiguous_phrase(self):
        self.row["phrase"] = "All models pass {n} tests"
        self.row["values"].pop("rate")
        report = self.check()
        self.assertEqual(report["references"][0]["matches"], 2)
        self.assertEqual(report["status"], "BLOCKED")

    def test_repeated_and_unused_references(self):
        self.spec["claims"].append(self.row)
        with self.assertRaisesRegex(ValueError, "ID"):
            self.check()
        self.spec["claims"][1] = dict(self.row, id="R2")
        with self.assertRaisesRegex(ValueError, "duplicate phrase"):
            self.check()
        self.spec["claims"].pop()
        more = self.root / "unused.json"
        more.write_bytes(b"{}")
        self.spec["sources"]["other"] = self.ref(more)
        with self.assertRaisesRegex(ValueError, "unused"):
            self.check()

    def test_file_boundary(self):
        link = self.root / "link.json"
        link.symlink_to(self.results)
        for name in ("../results.json", str(self.results), "link.json", "./results.json", "a\\b.json"):
            self.spec["sources"]["saved"]["path"] = name
            with self.assertRaises(ValueError):
                self.check()

    def test_detect_interleaved_modification(self):
        real = checker.page_text
        def modify(page):
            self.results.write_bytes(b"{}")
            return real(page)
        with patch.object(checker, "page_text", modify), self.assertRaisesRegex(ValueError, "changed during"):
            self.check()

    def test_exit_status(self):
        for page, status, code in ((1, "LOCATED", 0), (2, "BLOCKED", 3)):
            self.row["page"] = page
            self.manifest.write_text(json.dumps(self.spec), encoding="utf-8")
            p = subprocess.run([sys.executable, "-B", SCRIPT, "--root", self.root,
                                "--manifest", self.manifest.name], capture_output=True, text=True)
            self.assertEqual(p.returncode, code, p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"], status)


if __name__ == "__main__":
    unittest.main()
