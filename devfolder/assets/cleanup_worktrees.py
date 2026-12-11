#!/usr/bin/env python3
"""Report released agent worktrees and local branches eligible for collection."""
import argparse
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


def git(*args, cwd=None, ok=(0,), stdin=None, require_quiet=False):
    command = ["git", "--no-optional-locks", "--no-replace-objects", *args]
    result = subprocess.run(command, cwd=cwd, input=stdin, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=False)
    if result.returncode not in ok or (require_quiet and result.stderr):
        raise ValueError(os.fsdecode(result.stderr).strip() or f"{args[0]} failed")
    return os.fsdecode(result.stdout)


def config(key):
    values = git("config", "--local", "--null", "--get-all", "devfolder." + key, ok=(0, 1))
    return values.rstrip("\0").split("\0") if values else []


def trees():
    entries = git("worktree", "list", "--porcelain", "-z").rstrip("\0").split("\0\0")
    return [dict(field.partition(" ")[::2] for field in entry.split("\0")) for entry in entries]


def tip(ref, cwd=None):
    return git("rev-parse", "--verify", ref + "^{commit}", cwd=cwd).strip()


def reflog_time(ref, cwd=None):
    # %gD uses the reflog entry date. %ct would give the date of its target commit.
    selector = git("reflog", "show", "-1", "--date=unix", "--format=%gD", ref, cwd=cwd)
    match = re.search(r"@\{(\d+)\}\s*$", selector)
    if not match:
        raise ValueError(f"no reliable activity date for {ref}")
    return int(match[1])


def check_contents(path):
    root = Path(git("rev-parse", "--show-toplevel", cwd=path).rstrip("\n"))
    if root != path:
        raise ValueError("checkout missing or redirected")
    marks = git("ls-files", "-v", "-z", cwd=path, require_quiet=True).split("\0")
    if any(entry and (entry[0].islower() or entry[0] == "S") for entry in marks):
        raise ValueError("index hides tracked paths")
    status = git("-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
                 "status", "--porcelain=v1", "-z", "--untracked-files=all",
                 "--ignored=matching", "--ignore-submodules=none", cwd=path, require_quiet=True)
    if status:
        raise ValueError("staged, unstaged, untracked, or ignored files")


