import copy
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("validator", ROOT / "skills/research-spec/scripts/validate_plan.py")
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)
LEGACY = json.loads((ROOT / "examples/soft-prompt.plan.json").read_text())


def plan():
    p = copy.deepcopy(LEGACY)
    p["schema_version"] = 2
    p["related_work"] = {
        "topic": "Prefix learning", "scope": "Toy classification",
        "questions": ["Is there a length-matched control?"],
        "inclusion": ["Relevant primary research"], "exclusion": ["Unrelated tasks"],
        "search_status": "complete",
        "searches": [{"id": "Q1", "date": "2026-11-30", "provider": "Example index",
                      "query": "prefix learning controls", "status": "completed", "notes": "Bounded search"}],
        "sources": [{"id": "S1", "title": "Example primary source", "year": 2024,
                     "identifier": "https://example.org/source", "kind": "primary",
                     "access": "full-text", "selection": "included", "reason": "Nearest comparator",
                     "search_ids": ["Q1"], "provenance": "Index record",
                     "checked_date": "2026-11-30",
                     "observations": [{"id": "O1", "status": "verified", "type": "finding",
                                       "location": "p. 2", "finding": "Length-matched control described"}]}],
        "comparisons": [{"source_id": "S1", "observation_ids": ["O1"], "method": "Prefix",
                         "result": "Control evaluated", "limitations": "One domain", "relevance": "Closest control",
                         "status": "inference"}],
        "trends": [{"summary": "Controls vary by setting", "observation_ids": ["O1"], "status": "inference"}],
        "gaps": [{"id": "G1", "description": "Limited task coverage", "status": "provisionally-supported",
                  "evidence_ids": ["O1"], "counterevidence_ids": [], "overlap_check": "Checked alternative terminology",
                  "uncertainty": "One index is not exhaustive"}],
        "novelty_status": "provisionally-supported",
        "limitations": ["Bounded coverage only"],
        "problem": {"status": "defined", "gap_id": "G1", "contribution": "Test on new tasks",
                    "relative_to": ["S1"], "claim_ids": ["C1"]},
    }
    return p


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = plan()
        self.rw = self.plan["related_work"]

    def rejects(self, expected):
        errors = validator.validate(self.plan)
        self.assertTrue(any(expected in e for e in errors), errors)

    def test_v2(self):
        self.assertEqual(validator.validate(self.plan), [])

    def test_v1_explicit_and_unversioned(self):
        self.assertEqual(validator.validate(LEGACY), [])
        self.assertEqual(validator.validate(dict(LEGACY, schema_version=1)), [])

    def test_schema_unknown(self):
        self.plan["schema_version"] = True
        self.rejects("schema_version")

    def test_legacy_cannot_silently_ignore_related_work(self):
        del self.plan["schema_version"]
        self.rejects("schema_version")

    def test_missing_related_work(self):
        del self.plan["related_work"]
        self.rejects("related_work")

    def test_search_date(self):
        self.rw["searches"][0]["date"] = "2026-02-30"
        self.rejects("date")

    def test_bad_source_identifier(self):
        self.rw["sources"][0]["identifier"] = "not a source identifier"
        self.rejects("identifier")

    def test_unknown_search(self):
        self.rw["sources"][0]["search_ids"] = ["Q99"]
        self.rejects("unknown search")

    def test_unknown_observation(self):
        self.rw["gaps"][0]["evidence_ids"] = ["O45"]
        self.rejects("unknown observation")

    def test_metadata_cannot_verify_finding(self):
        self.rw["sources"][0].update(kind="official-metadata", access="metadata-only")
        self.rejects("verified")

    def test_unavailable_cannot_verify_anything(self):
        self.rw["sources"][0]["access"] = "unavailable"
        self.rejects("verified")

    def test_verified_requires_location(self):
        self.rw["sources"][0]["observations"][0]["location"] = ""
        self.rejects("location")

    def test_synthetic_cannot_support_novelty(self):
        self.rw["sources"][0].update(kind="synthetic", access="synthetic", identifier="fixture:S1")
        self.rw["sources"][0]["observations"][0]["status"] = "synthetic"
        self.rejects("provisionally-supported")

    def test_gap_evidence_rejects_inference(self):
        self.rw["sources"][0]["observations"][0]["status"] = "inference"
        self.rejects("gap references require included verified observations")

    def test_gap_evidence_rejects_synthetic_even_with_real_finding(self):
        synthetic = copy.deepcopy(self.rw["sources"][0])
        synthetic.update(id="S2", kind="synthetic", access="synthetic", identifier="fixture:example",
                         checked_date=None, search_ids=[])
        synthetic["observations"][0].update(id="O2", status="synthetic")
        self.rw["sources"].append(synthetic)
        self.rw["comparisons"].append(dict(self.rw["comparisons"][0], source_id="S2", status="synthetic", observation_ids=["O2"]))
        self.rw["gaps"][0]["evidence_ids"].append("O2")
        self.rejects("gap references require included verified observations")

    def test_real_source_must_not_link_unexecuted_search(self):
        self.rw["searches"].append(dict(self.rw["searches"][0], id="Q2", status="not-run"))
        self.rw["search_status"] = "partial"
        self.rw["sources"][0]["search_ids"] = ["Q2"]
        self.rejects("source discovery requires completed search")

    def test_local_identifier_no_private_path(self):
        self.rw["sources"][0].update(identifier="local:report-1", search_ids=[], provenance="User supplied report")
        self.assertEqual(validator.validate(self.plan), [])
        self.rw["sources"][0]["identifier"] = "local:/Users/private/report.pdf"
        self.rejects("identifier")

    def test_provisional_support_needs_grounded_trend(self):
        self.rw["trends"] = [{"summary":"Unsupported assertion","status":"hypothesis","observation_ids":[]}]
        self.rejects("grounded trend")

    def test_inference_cannot_promote_synthetic_observation(self):
        self.rw["sources"][0].update(kind="synthetic", access="synthetic", identifier="fixture:s1", search_ids=[], checked_date=None)
        self.rw["sources"][0]["observations"][0]["status"] = "synthetic"
        self.rejects("synthetic observations must remain synthetic")

    def test_status_partial_not_support_novelty(self):
        self.rw["search_status"] = "partial"
        self.rejects("provisionally-supported")

    def test_no_exhaustive_novelty_enum(self):
        self.rw["novelty_status"] = "proven"
        self.rejects("novelty_status")

    def test_overlapping_selected_gap_not_defined(self):
        self.rw["gaps"][0]["status"] = "overlap-found"
        self.rejects("problem.status")

    def test_problem_links_all_claims(self):
        self.rw["problem"]["claim_ids"] = ["C99"]
        self.rejects("unknown claim")

    def test_comparison_wrong_source(self):
        self.rw["comparisons"][0]["source_id"] = "S99"
        self.rejects("unknown source")

    def test_offline_plan(self):
        self.rw.update(search_status="unavailable", sources=[], comparisons=[], trends=[],
                       novelty_status="unverified")
        self.rw["searches"][0]["status"] = "unavailable"
        self.rw["gaps"][0].update(status="unverified", evidence_ids=[])
        self.rw["problem"].update(status="provisional", relative_to=[])
        self.assertEqual(validator.validate(self.plan), [])

    def test_complete_search_requires_completed_query(self):
        self.rw["searches"][0]["status"] = "unavailable"
        self.rejects("search_status")

    def test_malformed_nested_types(self):
        self.rw.update(sources=[None, []], gaps=[True], problem=[])
        self.rejects("related_work.sources")

    def test_v2_legacy_experiment_checks_remain(self):
        self.plan["experiments"][0]["runs"] = 99
        self.rejects("expected 4")

    def test_cli_example(self):
        import subprocess
        import sys
        result = subprocess.run([sys.executable, str(ROOT / "skills/research-spec/scripts/validate_plan.py"),
                                 str(ROOT / "examples/evidence-first.plan.json")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("structure only", result.stdout)


if __name__ == "__main__":
    unittest.main()
