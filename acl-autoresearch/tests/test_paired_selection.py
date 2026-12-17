import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import paired_selection as sel


def fixture():
    return [dict(arm=a, id=i, cluster=k, value=1 if a == "a" else 0)
            for a in ("a", "b") for i, k in enumerate(("P", "Q", "Q"))]


class PairedTests(unittest.TestCase):
    def select(self, rows, **kw):
        return sel.select(rows, draws=24, seed=44, **kw)

    def test_shared_membership_including_repeats(self):
        seen = []

        def fitted(arm, sample):
            seen.append((arm, tuple(x["id"] for x in sample)))
            return np.int64(len(sample)), np.float64(-int(arm == "a"))

        r = self.select(fixture(), refit=fitted)
        self.assertEqual(r["wins"], {"a": 0, "b": 24})
        self.assertEqual((r["primary_ties"], r["ties_after_criteria"]), (24, 0))
        self.assertEqual([t for a, t in seen if a == "a"], [t for a, t in seen if a == "b"])
        self.assertIn(("b", (1, 2, 1, 2)), seen)
        self.assertIn(("a", (0, 0)), seen)
        self.assertEqual(len(seen), 48)

    def test_fixed_means_use_every_row(self):
        z = fixture()
        for v in z:
            v["value"] = int(v["cluster"] == "P") if v["arm"] == "a" else 0.4
        obs = []
        r = self.select(z, observe=obs.append)
        self.assertEqual(r, self.select(reversed(z)))
        self.assertEqual([x["winner"] for x in obs if x["n_items"] == 3],
                         ["b"] * sum(x["n_items"] == 3 for x in obs))
        self.assertTrue(any(x["n_items"] == 3 for x in obs))
        self.assertEqual(24, sum(r["wins"].values()))
        self.assertNotEqual(r["draw_sequence_sha256"],
                            sel.select(z, draws=24, seed=45)["draw_sequence_sha256"])

    def test_exact_ties_and_order(self):
        r = self.select(fixture(), refit=lambda a, x: 0, arm_order=["b", "a"])
        self.assertEqual(r["wins"]["b"], 24)
        self.assertEqual(r["led_primary_including_ties"], {"a": 24, "b": 24})
        self.assertEqual(r["ties_after_criteria"], 24)
        for order in (["b", "b"], ["a"], ["a", "b", "c"]):
            with self.assertRaises(ValueError):
                self.select(fixture(), arm_order=order)

    def test_panel_errors(self):
        x = fixture()
        for rows in ([], x[:3], x[:-1], x + x[:1], x[:5] + [dict(x[5], cluster="P")],
                     [dict(t, cluster=0) for t in x], x[1:] + [dict(x[0], id=True)],
                     x[1:] + [dict(x[0], id="0")], x[1:] + [dict(x[0], cluster=" ")]):
            with self.assertRaises(ValueError):
                self.select(rows)

    def test_missing_across_arms(self):
        rows = fixture()
        self.select(rows, roster=rows[:3])
        with self.assertRaisesRegex(ValueError, "frozen roster"):
            self.select([r for r in rows if r["id"] != 2], roster=rows[:3])

    def test_invalid_values(self):
        for v in (True, None, float("inf"), float("nan"), "3"):
            rows = fixture()
            rows[0]["value"] = v
            with self.assertRaises(ValueError):
                self.select(rows)
        with self.assertRaisesRegex(ValueError, "dimensions"):
            self.select(fixture(), refit=lambda arm, obs: 2 if arm == "a" else (2, 3))
        for draws, seed in [(True, 4), (0, 7), (3, -1), (2, 0.5)]:
            with self.assertRaises(ValueError):
                sel.select(fixture(), seed=seed, draws=draws)

    def test_trace_equality_is_multiset_equality(self):
        def run(trace):
            return sel.verify_draws(fixture(), trace, draws=1)
        a = dict(draw=0, arm="a", parents=["P", "Q"])
        b = dict(draw=0, arm="b", parents=["Q", "P"])
        self.assertTrue(run([b, a])["paired_parent_multiplicities"])
        for q in ([a, dict(b, parents=["Q", "Q"])], [a], [a, b, a], [dict(a, draw=-1), b],
                  [a, dict(b, arm="c")], [a, dict(b, parents=["Q"])],
                  [a, dict(b, parents=["R", "P"])]):
            with self.assertRaises(ValueError):
                run(q)

    def test_same_support_different_multiplicity(self):
        rows = fixture() + [dict(arm=a, id=3, cluster="R") for a in ("a", "b")]
        with self.assertRaisesRegex(ValueError, "unpaired"):
            sel.verify_draws(rows, [dict(draw=0, arm="a", parents=["Q", "Q", "P"]),
                                    dict(draw=0, arm="b", parents=["Q", "P", "P"])], draws=1)

    def test_partitions(self):
        self.assertEqual(sel.check_disjoint(fit=[3, 3], select=[4], test=[2])["fit"], 1)
        for cuts in (dict(fit=[3], test=[3]), dict(fit=["3"], test=[3]),
                     dict(fit=[3], test=[]), dict(fit=[3]), dict(fit=[3], test="id")):
            with self.assertRaises(ValueError):
                sel.check_disjoint(**cuts)

    def test_transitions_preserve_counts(self):
        values = (1, 0, -1)
        x = sel.transitions([dict(id=i * 3 + j, before=a, after=b, count=2)
                             for i, a in enumerate(values) for j, b in enumerate(values)])
        self.assertEqual(x["total"], 18)
        self.assertEqual(x["strict_reversals"], 4)
        self.assertEqual(x["tie_broken"], 4)
        self.assertEqual(x["became_tied"], 4)
        self.assertEqual(x["tie_preserved"], 2)
        self.assertEqual(x["strict_preserved"], 4)
        self.assertEqual(x["before_to_after"]["tie"]["loss"], 2)

    def test_bad_transition_records(self):
        a = dict(id=1, before=1, after=0)
        for rows in ([], [a, a], [dict(a, after=None)], [dict(a, count=True)],
                     [dict(a, count=1.1)], [dict(a, count=0)], [dict(a, before=float("nan"))]):
            with self.assertRaises(ValueError):
                sel.transitions(rows)

    def test_cli_valid_and_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp) / "rows"
            data.write_text("\n".join(map(json.dumps, fixture())))
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                sel.main(["means", str(data), "--draws", "6", "--seed", "27"])
            self.assertEqual(json.loads(captured.getvalue())["wins"], {"a": 6, "b": 0})
            data.write_text('{"id":"b","id":"a","before":1,"after":1}\n')
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
                sel.main(["transitions", str(data)])
            self.assertEqual(err.exception.code, 2)


    def test_frozen_candidate_missing_in_both_inputs(self):
        log = [dict(arm=a, draw=0, parents=["P", "Q"]) for a in ("a", "b")]
        with self.assertRaisesRegex(ValueError, "declared"):
            sel.verify_draws(fixture(), log, draws=1, arm_order=["a", "b", "c"])

    def test_observed_trace_matches_reordered_trace(self):
        rec = []
        result = self.select(fixture(), observe=rec.append)
        trace = [{"draw": q["draw"], "arm": arm, "parents": q["sampled_parents"][::-1]}
                 for q in rec for arm in result["arm_order"]]
        other = sel.verify_draws(fixture(), reversed(trace), draws=24)
        self.assertEqual(other["multiset_sequence_sha256"], result["multiset_sequence_sha256"])
        for q in rec:
            self.assertEqual(q["scores"]["a"][0], q["score_denominator"])

    def test_no_cross_sample_corruption(self):
        data = [dict(r, bucket=[0]) for r in fixture()]
        def evaluate(arm, sample):
            for s in sample:
                with self.assertRaises(TypeError):
                    s["value"] = 0
                self.assertEqual([0], s["bucket"])
                s["bucket"].append(1)
            return 0
        self.select(data, refit=evaluate)
        self.assertTrue(all(d["bucket"] == [0] for d in data))

    def test_integral_means(self):
        data = [dict(r, value=2**53 + (r["arm"] == "b")) for r in fixture()]
        r = self.select(data)
        self.assertEqual(r["wins"]["b"], 24)
        data[0]["value"] = 0.5
        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.select(data)



if __name__ == "__main__":
    unittest.main()
