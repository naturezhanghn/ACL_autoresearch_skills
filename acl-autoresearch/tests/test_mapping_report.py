"""Decision checks for registered mapping experiments. No model or network required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(S))
from contract_lib import load_structured
import mapping_report as report


class MappingStudyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.plan = load_structured(S.parent / "assets/trl-binary.example.yaml")
        self.plan["seeds"] = [2, 23]
        self.name = self.plan["mapping_study"]["primary_dataset"]
        self.arms = report.mapping_arms(self.plan)
        self.spec = dict(models=[dict(health_evidence_path="p.jsonl")], datasets=[dict(evidence_path="y.jsonl")],
                         result_replay=dict(predictions={x: dict(field=x) for x in self.arms}))
        self.labels = []
        self.pred = []
        table = {}
        for order, mode in enumerate(("direct", "reversed")):
            table[mode] = dict(paired={x: dict(estimate=order * 1., low=.5 if order else -.01,
                                              high=1. if order else .01) for x in self.arms[1:]})
            for i in range(2):
                item = mode + str(i)
                self.labels.append(dict(id=item, gold=i, dataset=self.name, condition=mode))
                for s in self.plan["seeds"]:
                    row = dict(id=item, seed=s, model=f"seed-{s}", dataset=self.name,
                               input_sha256=item, input_clipped=False, logits={})
                    for x in self.arms:
                        out = i if x == self.arms[0] else i ^ order
                        row[x] = out
                        row["logits"][x] = [0, 1] if out ^ order else [1, 0]
                    self.pred.append(row)
        self.table = table
        self.replay = dict(conditions={self.name: table})

    def result(self):
        for rows, file in ((self.labels, "y.jsonl"), (self.pred, "p.jsonl")):
            (self.root / file).write_text("".join(json.dumps(x) + "\n" for x in rows))
        return report.effects(self.root, self.spec, self.plan, self.replay)

    def test_need_intact_reference_and_protected_condition(self):
        self.assertTrue(self.result()["meets_criterion"])
        self.table["direct"]["paired"]["frozen"]["low"] = -.02
        reject = self.result()
        self.assertFalse(reject["meets_criterion"])
        self.assertIn("protection", str(reject["reasons"]))
        self.table["reversed"]["paired"]["fixed"]["low"] = 0.
        self.assertEqual(len(self.result()["reasons"]), 2)

    def test_refuse_logits_and_input_mismatches(self):
        self.pred[0]["balanced"] ^= 1
        with self.assertRaisesRegex(ValueError, "logits"):
            self.result()
        self.pred[0]["balanced"] ^= 1
        self.pred[0]["input_sha256"] = "switched"
        with self.assertRaisesRegex(ValueError, "across seeds"):
            self.result()

    def test_tied_logit_direction(self):
        # Tie for all cases where the A decision would be unchanged.
        for row in self.pred:
            if row["id"].startswith("reversed"):
                for name, pair in row["logits"].items():
                    if pair == [1, 0]:
                        row["logits"][name] = [1, 1]
        output = self.result()
        self.assertFalse(output["meets_criterion"])
        self.assertIn("B ties", str(output["reasons"]))

    def test_original_count_is_not_prompt_count(self):
        study = self.plan["mapping_study"]
        report.validate_population(study, {self.name: 600})
        for data in ({self.name: 1200}, {self.name: 1}, {"different": 600}):
            with self.assertRaises(ValueError):
                report.validate_population(study, data)
