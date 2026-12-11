"""Run clone-local cleanup against disposable Git repositories and real hooks."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


ASSETS = Path(__file__).resolve().parents[1] / "devfolder/assets"
CLEANER = ASSETS / "cleanup_worktrees.py"


@unittest.skipUnless(os.name == "posix", "cleanup uses POSIX file locking")
class CleanupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "primary"
        self.root.mkdir()
        self.managed = self.root.parent / "managed worktrees"
        self.managed.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "-b", "dev")
        self.git("config", "user.name", "Example")
        self.git("config", "user.email", "example@example.org")
        (self.root / ".gitignore").write_text("cache/\n", encoding="utf-8")
        self.git("add", ".gitignore")
        self.git("commit", "-qm", "Initial files")
        self.git("config", "devfolder.cleanupBase", "dev")
        self.git("config", "devfolder.cleanupRoot", str(self.managed))
        self.git("config", "devfolder.cleanupPrefix", "agent/")
        self.git("config", "devfolder.cleanupGraceDays", "0")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], check=True, cwd=cwd or self.root,
                              env=self.env, text=True, capture_output=True).stdout.strip()

    def clean(self, *args, require_success=True):
        result = subprocess.run([sys.executable, str(CLEANER), *args], cwd=self.root,
                                env=self.env, text=True, capture_output=True)
        if require_success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def tree(self, name, path=None):
        path = path or self.managed / name
        self.git("worktree", "add", "-qb", "agent/" + name, str(path), "dev")
        return path

    def refs(self):
        return self.git("for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()

    def test_retire_only_after_release_grace_and_apply(self):
        done = self.tree("done")
        active = self.tree("active")
        self.clean("--release", str(done))
        self.git("config", "devfolder.cleanupGraceDays", "2")
        self.clean("--apply")
        self.assertTrue(done.is_dir())
        self.git("config", "devfolder.cleanupGraceDays", "0")
        self.clean()
        self.assertTrue(done.is_dir())
        self.clean("--apply")
        self.assertFalse(done.exists())
        self.assertNotIn("agent/done", self.refs())
        self.assertTrue(active.is_dir())
        self.assertIn("agent/active", self.refs())
        self.clean("--apply")

    def test_recheck_worktree_and_owner_state(self):
        for name in ("ignored", "untracked", "staged", "locked", "advanced", "reclaimed", "nested"):
            path = self.tree(name)
            self.clean("--release", str(path))
            if name == "ignored":
                (path / "cache").mkdir()
                (path / "cache" / "data").write_bytes(b"results")
            elif name == "untracked":
                (path / "notes").write_bytes(b"draft")
            elif name == "staged":
                (path / ".gitignore").write_text("cache/\n*.tmp\n")
                self.git("add", ".gitignore", cwd=path)
            elif name == "locked":
                self.git("worktree", "lock", str(path))
            elif name == "advanced":
                self.git("commit", "--allow-empty", "-qm", "New tip", cwd=path)
                self.git("merge", "--ff-only", "agent/advanced")
            elif name == "reclaimed":
                self.clean("--reclaim", str(path))
            else:
                self.tree("child", path / "child")
        self.clean("--apply")
        for name in ("ignored", "untracked", "staged", "locked", "advanced", "reclaimed", "nested"):
            self.assertTrue((self.managed / name).is_dir(), name)
            self.assertIn("agent/" + name, self.refs())
        self.assertEqual((self.managed / "ignored/cache/data").read_bytes(), b"results")

    def test_orphan_branch_needs_owner_handoff_and_ancestry(self):
        self.git("branch", "agent/retire")
        self.git("branch", "agent/active")
        self.git("branch", "personal")
        self.clean("--release-branch", "agent/retire")
        topic = self.tree("unmerged")
        self.git("commit", "--allow-empty", "-qm", "Unique work", cwd=topic)
        self.clean("--release", str(topic), require_success=False)
        outside = self.tree("outside", self.root.parent / "user managed")
        self.clean("--release", str(outside), require_success=False)
        self.clean("--release-branch", "personal", require_success=False)
        self.clean("--apply")
        self.assertNotIn("agent/retire", self.refs())
        self.assertEqual(set(self.refs()), {"dev", "personal", "agent/active", "agent/unmerged", "agent/outside"})
        self.assertTrue(topic.is_dir())
        self.assertTrue(outside.is_dir())

    def test_detached_worktrees_need_a_matching_release_and_merged_tip(self):
        names = ("done", "in-use", "new-tip", "dirty", "unmerged")
        for name in names:
            path = self.managed / name
            self.git("worktree", "add", "-q", "--detach", str(path), "dev")
            if name == "unmerged":
                self.git("commit", "--allow-empty", "-qm", "Unique work", cwd=path)
            if name != "in-use":
                self.clean("--release", str(path))
            if name == "new-tip":
                self.git("commit", "--allow-empty", "-qm", "Retained old id", cwd=self.root)
                self.git("checkout", "-q", "--detach", "dev", cwd=path)
            if name == "dirty":
                (path / "notes").write_bytes(b"unfinished")
        before = self.refs()
        self.clean("--apply")
        self.assertFalse((self.managed / "done").exists())
        for name in names[1:]:
            self.assertTrue((self.managed / name).is_dir(), name)
        self.assertEqual(self.refs(), before)

    def test_hook_on_integration_update_from_linked_checkout(self):
        self.git("switch", "-qc", "shared")
        integration = self.root.parent / "integration checkout"
        self.git("worktree", "add", "-q", str(integration), "dev")
        common = self.root / ".git"
        state = common / "devfolder"
        state.mkdir(exist_ok=True)
        shutil.copyfile(CLEANER, state / CLEANER.name)
        hooks = self.root.parent / "custom-hooks"
        hooks.mkdir()
        self.git("config", "core.hooksPath", str(hooks))
        script = hooks / "reference-transaction"
        shutil.copyfile(ASSETS / script.name, script)
        script.chmod(0o755)
        self.git("config", "devfolder.cleanupMode", "apply")
        self.git("branch", "agent/finished")
        self.clean("--release-branch", "agent/finished")
        self.git("branch", "unrelated")
        self.assertIn("agent/finished", self.refs())
        self.env["DEVFOLDER_CLEANUP"] = "0"
        self.git("commit", "--allow-empty", "-qm", "Suppressed update", cwd=integration)
        self.env.pop("DEVFOLDER_CLEANUP")
        self.assertIn("agent/finished", self.refs())
        self.git("commit", "--allow-empty", "-qm", "Trigger hook", cwd=integration)
        deadline = time.monotonic() + 8
        while "agent/finished" in self.refs() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertNotIn("agent/finished", self.refs())
        self.assertTrue((state / "cleanup.log").is_file())


if __name__ == "__main__":
    unittest.main()
