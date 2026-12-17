from copy import deepcopy
from importlib.util import find_spec
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_sources import verify_papers


@unittest.skipIf(find_spec("pymupdf") is None, "PyMuPDF optional")
class TableTest(unittest.TestCase):
    def setUp(self):
        import pymupdf
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        path = self.root / "paper.pdf"
        with pymupdf.open() as doc:
            for number in (1, 2):
                page = doc.new_page()
                page.insert_text((70, 50), "The Importance of Row Identity")
                for j, values in enumerate([("Task", "A", "B", "C"), ("Pair One", "-1.23", "2.20", "2.20"),
                                            ("Pair Two", "2.20", "2.20", "-1.23")]):
                    for k, token in enumerate(values):
                        page.insert_text((80 + 70*k, 110 + 21*j), token)
                page.insert_text((80, 185), f"Table {number}: Paired differences across three methods.")
            doc.save(path)
        self.table = dict(page=1, caption="Table 1: Paired differences across", scope="Test only",
                          columns=["A", "B", "C"],
                          rows=[dict(label="Pair One", values=["-1.23", "2.20", "2.20"],
                                     maximum=["B", "C"], minimum=["A"])])
        self.record = dict(title="The Importance of Row Identity", paper_id="2025.acl-long.49", year=2025,
                           claim="Software test only.", pdf_path=path.name, source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                           page_anchors=[[1, "Table 1", "2.20"], [2, "Table 2"]], table_checks=[self.table])

    def run_check(self, spec):
        return verify_papers(self.root, [dict(self.record, table_checks=[spec])])

    def test_literal_ranks(self):
        result = self.run_check(self.table)["papers"][self.record["paper_id"]]["verified_tables"]
        self.assertEqual(result[0]["rows"]["Pair One"]["A"]["display"], "-1.23")
        self.assertLess(result[0]["rows"]["Pair One"]["A"]["box"][0], result[0]["rows"]["Pair One"]["C"]["box"][0])

    def test_reject_same_page_numbers(self):
        for change in [dict(maximum=["C"]), dict(minimum=["B"]), dict(label="Pair Two"),
                       dict(values=["2.20", "2.20", "-1.23"]), dict(values=["1.23", "2.20", "2.20"]),
                       dict(values=["-1.23", "2.2", "2.20"]), dict(values=[-1.23, "2.20", "2.20"])]:
            with self.assertRaises(ValueError):
                self.run_check(dict(self.table, rows=[dict(self.table["rows"][0], **change)]))

    def test_bad_metadata_and_layout(self):
        for change in [dict(columns=["A", "C", "B"]), dict(columns=["A", "A", "C"]),
                       dict(page=True), dict(page=2), dict(page=4), dict(caption="Table 1:"),
                       dict(rows=[]), dict(scope=""), dict(rows=self.table["rows"]*2)]:
            with self.assertRaises(ValueError):
                self.run_check(dict(self.table, **change))
        with self.assertRaises(ValueError):
            verify_papers(self.root, [{"table_checks": [deepcopy(self.table)]}])


if __name__ == "__main__":
    unittest.main()
