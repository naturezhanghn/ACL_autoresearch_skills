"""Location checks are independent of the decision to cite a source."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from verify_sources import present, variants, verify_papers, verify_file
from run_state import stage_gate_checks


class SourceTests(unittest.TestCase):
    def test_signed_values_are_not_substrings(self):
        v = variants("A ﬁne-grained inter-\nvention −2.50 12.575 p = 0.221934")
        self.assertTrue(present("fine-grained intervention", v))
        self.assertTrue(present("-2.50", v))
        for token in ("2.50", "2.57", "0.221", "0.2219"):
            self.assertFalse(present(token, v), token)

    def test_optional_evidence(self):
        self.assertIsNone(verify_papers(Path(), [{}]))
        with self.assertRaises(ValueError):
            verify_papers(Path(), [{}], require_all=True)
        with self.assertRaises(ValueError):
            verify_papers(Path(), [{"pdf_path": "absent.pdf", "year": 2022}])


@unittest.skipIf(importlib.util.find_spec("pymupdf") is None, "PyMuPDF optional")
class PDFSourceTests(unittest.TestCase):
    def setUp(self):
        import pymupdf  # Avoid loading optional native extensions during test discovery.
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "logs").mkdir()
        self.pdf = self.root / "paper.pdf"
        with pymupdf.open() as doc:
            doc.new_page().insert_text((70, 80), "An Experimental Fixture")
            doc.new_page().insert_text((70, 80), "Table 2. Large model 4.71, small model 4.03.")
            doc.save(self.pdf)
        self.record = dict(paper_id="2023.acl-short.101", year=2023, claim="A synthetic example.",
                           title="An Experimental Fixture", pdf_path="paper.pdf",
                           source_sha256=self.sha(self.pdf), page_anchors=[[2, "Table 2", "4.71", "4.03"]])
        self.data = self.root / "logs/literature_evidence.jsonl"
        self.data.write_text(json.dumps(self.record) + "\n")

    @staticmethod
    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def test_title_page_and_identity(self):
        self.assertEqual(verify_file(self.root, self.data)["anchors"], 3)
        for edit in (dict(title="Different Study"), dict(year=2022), dict(source_sha256="0"*64),
                     dict(pdf_path=str(self.pdf)), dict(page_anchors=[]), dict(page_anchors=[[0, "Table 2"]]),
                     dict(page_anchors=[[1, "Table 2"]]), dict(page_anchors=[[True, "Fixture"]]),
                     dict(url="https://aclanthology.org/2023.acl-short.100/")):
            with self.assertRaises(ValueError):
                verify_papers(self.root, [dict(self.record, **edit)])
        fake = deepcopy(self.record)
        fake["paper_id"] = "different"
        with self.assertRaisesRegex(ValueError, "same PDF"):
            verify_papers(self.root, [self.record, fake])

    def test_explicit_printed_title(self):
        changed = dict(self.record, title="A Experimental Fixture")
        explained = dict(changed, pdf_title="An Experimental Fixture",
                         title_difference="Catalog uses A and the title page uses An. Checked the publisher record.")
        entry = verify_papers(self.root, [explained])["papers"][changed["paper_id"]]
        self.assertEqual(entry["title_discrepancy"]["note"], explained["title_difference"])
        for edit in (changed, dict(explained, title_difference=None), dict(explained, pdf_title="Wrong"),
                     dict(explained, title="A Different Fixture"), dict(explained, title="A Fixture"),
                     dict(explained, title="An Experimental Fixture"), dict(explained, year=2021),
                     dict(explained, title="An Experimental Fixture", pdf_title="A Experimental Fixture")):
            with self.assertRaises(ValueError):
                verify_papers(self.root, [edit])

    def test_gate_reloads_source(self):
        result = verify_file(self.root, self.data, require_all=True)
        state = dict(root=str(self.root))
        receipt = self.root / "logs/citation_audit_gate.json"
        receipt.write_text(json.dumps(dict(verdict="PASS", literature_sha256=self.sha(self.data),
                                          source_pages=result)))
        self.assertFalse(stage_gate_checks(state, "citation_audit"))
        self.pdf.write_bytes(self.pdf.read_bytes() + b"\n")
        self.assertTrue(stage_gate_checks(state, "citation_audit"))


if __name__ == "__main__":
    unittest.main()
