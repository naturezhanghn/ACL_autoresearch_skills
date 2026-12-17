import hashlib
import itertools
import json
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rank_baseline as rb


def example():
    roster = [dict(id=i, cluster=c, split=s) for i, c, s in [
        ("a", "q1", "train"), ("b", "q1", "train"), ("z", "q2", "test")]]
    menus = [dict(id=i, counts=v) for i, v in [("a", [3, 1]), ("b", [2, 2]), ("z", [1, 3])]]
    return roster, menus


class RankTests(unittest.TestCase):
    def test_shown_oracle_and_shuffled_are_different(self):
        roster, menus = example()
        out = rb.audit(roster, menus, include_minimax=True)
        self.assertEqual(out["population"]["train"]["clusters"], 1)
        self.assertEqual(out["population"]["test"]["ranked"], 0)
        self.assertEqual(out["population"]["train"]["with_ties"], 1)
        self.assertEqual(out["lengths"]["2"]["weights"]["mean"], ["5/8", "3/8"])
        self.assertEqual(out["lengths"]["2"]["worst_case_tv"], "1/4")
        self.assertEqual([out["tv"]["mean_" + n] for n in ("shown", "oracle_rank", "shuffled")],
                         [3/8, 1/8, 1/4])
        self.assertEqual(out, rb.audit(reversed(roster), reversed(menus), include_minimax=True))

    def test_rank_contract(self):
        roster, menus = example()
        with self.assertRaisesRegex(ValueError, "descending"):
            rb.audit(roster, menus, require_ranked=True)
        menus[-1]["counts"] = [3, 1]
        out = rb.audit(roster, menus, require_ranked=True)
        self.assertEqual(out["tv"]["mean_shown"], out["tv"]["mean_oracle_rank"])
        self.assertEqual(out["population"]["test"]["first_maximum"], 1)

    def test_training_independent_of_test_labels(self):
        roster, menus = example()
        a = rb.audit(roster, menus)
        menus[-1]["counts"] = [10**25, 0]
        b = rb.audit(roster, menus)
        self.assertEqual(a["lengths"]["2"]["weights"], b["lengths"]["2"]["weights"])
        self.assertNotEqual(a["tv"], b["tv"])

    def test_population_failures(self):
        roster, menus = example()
        cases = [(roster + roster[:1], menus), (roster, menus[:-1]), (roster, menus + menus[:1]),
                 (roster, menus + [{"id": "unplanned", "counts": [1]}]),
                 (roster[:-1] + [dict(roster[-1], cluster="q1")], menus),
                 (roster[:-1], menus[:-1]), (roster[-1:], menus[-1:]),
                 (roster[:-1] + [dict(roster[-1], split="dev")], menus),
                 (roster[:-1] + [dict(roster[-1], id=" z")], menus),
                 (roster[:-1] + [dict(roster[-1], split="")], menus),
                 (roster, menus[:-1] + [dict(menus[-1], counts=[4])]),
                 (roster, menus[:-1] + [dict(menus[-1], weight=0)])]
        for r, m in cases:
            with self.subTest(roster=r, menus=m), self.assertRaises(ValueError):
                rb.audit(r, m)

    def test_counts(self):
        for x in [[0, 0], [5, -1], [1., 2], [True, 2], [1, None], [], None, "31", {"c": 2}]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                rb.shares(x)
        self.assertEqual(rb.shares([2, 0]), (F(1), F(0)))

    def test_k_one_and_micro_average(self):
        roster, menus = example()
        roster.extend([dict(id="u", cluster="q1", split="train"), dict(id="v", cluster="q2", split="test")])
        menus.extend([dict(id="v", counts=[12]), dict(id="u", counts=[4])])
        out = rb.audit(roster, menus, include_minimax=True)
        self.assertEqual(out["lengths"]["1"]["worst_case_tv"], "0")
        self.assertEqual(out["tv"]["mean_shown"], 3/16)
        self.assertEqual(out["tv"]["uniform"], 1/8)

    def test_shuffled_formula_exhaustive(self):
        for x, y in [([3, 2, 2, 1], [5, 4, 1, 0]), ([8], [1]), ([1, 0, 0, 0, 0], [4, 1, 1, 1, 0])]:
            p, q = map(rb.shares, [x, y])
            brute = [rb.tv(p, a) for a in itertools.permutations(q)]
            self.assertEqual(rb.random_order_tv(p, q), sum(brute)/len(brute))
            self.assertGreaterEqual(rb.random_order_tv(p, q), rb.tv(p, rb.shares([1]*len(x))))

    def test_training_optimum_against_simplex_grid(self):
        # Check every training triple from a small decreasing simplex. All
        # competitors include unsorted profiles and the empirical optimum.
        grid = [rb.shares([a, b, 6-a-b]) for a in range(7) for b in range(7-a)]
        pts = [p for p in grid if tuple(sorted(p, reverse=True)) == p]
        for vectors in itertools.combinations_with_replacement(pts, 3):
            mean, optimum = rb.fit_ranked(vectors)
            loss = lambda x: sum(rb.tv(x, p) for p in vectors)
            self.assertEqual(sum(optimum), 1)
            self.assertEqual(tuple(sorted(optimum, reverse=True)), optimum)
            self.assertLessEqual(loss(optimum), loss(mean))
            self.assertLessEqual(loss(optimum), min(map(loss, grid)))
            self.assertEqual(optimum, rb.fit_ranked(list(reversed(vectors)))[1])

    def test_mixed_jump_optimum(self):
        pts = [rb.shares(v) for v in [[6, 0, 0], [3, 3, 0], [2, 2, 2]]]
        _, opt = rb.fit_ranked(pts)
        # The second order statistics sum to 5/6. Interpolation to the third
        # uses a common weight of 1/6 in every coordinate.
        self.assertEqual(opt, (F(7, 12), F(13, 36), F(1, 18)))
        for values in [[], [rb.shares([1, 2])], [(F(1), F(1))], [rb.shares([2, 1]), rb.shares([3])]]:
            with self.assertRaises(ValueError):
                rb.fit_ranked(values)

    def test_minimax_independent_partition_check(self):
        for k in range(1, 11):
            q, radius = rb.minimax(k)
            candidates = []
            for size in range(k):
                for cuts in itertools.combinations(range(1, k), size):
                    parts = (0,) + cuts + (k,)
                    value = sum(F(m-j, m) for j, m in zip(parts, parts[1:]))
                    candidates.append((value-1)/(size+1))
            self.assertEqual(radius, max(candidates))
            self.assertEqual(q, tuple(sorted(q, reverse=True)))
            self.assertEqual(sum(q), 1)
            self.assertGreaterEqual(min(q), 0)
            for m in range(1, k+1):
                self.assertLessEqual(rb.tv(q, rb.shares([1]*m+[0]*(k-m))), radius)

    def test_cli_input_bytes_and_no_overwrite(self):
        roster, menus = example()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            a, b, out = [path / name for name in ["roster", "menus", "out"]]
            for x, seq in [(a, roster), (b, menus)]:
                x.write_text("".join(json.dumps(o)+"\n" for o in seq), encoding="utf-8")
            cmd = [sys.executable, "-B", rb.__file__, "--roster", str(a), "--menus", str(b), "--minimax"]
            args = cmd + ["--out", str(out)]
            subprocess.run(args, capture_output=True, check=True)
            content = out.read_bytes()
            data = json.loads(content)
            self.assertEqual(data["sha256"]["menus"], hashlib.sha256(b.read_bytes()).hexdigest())
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual(content, out.read_bytes())
            for invalid in ['{"id":"a","id":"z","counts":[1]}\n', "\n"]:
                b.write_text(invalid + b.read_text())
                self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
