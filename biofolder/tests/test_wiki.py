"""Exercise the installed wiki CLI offline with a local Quarto stand-in."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


TOOLS = Path(__file__).resolve().parents[1] / "assets/report"
QUARTO = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path

Path(os.environ["TRACE"]).write_text(json.dumps({
    "cwd": str(Path.cwd()), "args": sys.argv[1:],
    "source": Path("index.qmd").read_text(),
    "figures": [p.read_text() for p in Path.cwd().glob("*.svg")],
}))
if os.environ.get("EDIT_PLAN"):
    plan = Path(os.environ["EDIT_PLAN"])
    plan.write_text(plan.read_text().replace("blocked", "done"))
print(os.environ.get("LOG", ""), file=sys.stderr)
Path("report.html").write_text("<html><body>" + os.environ.get("BODY", "OK") + "</body></html>")
sys.exit(int(os.environ.get("EXIT_CODE", 0)))
"""


class WikiTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="biofolder wiki ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "test project"
        self.report = self.root / "docs/report"
        self.report.parent.mkdir(parents=True)
        self.plan = self.report.parent / "workflow.yaml"
        self.plan.write_text(
            "schema_version: 1\nproject: {name: Test}\ntasks:\n"
            "  - {id: de, title: Expression, status: blocked, depends_on: [qc]}\n"
            "  - {id: qc, title: 'QC & review'}\n")
        scripts = self.root / "scripts/biofolder-wiki"
        shutil.copytree(TOOLS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        self.helper = scripts / "wiki.py"
        self.quarto = self.base / "fake quarto"
        self.quarto.write_text(QUARTO)
        self.quarto.chmod(0o700)
        self.trace = self.base / "stage.json"
        self.output = self.report / "report.html"
        self.state = self.report / ".wiki-state.json"
        self.published = self.base / "published"
        self.uploader = ("--", sys.executable, "-c",
                         "import shutil, sys; shutil.copyfile(sys.argv[2], sys.argv[1])",
                         str(self.published))

    def cli(self, *args, success=True, **options):
        env = dict(os.environ, QUARTO_BIN=str(self.quarto), TRACE=str(self.trace),
                   PYTHONDONTWRITEBYTECODE="1", EXIT_CODE="0", LOG="", BODY="OK", EDIT_PLAN="")
        env.update(options)
        result = subprocess.run([sys.executable, self.helper, *args], cwd=self.root,
                                env=env, text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertNotIn("Traceback", result.stderr)
        return result

    def files(self):
        return {p.relative_to(self.root): p.read_bytes()
                for p in self.root.rglob("*") if p.is_file()}

    def add_results(self):
        self.cli("init")
        task = self.root / "modules/rna/tasks/01-qc"
        self.figure = task / "manual/figures/qc.svg"
        self.table = task / "agent/tables/run-003/counts.tsv"
        for path in (self.figure, self.table):
            path.parent.mkdir(parents=True)
        self.figure.write_text("<svg/>")
        self.table.write_text("Samples\n1234\n")
        (task / "README.md").write_text("Workflow ID: qc\n## Output\n[QC](manual/figures/qc.svg)\n")
        self.section = self.report / "sections/10-results.qmd"
        self.section.write_text(
            "## Results {#sec-results}\n\n"
            "![QC](../../modules/rna/tasks/01-qc/manual/figures/qc.svg){#fig-qc}\n\n"
            "{{< tsv ../../modules/rna/tasks/01-qc/agent/tables/run-003/counts.tsv >}}\n")

    def test_repeat_init_preserves_customizations(self):
        self.add_results()
        before = self.files()
        self.cli("init")
        self.assertEqual(self.files(), before)
        self.assertFalse(self.trace.exists())

    def test_foreign_reports_are_preserved(self):
        self.report.mkdir()
        (self.report / "_quarto.yml").write_text("project: {type: website}\n")
        for readme in (False, True):
            with self.subTest(readme=readme):
                if readme:
                    (self.report / "README.md").write_text("# Lab report\n")
                before = self.files()
                self.cli("init", success=False)
                self.assertEqual(self.files(), before)
                self.assertFalse(self.trace.exists())

    def test_render_expands_sources_in_temporary_directory(self):
        self.add_results()
        before = self.files()
        result = self.cli("render")
        self.assertIn(str(self.output), result.stdout)
        stage = json.loads(self.trace.read_text())
        self.assertFalse(Path(stage["cwd"]).exists())
        self.assertIn("--no-execute", stage["args"])
        self.assertEqual(stage["figures"], ["<svg/>"])
        source = stage["source"]
        for text in ("QC &amp; review", "Blocked", "To do", 'href="#task-qc"', "1234"):
            self.assertIn(text, source)
        self.assertLess(source.index('id="task-qc"'), source.index('id="task-de"'))
        self.assertNotIn("{{<", source)
        after = self.files()
        for path in (self.output, self.state):
            self.assertTrue(after.pop(path.relative_to(self.root)))
        self.assertEqual(before, after)
        self.assertFalse(self.published.exists())

    def test_check_before_and_after_render_is_read_only(self):
        self.add_results()
        for phase in ("initial", "current", "changed"):
            with self.subTest(phase=phase):
                if phase == "current":
                    self.cli("render")
                    self.trace.unlink()
                elif phase == "changed":
                    self.figure.write_text("<svg>new</svg>")
                    self.table.write_text("Samples\n5678\n")
                before = self.files()
                result = self.cli("check")
                self.assertEqual(before, self.files())
                self.assertFalse(self.trace.exists())
                if phase == "changed":
                    for text in ("counts.tsv", "qc.svg", "downstream tasks: de"):
                        self.assertIn(text, result.stdout)
                elif phase == "current":
                    self.assertIn("No tracked source changes", result.stdout)
                else:
                    self.assertIn("No local report.html", result.stdout)

    def test_missing_assets_fail_before_quarto(self):
        self.add_results()
        for path in (self.figure, self.table):
            with self.subTest(path=path.name):
                data = path.read_bytes()
                path.unlink()
                for command in ("check", "render"):
                    self.assertIn(path.name, self.cli(command, success=False).stderr)
                self.assertFalse(self.trace.exists())
                self.assertFalse(self.state.exists())
                path.write_bytes(data)

    def test_untracked_figures_are_refused(self):
        self.add_results()
        for name in ("secrets/secret.svg", "credentials/private.svg", "linked.svg"):
            with self.subTest(name=name):
                target = self.root / name
                target.parent.mkdir(exist_ok=True)
                if name == "linked.svg":
                    target.symlink_to(self.figure)
                else:
                    target.write_text("<svg/>")
                self.section.write_text(f"![QC](../../{name})\n")
                self.cli("render", success=False)
                self.assertFalse(self.trace.exists())

    def test_validates_config_links_and_task_mappings_before_render(self):
        self.add_results()
        original = self.section.read_text()
        for problem in ('data-tasks="bad-id"', "data-tasks='missing'", "data-tasks=nope",
                        'data-tasks="qc,qc"'):
            self.section.write_text(original.replace("#sec-results", "#sec-results " + problem))
            self.assertIn("task", self.cli("check", success=False).stderr)
        self.section.write_text(original + "\n[Methods](missing.md)\n")
        self.assertIn("missing.md", self.cli("check", success=False).stderr)
        self.section.write_text(original.replace("#sec-results", '#sec-results data-tasks="qc,de"'))
        self.cli("check")
        (self.report / "_quarto.yml").unlink()
        self.assertIn("_quarto.yml", self.cli("check", success=False).stderr)
        self.assertFalse(self.trace.exists())

    def test_section_details_are_explicit_and_checked(self):
        self.add_results()
        original = self.section.read_text()
        details = ('data-tasks="qc" data-updated="2024-02-29" '
                   'data-evidence="preliminary" data-source="Run 003"')
        self.section.write_text(original.replace("#sec-results", "#sec-results " + details))
        self.cli("render")
        self.assertIn(details, json.loads(self.trace.read_text())["source"])
        for invalid in ('data-updated="2025-02-29"', 'data-updated="today"',
                        'data-evidence="done"'):
            self.section.write_text(original.replace("#sec-results", "#sec-results " + invalid))
            self.cli("check", success=False)

    def test_font_change_invalidates_previous_render(self):
        self.add_results()
        self.cli("render")
        font = self.helper.parent / "fonts/source-sans-pro-regular.woff"
        font.write_bytes(b"changed font")
        self.assertIn(font.name, self.cli("check").stdout)
        self.cli("publish", *self.uploader, success=False)
        self.assertFalse(self.published.exists())

    def test_publish_hook_stops_render_before_quarto(self):
        self.cli("init")
        config = self.report / "_quarto.yml"
        config.write_text(config.read_text().replace(
            "project:\n", "project:\n  post-render: publish.sh\n", 1))
        self.cli("render", success=False)
        self.assertFalse(self.trace.exists())
        self.assertFalse(self.output.exists())

    def test_user_edited_html_is_never_overwritten(self):
        self.cli("init")
        self.cli("render")
        self.trace.unlink()
        self.output.write_text("Human edits")
        before = self.files()
        self.cli("render", success=False)
        self.assertEqual(self.files(), before)
        self.assertFalse(self.trace.exists())

    def test_failed_render_keeps_last_verified_output_and_state(self):
        self.add_results()
        self.cli("render", BODY="last good")
        self.section.write_text(self.section.read_text() + "\nUpdated interpretation.\n")
        before = self.files()
        for options in ({"BODY": "?@fig-qc"}, {"BODY": "?sec-results"},
                        {"BODY": '<a href="#tbl-missing">Table</a>'},
                        {"BODY": '<img src="external.svg">'},
                        {"LOG": "\x1b[31mERROR\x1b[0m filter failed"}, {"EXIT_CODE": "1"}):
            with self.subTest(options=options):
                self.trace.unlink()
                self.cli("render", success=False, **options)
                self.assertTrue(self.trace.exists())
                self.assertEqual(before, self.files())

    def test_plan_changed_during_render_invalidates_result(self):
        self.add_results()
        self.cli("render", success=False, EDIT_PLAN=str(self.plan))
        self.assertIn("status: done", self.plan.read_text())
        self.assertFalse(self.output.exists())
        self.assertFalse(self.state.exists())

    def test_publish_requires_explicit_command_and_verified_current_html(self):
        self.add_results()
        self.cli("publish", *self.uploader, success=False)
        self.cli("render")
        self.cli("publish", success=False)
        self.assertFalse(self.published.exists())
        self.trace.unlink()
        self.cli("publish", *self.uploader)
        self.assertEqual(self.published.read_bytes(), self.output.read_bytes())
        self.published.unlink()
        for path in (self.output, self.section, self.figure, self.table):
            with self.subTest(changed=path.name):
                data = path.read_bytes()
                path.write_bytes(data + b"\n")
                self.cli("publish", *self.uploader, success=False)
                self.assertFalse(self.published.exists())
                path.write_bytes(data)
        self.assertFalse(self.trace.exists())


if __name__ == "__main__":
    unittest.main()
