import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validator", ROOT / "skills/research-spec/scripts/validate_plan.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)
EXAMPLE = json.loads((ROOT / "examples/soft-prompt.plan.json").read_text())


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(EXAMPLE)

    def rejects(self, expected):
        self.assertTrue(any(expected in error for error in module.validate(self.plan)))

    def test_valid(self):
        self.assertEqual(module.validate(self.plan), [])

    def test_placeholder(self):
        self.plan["question"] = "REPLACE"
        self.rejects("plan.question")

    def test_uncovered_claim(self):
        self.plan["claims"].append(dict(id="C2", hypothesis="h", rival="r", falsifier="f"))
        self.rejects("C2 has no direct")

    def test_unknown_claim(self):
        self.plan["experiments"][0]["claims"] = ["C99"]
        self.rejects("unknown claim C99")

    def test_duplicate_id(self):
        self.plan["experiments"][1]["id"] = "E1"
        self.rejects("duplicate id")

    def test_cycle(self):
        self.plan["experiments"][0]["depends_on"] = ["E2"]
        self.rejects("circular dependencies")

    def test_unknown_dependency(self):
        self.plan["experiments"][1]["depends_on"] = ["E99"]
        self.rejects("unknown experiment E99")

    def test_conditional_dependency(self):
        self.plan["experiments"][1]["depends_on"] = []
        self.rejects("need dependencies")

    def test_run_arithmetic(self):
        self.plan["experiments"][0]["runs"] = 5
        self.rejects("expected 4")

    def test_budget(self):
        self.plan["budget"]["max_runs"] = 15
        self.rejects("planned 16 exceeds cap 15")

    def test_missing_outcome(self):
        del self.plan["experiments"][0]["outcomes"]["inconclusive"]
        self.rejects("outcomes.inconclusive")

    def test_factor_overlap(self):
        self.plan["experiments"][0]["fixed"].append("prefix type")
        self.rejects("factor groups overlap")

    def test_malformed_types(self):
        self.plan["experiments"][0]["stage"] = []
        self.plan["experiments"][0]["claims"] = [None, {}]
        self.plan["budget"]["gpu_hours"] = True
        self.rejects("gpu_hours")
        self.rejects("stage")

    def test_sanity_not_direct(self):
        for e in self.plan["experiments"]:
            e["stage"] = "sanity"
        self.rejects("C1 has no direct")

    def test_missing_budget(self):
        del self.plan["budget"]["max_runs"]
        self.rejects("budget.max_runs: required")


if __name__ == "__main__":
    unittest.main()
