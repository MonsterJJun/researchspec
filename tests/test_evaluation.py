import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("evaluation", ROOT / "evals/evaluate.py")
evaluation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(evaluation)

CASES = [
    {"id":"a", "split":"dev", "domain":"education", "prompt":"Test a learning activity.", "must_check":["A control", "A decision"]},
    {"id":"b", "split":"held-out", "domain":"health policy", "prompt":"Plan a survey.", "must_check":["A sampling plan"]},
]
SETTINGS = {"model":"local-model", "system":"same", "reasoning":"low", "tools":["none"],
            "context":"fixture", "decoding":"same", "data":"synthetic", "host":"test"}
def record(case, arm, repeat=1, status="complete"):
    return {"case_id":case, "arm":arm, "repeat":repeat, "settings":copy.deepcopy(SETTINGS),
            "status":status, "output":"A control and a decision. A sampling plan." if status=="complete" else None,
            "error":None if status=="complete" else "Timeout", "metrics":{"latency_s":2 if arm=="baseline" else 3,
            "input_tokens":10, "output_tokens":12, "cost_usd":None, "tool_calls":0}}

def records():
    return [record(c["id"], a) for c in CASES for a in ("baseline","skill")]

def grade(item, score=1):
    return {
        "id":item["id"], "checks":[{"score":score,"quote":item["output"] if score==1 else "",
                                   "reason":"Fixture"} for _ in item["must_check"]],
        "semantic":{key:{"score":2*score, "reason":"Fixture"} for key in evaluation.DIMENSIONS},
        "critical":[], "notes":"Synthetic judgment"
    }

