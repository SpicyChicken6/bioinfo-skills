"""Export committed development files onto a local review branch of a shared base."""

import argparse
import os
from pathlib import Path
import subprocess
import sys


def git(*args, data=None):
    return subprocess.run(["git", *args], input=data, stdout=subprocess.PIPE, check=True).stdout


def exclude_path(value):
    parts = value.rstrip("/").split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise argparse.ArgumentTypeError("use a literal path relative to the repository root")
    return os.fsencode("/".join(parts))


def filtered_tree(tree, excludes):
    """Rebuild only trees containing an excluded path. Keep Git names as bytes."""
    entries = git("ls-tree", "--full-tree", "-z", tree).split(b"\0")[:-1]
    kept = []
    for entry in entries:
        header, name = entry.split(b"\t", 1)
        if name in excludes:
            continue
        if header.startswith(b"040000 tree "):
            prefix = name + b"/"
            children = {path[len(prefix):] for path in excludes if path.startswith(prefix)}
            if children:
                child = filtered_tree(header.split()[2], children)
                if child is None:
                    continue
                entry = b"040000 tree " + child + b"\t" + name
        kept.append(entry)
    if kept == entries:
        return tree
    if not kept:
        return None
    return git("mktree", "-z", data=b"\0".join(kept) + b"\0").strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="development ref to export")
    parser.add_argument("--base", required=True, help="freshly fetched shared ref")
    parser.add_argument("--exclude", type=exclude_path, action="append", required=True,
                        help="omit this literal root-relative file or directory (repeatable)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-only", action="store_true", help="preview without creating a branch (default)")
    mode.add_argument("--branch", help="create a new local review/<topic> branch")
    parser.add_argument("--message-file", type=Path, help="commit message including attribution")
    args = parser.parse_args()
    if (args.branch is None) != (args.message_file is None):
        parser.error("--branch and --message-file must be given together")
    if args.branch is not None:
        if not args.branch.startswith("review/"):
            parser.error("choose a new branch under review/")
        git("check-ref-format", "refs/heads/" + args.branch)
        message = args.message_file.read_bytes()
        if not message.strip():
            parser.error("the commit message is empty")

    source, base = (git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").strip()
                    for ref in (args.source, args.base))
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", base, source]).returncode
    if ancestor != 0:
        raise SystemExit("Cannot establish that the source contains the shared base. Sync it first.")
    excludes = set(args.exclude)
    shared = git("--literal-pathspecs", "ls-tree", "-z", "--full-tree", "--name-only", base, "--", *excludes)
    if shared:
        paths = ", ".join(repr(os.fsdecode(path)) for path in shared.split(b"\0") if path)
        raise SystemExit(f"Base already tracks excluded paths: {paths}. Migrate them separately.")

    tree = filtered_tree(git("rev-parse", source + b"^{tree}").strip(), excludes)
    if tree is None:
        tree = git("mktree", data=b"").strip()
    if tree == git("rev-parse", base + b"^{tree}").strip():
        print("No shared changes to export.")
        return
    subprocess.run(["git", "diff", "--no-ext-diff", "--no-relative", "--name-status", base, tree], check=True)
    if args.branch is None:
        print("Preview complete. No branch created.")
        return
    commit = git("commit-tree", tree, "-p", base, data=message).strip()
    # An empty expected old value makes creation fail if another export won the race.
    git("update-ref", "--no-deref", "refs/heads/" + args.branch, commit, "")
    print(f"Created {args.branch} at {commit.decode()}.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except OSError as error:
        sys.exit(str(error))
