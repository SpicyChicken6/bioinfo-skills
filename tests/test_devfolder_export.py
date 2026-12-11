"""Exercise review exports against independent branches in a disposable repository."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "devfolder/assets/export_review.py"
TRAILER = "Co-authored-by: Codex <noreply@openai.com>"


class ReviewExportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "project"
        self.root.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "-b", "shared")
        self.git("config", "user.name", "Developer")
        self.git("config", "user.email", "dev@example.org")
        self.write("old.txt", "first release")
        self.commit("Start shared history")
        self.git("switch", "-qc", "contributor")
        self.message = Path(temporary.name) / "review.txt"
        self.message.write_text(f"Publish the revised output\n\n{TRAILER}\n", encoding="utf-8")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, env=self.env, check=True,
            capture_output=True, text=True,
        ).stdout.strip()

    def write(self, path, content):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, subject):
        self.git("add", "-A")
        self.git("commit", "-qm", subject)

    def export(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--source", "contributor", "--base", "shared",
             "--exclude", "AGENTS.md", "--exclude", "tasks", *args],
            cwd=self.root, env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def review(self, branch, success=True):
        self.export("--branch", branch, "--message-file", str(self.message), success=success)

    def test_two_review_cycles_keep_private_history_off_shared(self):
        self.write("AGENTS.md", "development instructions")
        self.write("tasks/experiment", "private")
        self.write("AGENTS.md.example", "shared")
        self.write("tasks-old/result", "shared")
        self.git("rm", "old.txt")
        self.commit("Develop with private notes")
        first_base = self.git("rev-parse", "shared")
        self.review("review/one")
        self.assertEqual(self.git("show", "-s", "--format=%P", "review/one"), first_base)
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", "review/one").splitlines(),
                         ["AGENTS.md.example", "tasks-old/result"])
        self.assertEqual(self.git("show", "-s", "--format=%B", "review/one"),
                         self.message.read_text(encoding="utf-8").strip())

        self.git("switch", "-q", "shared")
        self.git("merge", "--ff-only", "review/one")
        self.write("upstream.txt", "shared collaborator edit")
        self.commit("Update shared independently")
        second_base = self.git("rev-parse", "shared")
        self.git("switch", "-q", "contributor")
        before = self.git("show-ref")
        self.review("review/two", success=False)
        self.assertEqual(self.git("show-ref"), before)
        self.git("merge", "--no-edit", "shared")
        self.write("next.txt", "second release")
        self.commit("Continue development")
        self.review("review/two")
        self.assertEqual(self.git("show", "-s", "--format=%P", "review/two"), second_base)
        self.assertEqual(self.git("diff", "--name-status", "shared", "review/two"), "A\tnext.txt")
        self.assertEqual(self.git("show", "contributor:tasks/experiment"), "private")

    def test_check_and_creation_preserve_checkout_index_and_existing_refs(self):
        self.write("product.txt", "committed")
        self.commit("Add product")
        self.git("branch", "review/taken", "shared")
        self.write("product.txt", "staged")
        self.git("add", "product.txt")
        self.write("product.txt", "unstaged")
        self.write("local.txt", "untracked")
        before = self.git("show-ref")
        self.export()
        self.export("--check-only")
        self.review("review/taken", success=False)
        self.assertEqual(self.git("show-ref"), before)
        self.review("review/new")
        added_ref = self.git("show-ref", "--verify", "refs/heads/review/new")
        self.assertEqual(set(self.git("show-ref").splitlines()),
                         set(before.splitlines()) | {added_ref})
        self.assertEqual(self.git("branch", "--show-current"), "contributor")
        self.assertEqual(self.git("show", ":product.txt"), "staged")
        self.assertEqual((self.root / "product.txt").read_text(), "unstaged")
        self.assertEqual((self.root / "local.txt").read_text(), "untracked")
        self.assertEqual(self.git("show", "review/new:product.txt"), "committed")
        self.assertEqual(self.git("ls-tree", "review/new", "local.txt"), "")

    def test_refuses_exclusion_already_tracked_on_shared(self):
        self.git("switch", "-q", "shared")
        self.write("tasks/team-data", "shared file")
        self.commit("Keep shared task data")
        self.git("switch", "-q", "contributor")
        self.git("merge", "--ff-only", "shared")
        self.write("product.txt", "publish this")
        self.commit("Develop further")
        before = self.git("show-ref")
        self.export("--check-only", success=False)
        self.review("review/collision", success=False)
        self.assertEqual(self.git("show-ref"), before)

    def test_preserves_executable_and_symbolic_link_entries(self):
        self.write("bin/tool", "tool contents")
        try:
            (self.root / "run").symlink_to("bin/tool")
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"Symbolic links unavailable: {error}")
        self.git("add", "bin/tool", "run")
        self.git("update-index", "--chmod=+x", "bin/tool")
        self.git("commit", "-qm", "Add executable and symbolic link")
        self.review("review/modes")
        self.assertEqual(self.git("ls-tree", "-r", "review/modes"),
                         self.git("ls-tree", "-r", "contributor"))
        self.assertTrue(self.git("ls-tree", "review/modes", "bin/tool").startswith("100755 "))
        self.assertTrue(self.git("ls-tree", "review/modes", "run").startswith("120000 "))


if __name__ == "__main__":
    unittest.main()