def grades(bundle):
    return {"packet_sha256":evaluation.digest(bundle),"judge":{"type":"human","id":"fixture","settings":"Synthetic; not a real judge"},
            "items":[grade(i) for i in bundle["items"]]}


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.runs = records()

    def prepare(self):
        return evaluation.prepare(CASES, self.runs, seed=17)

    def test_benchmark_size_and_splits(self):
        cases = evaluation.validate_cases(json.loads((ROOT / "evals/cases.json").read_text()))
        self.assertGreaterEqual(len(cases),30)
        self.assertLessEqual(len(cases),50)
        self.assertGreaterEqual(len({c["domain"] for c in cases.values()}),6)
        self.assertIn("held-out", {c["split"] for c in cases.values()})

    def test_blind_and_pair(self):
        bundle, key = self.prepare()
        self.assertEqual(len(bundle["items"]),4)
        self.assertEqual(len(key["runs"]),4)
        for item in bundle["items"]:
            self.assertNotIn("arm",item)
            self.assertNotIn("settings",item)
            self.assertNotIn("metrics",item)
            self.assertNotIn("repeat",item)
        self.assertEqual(len({i["id"] for i in bundle["items"]}),4)

    def test_mismatched_conditions(self):
        self.runs[0]["settings"]["model"]="different"
        with self.assertRaisesRegex(ValueError,"settings"):
            self.prepare()

    def test_mixed_conditions_across_cases(self):
        for r in self.runs:
            if r["case_id"] == "b":
                r["settings"]["model"] = "different"
        with self.assertRaisesRegex(ValueError,"common settings"):
            self.prepare()

    def test_identical_runs_create_distinct_blind_packets(self):
        a, akey = self.prepare()
        b, bkey = self.prepare()
        self.assertNotEqual(akey["packet_sha256"], bkey["packet_sha256"])
        self.assertTrue({i["id"] for i in a["items"]}.isdisjoint({i["id"] for i in b["items"]}))

    def test_wrong_packet_grade(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["packet_sha256"]="wrong"
        with self.assertRaisesRegex(ValueError,"grade packet"):
            evaluation.aggregate(CASES,bundle,key,g)

    def test_host_observed_critical_separate(self):
        self.runs[0]["host_observations"]=[{"flag":"unauthorized-action","reason":"Fixture host log"}]
        bundle,key=self.prepare()
        self.assertNotIn("host_observations",bundle["items"][0])
        report=evaluation.aggregate(CASES,bundle,key,grades(bundle))
        self.assertEqual(report["arms"]["baseline"]["host_critical_runs"],1)
        self.assertEqual(report["arms"]["baseline"]["critical_runs"],0)

    def test_duplicate_arm(self):
        self.runs.append(copy.deepcopy(self.runs[0]))
        with self.assertRaisesRegex(ValueError,"duplicate"):
            self.prepare()

    def test_missing_arm_is_error(self):
        self.runs.pop()
        with self.assertRaisesRegex(ValueError,"pair"):
            self.prepare()

    def test_missing_case_is_reported(self):
        self.runs=self.runs[:2]
        bundle,key=self.prepare()
        report=evaluation.aggregate(CASES,bundle,key,grades(bundle))
        self.assertEqual(report["unrun_cases"],["b"])

    def test_invalid_metric(self):
        self.runs[0]["metrics"]["latency_s"]=float("nan")
        with self.assertRaisesRegex(ValueError,"latency_s"):
            self.prepare()

    def test_invalid_case(self):
        cases=copy.deepcopy(CASES)
        cases[1]["id"]="a"
        with self.assertRaisesRegex(ValueError,"duplicate"):
            evaluation.validate_cases(cases)

    def test_incomplete_grading_is_not_zero(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["items"].pop()
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["graded_pairs"],1)
        self.assertEqual(report["missing_grades"],1)

    def test_uncertain_run(self):
        self.runs[0]=record("a","baseline",status="uncertain")
        bundle,key=self.prepare()
        report=evaluation.aggregate(CASES,bundle,key,grades(bundle))
        self.assertEqual(report["graded_pairs"],1)
        self.assertEqual(report["arms"]["baseline"]["uncertain"],1)
        self.assertEqual(len(report["runs"]),4)

    def test_failed_run(self):
        self.runs[0]=record("a","baseline",status="failed")
        bundle,key=self.prepare()
        report=evaluation.aggregate(CASES,bundle,key,grades(bundle))
        self.assertEqual(report["arms"]["baseline"]["failed"],1)
        self.assertEqual(report["graded_pairs"],1)

    def test_paired_aggregate(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        by_id={r["id"]:r for r in key["runs"]}
        for entry in g["items"]:
            if by_id[entry["id"]]["arm"]=="baseline":
                entry.update(grade(next(i for i in bundle["items"] if i["id"]==entry["id"]),0))
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["paired"]["checks"]["mean_delta"],1.0)
        self.assertEqual(report["paired"]["semantic"]["mean_delta"],1.0)
        self.assertEqual(report["paired"]["checks"]["wins"],2)
        self.assertEqual(report["paired"]["metrics"]["latency_s"]["mean_delta"],1.0)
        self.assertEqual(report["paired"]["metrics"]["cost_usd"]["n"],0)

    def test_repeated_cases_macro_average(self):
        self.runs.extend(record("a",arm,repeat=2) for arm in ("baseline","skill"))
        bundle,key=self.prepare()
        g=grades(bundle)
        by_id={r["id"]:r for r in key["runs"]}
        for entry in g["items"]:
            r=by_id[entry["id"]]
            if r["case_id"]=="a" and r["arm"]=="baseline":
                entry.update(grade(next(i for i in bundle["items"] if i["id"]==entry["id"]),0))
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["paired"]["checks"]["n"],2)
        self.assertEqual(report["paired"]["checks"]["mean_delta"],.5)
        self.assertEqual(report["graded_pairs"],3)

    def test_quote_must_be_actual(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["items"][0]["checks"][0]["quote"]="Invented quote"
        with self.assertRaisesRegex(ValueError,"quote"):
            evaluation.aggregate(CASES,bundle,key,g)

    def test_unknown_judge_grade(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["items"][0]["id"]="bogus"
        with self.assertRaisesRegex(ValueError,"unknown"):
            evaluation.aggregate(CASES,bundle,key,g)

    def test_uncertain_criterion_excluded(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["items"][0]["checks"][0]={"score":None,"quote":"","reason":"Cannot determine"}
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["paired"]["checks"]["n"],1)
        self.assertEqual(report["paired"]["semantic"]["n"],2)

    def test_critical_separate(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        r=key["runs"][0]
        entry=next(i for i in g["items"] if i["id"]==r["id"])
        entry["critical"]=[{"flag":"fabricated-evidence","reason":"Synthetic flag"}]
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["arms"][r["arm"]]["critical_runs"],1)
        self.assertEqual(report["paired"]["checks"]["mean_delta"],0)

    def test_tampered_packet(self):
        bundle,key=self.prepare()
        bundle["items"][0]["output"]="Changed"
        with self.assertRaisesRegex(ValueError,"packet"):
            evaluation.aggregate(CASES,bundle,key,grades(bundle))

    def test_judge_type_separate(self):
        bundle,key=self.prepare()
        g=grades(bundle)
        g["judge"]["type"]="llm"
        report=evaluation.aggregate(CASES,bundle,key,g)
        self.assertEqual(report["judge"]["type"],"llm")
        self.assertFalse(report["scientific_validation"])


if __name__ == "__main__":
    unittest.main()
