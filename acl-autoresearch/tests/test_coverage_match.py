from fractions import Fraction as Q
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import coverage_match as cm


def fixture():
    dev = [dict(id="d" + str(i), cluster="A", score=s, release=i < 2)
           for i, s in enumerate(["4/5", 0.3, "3/10", 0])]
    test = [dict(id="t" + str(i), cluster="B", score=s, release=r, correct=x, reference_correct=y)
            for i, (s, r, x, y) in enumerate([
                (3, 1, 1, 0), (2, 1, 0, 1), (2, 0, 1, None), (0, 1, 0, 1), (2, 0, 1, None)])]

    def roster(rows, split):
        return [dict(id=r["id"], cluster=r["cluster"], split=split) for r in rows]
    return roster(dev, "dev"), dev, roster(test, "test"), test


class CoverageTests(unittest.TestCase):
    def test_nearest_count_prefers_more_without_splitting_ties(self):
        a, b, _, _ = fixture()
        r = cm.fit(a, b)
        self.assertEqual((r["cutoff"], r["dev_selected"], r["target_dev"]), ("3/10", 3, 2))
        self.assertEqual(r, cm.fit(reversed(a), reversed(b)))

    def test_decompose_joint_hits_and_population(self):
        a, b, c, d = fixture()
        f = cm.fit(a, b)
        p = cm.evaluate(f, a, b, c, d)
        self.assertEqual(p, cm.evaluate(f, a, b, reversed(c), reversed(d)))
        q = p["reference_minus_candidate"]
        self.assertEqual([q[k] for k in ("both", "fixes", "harms", "net_correct")], [2, 1, 1, -1])
        self.assertEqual(q["reference_only"]["correct"], 1)
        self.assertEqual(q["candidate_only"]["correct"], 2)
        self.assertEqual(p["candidate_on_reference_mask"]["correct"], 1)
        self.assertEqual(p["test_rank_diagnostic"]["exact_hit_range"], [2, 3])

    def test_holdout_target_cannot_change_fit(self):
        a, b, c, d = fixture()
        f = cm.fit(a, b)
        p = cm.evaluate(f, a, b, c, d)
        for row in d:
            row.update(release=0, reference_correct=None)
        r = cm.evaluate(f, a, b, c, d)
        self.assertEqual(p["fit_sha256"], r["fit_sha256"])
        self.assertEqual(p["frozen_candidate"], r["frozen_candidate"])
        self.assertEqual(r["test_rank_diagnostic"]["k"], 0)
        self.assertIsNone(r["reference"]["accuracy"])

    def test_zero_dev_target(self):
        a, b, c, d = fixture()
        for r in b:
            r["release"] = False
        f = cm.fit(a, b)
        self.assertIsNone(f["cutoff"])
        self.assertIsNone(cm.evaluate(f, a, b, c, d)["frozen_candidate"]["accuracy"])

    def test_receipt_rejects_other_data_and_edited_cutoff(self):
        a, b, c, d = fixture()
        f = cm.fit(a, b)
        for bad in [dict(f, cutoff="39/100"), dict(f, dev_selected=3.0), dict(f, target_dev=3)]:
            with self.assertRaisesRegex(ValueError, "receipt"):
                cm.evaluate(bad, a, b, c, d)
        b[0]["score"] = "0.81"
        with self.assertRaisesRegex(ValueError, "receipt"):
            cm.evaluate(f, a, b, c, d)

    def test_missing_all_arms_is_still_an_error(self):
        a, b, c, d = fixture()
        f = cm.fit(a, b)
        with self.assertRaisesRegex(ValueError, "membership"):
            cm.evaluate(f, a, b, c, d[:-1])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            cm.fit(a + [a[0]], b)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            cm.fit(a, b[:-1] + [b[0]])
        with self.assertRaisesRegex(ValueError, "wrong roster"):
            cm.fit(c, b)

    def test_leaks_and_invalid_roles(self):
        a, b, c, d = fixture()
        f = cm.fit(a, b)
        for field in ["cluster", "id"]:
            _, _, c, d = fixture()
            c[0][field] = d[0][field] = a[0][field]
            with self.assertRaisesRegex(ValueError, "overlap"):
                cm.evaluate(f, a, b, c, d)
        b[0].update(correct=0)
        with self.assertRaisesRegex(ValueError, "exactly"):
            cm.fit(a, b)

    def test_invalid_decisions(self):
        for field, val in [("correct", None), ("correct", 1.0), ("release", "1"),
                           ("reference_correct", None), ("release", 0), ("id", "a ")]:
            a, b, c, d = fixture()
            d[0][field] = val
            with self.assertRaises(ValueError):
                cm.evaluate(cm.fit(a, b), a, b, c, d)

    def test_scores_are_exact_and_finite(self):
        for x in [False, None, "nan", float("inf"), "1/0", "2e9999999", "-7/3x", ""]:
            with self.assertRaises(ValueError):
                cm.exact(x)
        self.assertEqual(cm.exact(".90"), cm.exact("9/10"))
        self.assertEqual(cm.exact("-5.0e-1"), -Q(1, 2))
        self.assertEqual(cm.top_k([".1", ".10000000000000001"], [1, 0], 1)["ties"], 1)

    def test_finite_rank_envelopes_against_all_subsets(self):
        scores = [3, 3, 2, 2, 2, 0]
        for labels in product((0, 1), repeat=len(scores)):
            for k in range(len(scores) + 1):
                best = sorted(scores, reverse=True)[:k]
                hits = [sum(labels[i] for i in pos) for pos in combinations(range(len(scores)), k)
                        if [scores[i] for i in pos] == best]
                r = cm.top_k(scores, labels, k)
                self.assertEqual(r["exact_hit_range"], [min(hits), max(hits)])
                self.assertEqual(Q(r["expected_hits"]), Q(sum(hits), len(hits)))

    def test_one_boundary_tie(self):
        v = cm.top_k([0, 0, 0], [1, 0, 0], 2)
        self.assertEqual((v["exact_hit_range"], v["expected_hits"]), ([0, 1], "2/3"))
        with self.assertRaises(ValueError):
            cm.top_k([0], [1], 2)

    def test_cli_two_phases_and_duplicate_key(self):
        a, b, c, d = fixture()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for file, rows in zip(["a", "b", "c", "d"], [a, b, c, d]):
                (root/file).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            def call(cmd, *more):
                args = [sys.executable, cm.__file__, cmd, "--dev-roster", "a", "--dev", "b", *more]
                return subprocess.run(args, cwd=tmp, capture_output=True, text=True)
            result = call("fit")
            self.assertEqual(result.returncode, 0, result.stderr)
            (root/"receipt").write_text(result.stdout, encoding="utf-8")
            res = call("evaluate", "--receipt", "receipt", "--test-roster", "c", "--test", "d")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(json.loads(res.stdout), cm.evaluate(cm.fit(a, b), a, b, c, d))
            (root/"b").write_text('{"id":"a","id":"a"}', encoding="utf-8")
            self.assertIn("duplicate JSON", call("fit").stderr)


if __name__ == "__main__":
    unittest.main()
