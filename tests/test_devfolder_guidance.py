"""Check local links both inside Devfolder and in a scaffolded web project."""
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from urllib.parse import urlsplit


SKILL = Path(__file__).resolve().parents[1] / "devfolder"


class GuidanceTests(unittest.TestCase):
    def check_links(self, root, pages):
        for page in pages:
            content = page.read_text(encoding="utf-8")
            for link in re.findall(r"\]\(([^)\s]+)\)", content):
                url = urlsplit(link)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(page=page.relative_to(root), link=link):
                    target = (page.parent / url.path).resolve()
                    self.assertTrue(target.is_relative_to(root), "outside project")
                    self.assertTrue(target.is_file(), f"missing {target}")

    def test_skill_references(self):
        self.check_links(SKILL, SKILL.rglob("*.md"))

    def test_web_project_before_preview_generation(self):
        assets = SKILL / "assets"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for path in (
                "AGENTS.md", "README.md", "DESIGN.md", "docs/design-resources.md",
                "docs/project-layout.md", "docs/workflow.yaml",
            ):
                target = root / path
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(assets / path, target)
            (root / "scripts").mkdir()
            shutil.copyfile(assets / "preview_workflow.py", root / "scripts/preview_workflow.py")
            self.check_links(root, root.rglob("*.md"))
