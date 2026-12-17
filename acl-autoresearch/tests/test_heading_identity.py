"""A paper named on page one may still be a different publication."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from verify_sources import locate_title


class HeadingIdentity(unittest.TestCase):
    def setUp(self):
        self.rec = {"paper_id": "source", "title": "Methods for Causal Inference"}
        self.good = ("Proceedings of Example Conference\n177\nMethods for Causal\n"
                     "Inference\nA. Reed¹ and N. Shore²\nDepartment\nAbstract\nPaper body.")

    def test_complete_heading_and_optional_byline(self):
        for names in (["Reed"], ["A. Reed", "N. Shore"], ["Reed", "Shore"]):
            self.assertIsNone(locate_title(dict(self.rec, author_anchors=names), self.good))
        self.assertIsNone(locate_title(self.rec, self.good))

    def test_mentioned_work_is_not_the_paper(self):
        for body in ["We compare with Methods for Causal Inference.",
                     "Other Title\nAbstract\nMethods for Causal Inference\nA. Reed",
                     "Other Title\n1 Introduction\nMethods for Causal Inference",
                     "Other Title\nAbstract — We cite\nMethods for Causal Inference\nReed"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                locate_title(self.rec, body)

    def test_partial_heading_rejected(self):
        for text in ("Other Methods for Causal Inference", "Methods for Causal Inference Revisited"):
            with self.assertRaises(ValueError):
                locate_title(self.rec, text)

    def test_author_missing_or_present_in_body_only(self):
        for name in ("E. Shore", "Ree", "Shor", "Other Author"):
            with self.assertRaises(ValueError):
                locate_title(dict(self.rec, author_anchors=[name]), self.good+"\n"+name)

    def test_invalid_anchor_list(self):
        for invalid in ("name", [True], [], ["  "], ["Reed", "Reed"], ["Reed", "REED"]):
            with self.assertRaises(ValueError):
                locate_title(dict(self.rec, author_anchors=invalid), self.good)

    def test_title_not_used_for_author_match(self):
        with self.assertRaises(ValueError):
            locate_title(dict(self.rec, author_anchors=["Causal"]), self.good)
