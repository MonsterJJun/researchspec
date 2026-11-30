"""Check archive-friendly layout and public documentation links."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/research-spec"


class PackageTests(unittest.TestCase):
    def test_version_consistency(self):
        version = (ROOT / "VERSION").read_text().strip()
        self.assertEqual(version, "0.2.0")
        self.assertIn(f'version: "{version}"', (SKILL / "SKILL.md").read_text())
        self.assertIn(f"## {version}", (ROOT / "CHANGELOG.md").read_text())
        self.assertIn(f"version-{version}", (ROOT / "README.md").read_text())
        for script in (SKILL / "scripts/validate_plan.py", ROOT / "evals/evaluate.py"):
            r = subprocess.run([sys.executable, str(script), "--version"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "ResearchSpec " + version)

    def test_skill_layout_and_links(self):
        skill = (SKILL / "SKILL.md").read_text()
        self.assertTrue(skill.startswith("---\nname: research-spec\n"))
        self.assertTrue((ROOT / "LICENSE").is_file())
        for md in [ROOT / "README.md", *SKILL.rglob("*.md"), *(ROOT / "examples").glob("*.md"),
                   *(ROOT / "evals").glob("*.md")]:
            for href in re.findall(r"\]\(([^)]+)\)", md.read_text()):
                if "://" in href or href.startswith("#"):
                    continue
                target = md.parent / href.split("#", 1)[0]
                self.assertTrue(target.exists(), f"{md.name}: broken link {href}")

    def test_templates_example_shape(self):
        legacy = json.loads((SKILL / "assets/plan-template.json").read_text())
        v2 = json.loads((SKILL / "assets/plan-template-v2.json").read_text())
        self.assertEqual(set(legacy) | {"related_work", "schema_version"}, set(v2))
        self.assertEqual(v2["schema_version"], 2)
        self.assertEqual(v2["related_work"]["novelty_status"], "unverified")
        example = json.loads((ROOT / "examples/evidence-first.plan.json").read_text())
        self.assertEqual(example["related_work"]["search_status"], "not-run")
        self.assertEqual(example["related_work"]["novelty_status"], "unverified")
        self.assertTrue(all(s["kind"] == "synthetic" for s in example["related_work"]["sources"]))


if __name__ == "__main__":
    unittest.main()
