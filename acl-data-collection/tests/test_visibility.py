import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from audit_visibility import audit


class Visibility(unittest.TestCase):
    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.p = Path(work.name) / "views"
        self.q = Path(work.name) / "events"
        self.x = dict(id="a", split="dev", context=["untold", ""], history=[])
        self.y = dict(self.x, id="b", history=[["q", "yes"]])

    def emit(self, *rows):
        self.p.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return self.p

    def test_visibility_and_privacy(self):
        d = audit(self.emit(self.x, self.y, dict(self.y, id="c", split="train")))
        self.assertNotIn("untold", json.dumps(d))
        g = d["splits"]["dev"]
        self.assertEqual((g["repeated_elsewhere"], g["extension_elsewhere"],
                          g["extension_in_split"]), (1, 1, 1))

    def test_exact_single_turn(self):
        res = audit(self.emit(self.x, dict(self.y, context=["different", ""]),
                              dict(self.y, id="c", history=self.y["history"] * 2)))
        self.assertEqual(res["splits"]["dev"]["extension_in_split"], 0)

    def test_duplicate_views_and_ambiguous_event(self):
        self.q.write_text('{"id":"b","event":false}\n{"id":"a","event":true}\n')
        report = audit(self.emit(self.x, dict(self.x, id="b")), self.q)["splits"]["dev"]
        self.assertEqual(report["conflicting_event_views"], 1)
        self.assertEqual(report["in_split_event"]["unexposed"], {"true": 1, "false": 1})

    def test_labels_separate(self):
        self.emit(self.x)
        for event in ['{"id":"b","event":true}', '{"id":"a","event":0}']:
            self.q.write_text(event)
            with self.assertRaises(ValueError):
                audit(self.p, self.q)

    def test_reject_ambiguous_inputs(self):
        for data in [(), (self.x, self.x), (dict(self.x, gold=True),), (dict(self.y, history=[""]),)]:
            with self.assertRaises(ValueError):
                audit(self.emit(*data))
        self.p.write_text('{"id":"bad",' + json.dumps(self.x)[1:])
        with self.assertRaises(ValueError):
            audit(self.p)
