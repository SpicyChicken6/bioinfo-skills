"""Check the same offline table generator copied into a project report."""

from pathlib import Path
import sys
import tempfile
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "assets" / "report"))
from wiki_tables import expand_tables, table_paths
sys.path.pop(0)


class WikiTablesTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="wiki tables ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        self.report = self.root / "docs/report"
        self.report.mkdir(parents=True)
        self.source = self.root / "test results.tsv"
        self.source.write_text(
            "gene\tpadj\tprivate\nX1\tNA\tother\nX2\t0.25\tother\n"
            "X3\t0.002\tother\nX4\t1.246e-410\tother\n", encoding="utf-8")

    def render(self, options=""):
        return expand_tables('{{< tsv "../../test results.tsv" ' + options + ' >}}', self.report)

    def test_limit_applies_after_sort_and_omitted_data_stays_out_of_html(self):
        html = self.render('columns="gene,padj" labels="Gene,Adjusted P" digits=3 sort=padj limit=2')
        self.assertIn('aria-sort="ascending">Adjusted P', html)
        self.assertLess(html.index("X4"), html.index("X3"))
        self.assertIn('data-value="1.246e-410">1.25e-410', html)
        self.assertIn("first 2 rows", html)
        self.assertIn('data-download="false"', html)
        for omitted in ("X1", "X2", "private", "other"):
            self.assertNotIn(omitted, html)

    def test_descending_numeric_sort_keeps_missing_last(self):
        html = self.render("sort=padj order=desc download=true")
        self.assertIn('data-download="true"', html)
        self.assertLess(html.index("X2"), html.index("X3"))
        self.assertLess(html.index("X4"), html.index("X1"))

    def test_csv_quoting_paths_and_escaped_cells(self):
        path = self.root / "sample.csv"
        path.write_text('\ufeffgene,note\n001,"<script>,\n```\n{{< include secret >}}"\n',
                        encoding="utf-8")
        text = '{{< csv "../../sample.csv" digits=3 >}}\n\n{{< tsv "../../test results.tsv" >}}'
        self.assertEqual(list(table_paths(text, self.report)), [path, self.source])
        html = expand_tables(text, self.report)
        self.assertIn(">001<", html)
        self.assertIn("&lt;script&gt;,", html)
        self.assertNotIn("{{<", html)
        self.assertEqual(html.count("```"), 4)

    def test_refuses_private_missing_and_escaped_paths(self):
        for name in ("../outside.tsv", ".archive/results.tsv", "secrets/export.tsv", "fake.md"):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("A\nprivate\n")
        (self.root / "linked.tsv").symlink_to(self.root.parent / "outside.tsv")
        for name in ("../outside.tsv", ".archive/results.tsv", "secrets/export.tsv", "fake.md",
                     "missing.tsv", "linked.tsv"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                expand_tables('{{< tsv "../../' + name + '" >}}', self.report)

    def test_fails_on_bad_options_and_malformed_tables(self):
        for options in ("limit=0", "limit=2001", "sort=missing", "columns=x", "digits=0",
                        "labels=A,B", "sort=gene order=bad", "download=yes", "unrecognized=1"):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.render(options)
        for source in ("", "a\ta\n", "a\tb\n1\n", 'a\n"unclosed\n'):
            self.source.write_text(source)
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.render()


if __name__ == "__main__":
    unittest.main()