class Cleaner:
    def __init__(self):
        self.common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").rstrip("\n")).resolve(strict=True)
        self.state = self.common / "devfolder"
        bases = config("cleanupBase")
        if len(bases) != 1 or not bases[0]:
            raise ValueError("set one devfolder.cleanupBase")
        self.base = "refs/heads/" + bases[0]
        git("check-ref-format", self.base)
        tip(self.base)
        if git("symbolic-ref", "-q", self.base, ok=(0, 1)):
            raise ValueError("cleanupBase must be a direct local branch")
        self.prefixes = tuple(config("cleanupPrefix"))
        roots = [Path(p).expanduser() for p in config("cleanupRoot")]
        if not self.prefixes or not roots or any(not p.is_absolute() for p in roots):
            raise ValueError("configure agent branch prefixes and absolute managed roots")
        for prefix in self.prefixes:
            if not prefix.endswith("/"):
                raise ValueError("each cleanupPrefix must end in /")
            git("check-ref-format", "refs/heads/" + prefix + "example")
        self.roots = [p.resolve() for p in roots]
        primary = trees()[0]
        if "bare" in primary or git("rev-parse", "--is-inside-work-tree").strip() != "true":
            raise ValueError("run from a worktree of a non-bare repository")
        main = Path(primary["worktree"]).resolve()
        if any(p == main or p in main.parents for p in self.roots):
            raise ValueError("a managed root includes the primary checkout")
        grace = float((config("cleanupGraceDays") or ["2"])[-1])
        if not math.isfinite(grace) or grace < 0:
            raise ValueError("cleanupGraceDays must be finite and nonnegative")
        self.cutoff = time.time() - grace * 86400

    def managed(self, name):
        return name.startswith(self.prefixes) and "refs/heads/" + name != self.base

    def record_file(self, name):
        key = hashlib.sha256(os.fsencode(name)).hexdigest()
        return self.state / "releases" / key

    def register(self, args):
        inventory = trees()
        path = None
        detached = False
        if args.release or args.reclaim:
            path = Path(args.release or args.reclaim).resolve(strict=True)
            tree = next((w for w in inventory if Path(w["worktree"]) == path), None)
            if not tree or tree is inventory[0] or not any(p in path.parents for p in self.roots):
                raise ValueError("expected a registered worktree inside a managed root")
            detached = "detached" in tree
            name = "detached:" + str(path) if detached else tree.get("branch", "").removeprefix("refs/heads/")
        else:
            name = args.release_branch or args.reclaim_branch
        if not detached and not self.managed(name):
            raise ValueError("expected a non-protected agent branch with a configured prefix")
        ref = "HEAD" if detached else "refs/heads/" + name
        if not detached:
            git("check-ref-format", ref)
        record = self.record_file(name)
        if args.reclaim or args.reclaim_branch:
            record.unlink(missing_ok=True)
            print("Reclaimed", name)
            return
        oid = tip(ref, path)
        holders = [tree] if detached else [w for w in inventory if w.get("branch") == ref]
        if path:
            self.check_tree(path, holders, inventory, recent=False)
        elif holders:
            raise ValueError("branch still has a worktree; release that worktree by path")
        if tip(ref, path) != oid:
            raise ValueError("tip moved during release")
        obj = {"key": name, "oid": oid, "base": self.base, "path": str(path) if path else None,
               "registration": self.registration(path) if path else None, "released": time.time()}
        record.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=record.parent, delete=False) as output:
            json.dump(obj, output)
        os.replace(output.name, record)
        print("Released", name, obj["oid"])

    @staticmethod
    def registration(path):
        # A new checkout at the same path and commit needs its own release.
        info = (path / ".git").lstat()
        return [info.st_dev, info.st_ino, info.st_ctime_ns]

    def check_tree(self, path, holders, inventory, recent=True):
        if len(holders) != 1 or Path(holders[0]["worktree"]) != path:
            raise ValueError("registration changed")
        if path != path.resolve(strict=True) or not any(p in path.parents for p in self.roots):
            raise ValueError("path outside managed roots or redirected")
        if holders[0] is inventory[0] or "locked" in holders[0] or "prunable" in holders[0]:
            raise ValueError("primary, locked, or unavailable worktree")
        if any(path in Path(other["worktree"]).parents for other in inventory):
            raise ValueError("contains another registered worktree")
        gitfile = path / ".git"
        directory = Path(git("rev-parse", "--absolute-git-dir", cwd=path).rstrip("\n"))
        common = git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=path)
        if (not gitfile.is_file() or gitfile.is_symlink() or directory != directory.resolve(strict=True)
                or directory.parent != self.common / "worktrees"
                or Path(common.rstrip("\n")).resolve(strict=True) != self.common):
            raise ValueError("checkout belongs to a different Git registration")
        backpointer = (directory / "gitdir").read_bytes().rstrip(b"\n")
        if (directory / os.fsdecode(backpointer)).resolve(strict=True) != gitfile:
            raise ValueError("worktree backpointer has changed")
        if (git("symbolic-ref", "-q", "HEAD", cwd=path, ok=(0, 1)).strip() != holders[0].get("branch", "")
                or git("rev-parse", "HEAD", cwd=path).strip() != holders[0]["HEAD"]):
            raise ValueError("checked-out branch or tip has changed")
        operations = ("index.lock", "HEAD.lock", "MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD",
                      "REVERT_HEAD", "BISECT_START", "rebase-apply", "rebase-merge", "sequencer")
        if any(os.path.lexists(directory / name) for name in operations):
            raise ValueError("Git operation in progress")
        check_contents(path)
        if recent:
            if path == Path.cwd() or path in Path.cwd().parents:
                raise ValueError("current working directory")
            if max(reflog_time("HEAD", path), (directory / "HEAD").stat().st_mtime,
                   (directory / "index").stat().st_mtime) > self.cutoff:
                raise ValueError("recent worktree activity")

    def inspect(self, name, record, detached_path=None):
        inventory = trees()
        ref = "HEAD" if detached_path else "refs/heads/" + name
        if detached_path:
            holders = [w for w in inventory if Path(w["worktree"]) == detached_path and "detached" in w]
            if len(holders) != 1:
                raise ValueError("detached worktree registration has changed")
        else:
            holders = [w for w in inventory if w.get("branch") == ref]
        oid = tip(ref, detached_path)
        if (record["base"], record["key"], record["oid"]) != (self.base, name, oid):
            raise ValueError("release does not match the base, checkout, and tip")
        if git("symbolic-ref", "-q", ref, cwd=detached_path, ok=(0, 1)):
            raise ValueError("symbolic branch")
        base_oid = tip(self.base)
        if git("merge-base", base_oid, oid, ok=(0, 1)).strip() != oid:
            raise ValueError("tip has not merged into the integration branch")
        activity = max(float(record["released"]), int(git("show", "-s", "--format=%ct", oid)),
                       reflog_time(ref, detached_path))
        if not math.isfinite(activity) or activity > self.cutoff:
            raise ValueError("released, committed, or updated within the grace period")
        path = Path(record["path"]) if record["path"] else None
        if holders:
            if path is None:
                raise ValueError("branch now has a worktree")
            if any(w.get("HEAD") != oid for w in holders):
                raise ValueError("registered worktree tip differs from release")
            self.check_tree(path, holders, inventory)
            if self.registration(path) != record["registration"]:
                raise ValueError("released checkout was replaced")
            return path, base_oid
        if path and os.path.lexists(path):
            raise ValueError("released path still exists without the expected registration")
        return None, base_oid

    def collect(self, apply):
        failures = 0
        names = git("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").splitlines()
        candidates = [(name, None) for name in names if self.managed(name)]
        for tree in trees()[1:]:
            path = Path(tree["worktree"])
            if "detached" in tree and any(p in path.parents for p in self.roots):
                candidates.append(("detached:" + str(path), path))
        for name, detached_path in sorted(candidates):
            record_file = self.record_file(name)
            if not record_file.is_file():
                print("KEEP", name, "(no owner release)")
                continue
            try:
                record = json.loads(record_file.read_text())
                path, _ = self.inspect(name, record, detached_path)
            except (ValueError, KeyError, TypeError, OSError) as error:
                print("KEEP", name, str(error))
                continue
            print("APPLY" if apply else "WOULD REMOVE", name, record["oid"], path or "", flush=True)
            if not apply:
                continue
            try:
                if path:
                    git("worktree", "remove", "--", str(path))
                if not detached_path:
                    # Re-read registrations and tip. Verify both refs inside one transaction.
                    path, base_oid = self.inspect(name, record)
                    if path:
                        raise ValueError("worktree still registered")
                    ref = "refs/heads/" + name
                    checks = f"verify {self.base} {base_oid}\ndelete {ref} {record['oid']}\n"
                    git("update-ref", "--no-deref", "--stdin", stdin=os.fsencode(checks))
                record_file.unlink()
                print("REMOVED", name, record["oid"], flush=True)
            except (ValueError, OSError) as error:
                print("STOPPED", name, str(error), file=sys.stderr)
                failures += 1
        return bool(failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true")
    for action in ("release", "reclaim"):
        modes.add_argument("--" + action, metavar="PATH")
        modes.add_argument("--" + action + "-branch", metavar="NAME")
    args = parser.parse_args()
    for name in git("rev-parse", "--local-env-vars").splitlines():
        os.environ.pop(name, None)
    cleaner = Cleaner()
    if not any(vars(args).values()):
        return cleaner.collect(False)
    cleaner.state.mkdir(mode=0o700, exist_ok=True)
    with (cleaner.state / "cleanup.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if args.apply:
            return cleaner.collect(True)
        cleaner.register(args)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"Cleanup stopped: {error}")
