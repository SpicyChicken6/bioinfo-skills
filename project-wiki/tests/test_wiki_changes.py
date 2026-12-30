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
        self.report = self.root / "docs/wiki"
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

    def test_linked_run_report_changes_are_private_and_affect_downstream_tasks(self):
        run = self.methods.parent / "runs/run-001/report.md"
        run.parent.mkdir(parents=True)
        self.methods.write_text(
            "### 2026-12-04 — run-001\n[Run report](runs/run-001/report.md#checks)\n")
        run.write_text("Private findings\n")
        before = self.current()
        run.write_text("Private findings\nCaveat resolved with supporting evidence\n")
        after = self.current()
        diff = "\n".join(changes(before, after))
        self.assertIn(f"Changed run report {run.relative_to(self.root)}", diff)
        self.assertIn("integration", diff)
        self.assertNotIn("unrelated", diff)
        self.assertNotIn("Private findings", json.dumps([before, after, diff]))
        self.assertNotIn("run count", diff)
        run.unlink()
        self.assertIn(f"Missing run report {run.relative_to(self.root)}",
                      changes(after, self.current()))

    def test_only_direct_local_run_report_links_are_tracked(self):
        docs = self.methods.parent
        other = docs / "runs/run-002/report.md"
        other.parent.mkdir(parents=True)
        other.write_text("Unlinked")
        (docs / "runs/run-001").symlink_to(other.parent, target_is_directory=True)
        self.methods.write_text(
            "[Symlink](runs/run-001/report.md)\n"
            "[Outside](../runs/run-003/report.md)\n"
            "[Template](runs/run-NNN/report.md)\n"
            "[Remote](https://example.org/runs/run-004/report.md)\n")
        self.assertNotIn("run report", json.dumps(self.current()))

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

    def test_software_sources_are_opt_in_and_private(self):
        section = self.report / "sections/95-software.qmd"
        log = self.task / "agent/logs/run-001/tool versions.log"
        log.parent.mkdir(parents=True)
        log.write_text("private package version 1")
        other = log.with_name("unlinked.log")
        other.write_text("one")
        (self.report / "sections/results.qmd").write_text(
            "[Details](../../modules/rna/tasks/01-qc/agent/logs/run-001/unlinked.log)")
        section.write_text(
            "[Log](../../modules/rna/tasks/01-qc/agent/logs/run-001/tool%20versions.log)\n"
            "[Lock](../../pixi.lock) [Runtime](../../config/environment.yaml)\n"
            "[Reference](../../data/README.md#reference)")
        records = [self.root / name for name in ("pixi.lock", "config/environment.yaml", "data/README.md")]
        for record in records:
            record.parent.mkdir(exist_ok=True)
            record.write_text("private initial record")
        before = self.current()
        other.write_text("two")
        self.assertEqual(before, self.current())
        log.write_text("private package version 2")
        for record in records:
            record.write_text("private updated record")
        after = self.current()
        diff = "\n".join(changes(before, after))
        for path in [log, *records]:
            self.assertIn(f"Changed provenance {path.relative_to(self.root)}", diff)
        self.assertIn("integration", diff)
        self.assertNotIn("private", json.dumps([before, after, diff]))

    def test_large_linked_log_uses_metadata_only(self):
        (self.report / "sections/95-software.qmd").write_text("[Log](../../logs/run.log)")
        log = self.root / "logs/run.log"
        log.parent.mkdir()
        with log.open("wb") as output:
            output.truncate(17 * 1024 * 1024)
        original = Path.open

        def checked_open(path, *args, **kwargs):
            self.assertNotEqual(path, log)
            return original(path, *args, **kwargs)

        with patch.object(Path, "open", checked_open):
            before = self.current()
        log.unlink()
        self.assertIn("Removed provenance logs/run.log", changes(before, self.current()))

    def test_software_sources_skip_unsafe_or_unrelated_paths(self):
        section = self.report / "sections/95-software.qmd"
        names = ("cache/pixi.lock", "logs/credentials.log", "secrets/environment.yaml",
                 ".pixi/pixi.lock", "logs/tool.sif", "notes.txt")
        for name in names:
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("private")
        (self.root / "config").symlink_to(self.root / "secrets", target_is_directory=True)
        (self.root / "logs/link.log").symlink_to(self.root / "logs/credentials.log")
        (self.root / "logs/folder.log").mkdir()
        section.write_text("[External](https://example.org/logs/tool.log)\n" +
                           "\n".join(f"[Source](../../{name})" for name in
                                     (*names, "config/environment.yaml", "logs/link.log", "logs/folder.log")))
        self.assertNotIn("provenance", json.dumps(self.current()))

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
