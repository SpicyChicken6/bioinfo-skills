"""Freshness checks use a private snapshot and never edit project records."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets/report"))
from wiki_changes import changes, snapshot


class WikiChangesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        self.report = self.root / "docs/report"
        self.task = self.root / "modules/rna/tasks/01-qc"
        self.methods = self.task / "agent/docs/methods.md"
        for folder in (self.report / "sections", self.methods.parent, self.root / "data/raw"):
            folder.mkdir(parents=True)
        self.workflow = {"tasks": [
            {"id": "qc", "notes": "../modules/rna/tasks/01-qc/README.md",
             "inputs": ["../data/raw/data.tsv", "Private explanatory text about data.tsv" * 10]},
            {"id": "alignment", "depends_on": ["qc"]},
            {"id": "integration", "depends_on": ["alignment"]},
            {"id": "unrelated"},
        ]}

    def current(self):
        return json.loads(json.dumps(snapshot(self.report, self.workflow)))

    def test_change_review_without_exporting_text(self):
        self.methods.write_text("### 2026-12-04 run-001\n- **Caveats:** private text\n")
        prior = self.current()
        self.assertTrue(changes({}, prior))
        self.assertEqual(changes(prior, self.current()), [])
        self.methods.write_text(self.methods.read_text() + "### run-002\nFailed\nCaveats: private text")
        review = self.methods.with_name("review.md")
        review.write_text("private guidance")
        self.workflow["tasks"][0]["status"] = "done"
        new = self.current()
        self.assertNotIn("private", json.dumps(new).lower())
        diff = "\n".join(changes(prior, new))
        for item in ("1 → 2", "todo → done", "caveats", "review.md", "alignment", "integration"):
            self.assertIn(item, diff)
        self.assertNotIn("unrelated", diff)
        self.assertEqual(review.read_text(), "private guidance")

    def test_citations_outputs_and_sources(self):
        readme = self.task / "README.md"
        readme.write_text("## Output\n\n[Accepted](qc.svg)\n")
        (self.task / "qc.svg").write_text("first")
        section = self.report / "sections/qc.qmd"
        section.write_text('![QC](../../modules/rna/tasks/01-qc/qc.svg)\n'
                           '{{< tsv "../../modules/rna/tasks/01-qc/qc data.tsv" >}}\n')
        table = self.task / "qc data.tsv"
        table.write_text("test")
        prior = self.current()
        table.unlink()
        (self.task / "qc.svg").write_text("other")
        diff = "\n".join(changes(prior, self.current()))
        self.assertIn("Missing cited evidence", diff)
        self.assertIn("qc.svg", diff)
        self.assertIn("alignment", diff)
        readme.write_text("## Output\n\n[Accepted](new.svg)\n")
        section.write_text("")
        diff = "\n".join(changes(prior, self.current()))
        self.assertIn("Output links", diff)
        self.assertIn("sections/qc.qmd", diff)
        self.assertIn("Removed cited evidence", diff)

    def test_raw_input_metadata_only(self):
        data = self.root / "data/raw/data.tsv"
        data.write_text("v1")
        with patch.object(Path, "open", side_effect=AssertionError("Read raw data")):
            prior = self.current()
        data.write_text("new content")
        diff = "\n".join(changes(prior, self.current()))
        self.assertIn("input data/raw/data.tsv", diff)
        self.assertIn("integration", diff)

    def test_external_files_and_globs_are_not_traversed(self):
        outside = self.root.parent / "outside"
        outside.mkdir()
        (outside / "external.csv").write_text("v1")
        (self.root / "linked").symlink_to(outside, target_is_directory=True)
        (self.report / "index.qmd").write_text("![Outside](../../linked/external.csv)")
        self.workflow["tasks"][0]["inputs"] = ["../../outside/external.csv", "../linked/*.csv"]
        prior = self.current()
        (outside / "external.csv").write_text("changed")
        self.assertEqual(prior, self.current())


if __name__ == "__main__":
    unittest.main()
