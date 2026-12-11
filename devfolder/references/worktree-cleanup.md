# Clean up finished agent work

Use this for a Git clone where agents create linked worktrees and temporary
local branches. Identify the branch that receives completed work. If you use
filtered review branches, this is usually the personal integration branch.
The shared branch has different commit parents, so it cannot prove which
agent tips have merged.

### Configure one clone

The [cleaner](../assets/cleanup_worktrees.py) uses Python 3.9+ on Linux or
macOS and Git with `worktree list --porcelain -z` support.
Place a copy in the **common Git directory** so it remains available from
every linked checkout, including those on branches without the skill files.
Run these examples from the primary checkout. Substitute this skill's
absolute asset directory and values that match the local agent launcher.

```sh
assets=/path/to/devfolder/assets
common=$(git rev-parse --path-format=absolute --git-common-dir)
mkdir -p "$common/devfolder"
cp "$assets/cleanup_worktrees.py" "$common/devfolder/cleanup_worktrees.py"
git config --local devfolder.cleanupBase alice/dev
git config --local --add devfolder.cleanupRoot "$PWD/.claude/worktrees"
git config --local --add devfolder.cleanupRoot "$HOME/.codex/worktrees"
git config --local --add devfolder.cleanupPrefix 'claude/'
git config --local --add devfolder.cleanupPrefix 'codex/'
git config --local devfolder.cleanupMode report
python3 "$common/devfolder/cleanup_worktrees.py"
```

Use dedicated agent roots and prefixes. Leave personal worktrees, other
people's work, and workspaces managed by other applications outside those
roots. Before changing an established setup, list the values with
`git config --local --get-regexp '^devfolder\.cleanup'`.

### Connect the hook

Git's `reference-transaction` hook receives ref updates from all worktrees.
The [hook template](../assets/reference-transaction) filters for a committed,
non-deletion update of the configured local integration branch and starts the
clone's cleaner in the background. Logs go to `$common/devfolder/cleanup.log`.

Locate the active hook with
`git rev-parse --path-format=absolute --git-path hooks/reference-transaction`.
With the default hooks directory and an unused hook name, install the template
there as an executable. The link command below refuses to replace an existing
hook or symlink.

```sh
install -m 755 "$assets/reference-transaction" "$common/devfolder/reference-transaction"
mkdir -p "$common/hooks"
ln -s ../devfolder/reference-transaction "$common/hooks/reference-transaction"
```

If a hook already exists, integrate the dispatcher with its owner. Each
handler needs the transaction phase and a copy of the ref lines on stdin.
Preserve the existing handler's ordering and exit status. If
`core.hooksPath` points to a shared hook manager or tracked directory, use
its supported extension point. A relative hooks path can resolve to a
different directory in each worktree. Keep clone-specific configuration and
state in the common Git directory.

### Hand off and retire work

Have the owning session release its workspace **after its final write**,
once editors, background jobs and previews using it have stopped. This can
run as the launcher's completion callback. An empty process list on one
host cannot establish that a workspace on a shared filesystem is idle.
For a launcher without a completion callback, put the release command in
the project's agent instructions as the final step for a finished workspace.
Keep interrupted sessions available to resume.

```sh
python3 "$common/devfolder/cleanup_worktrees.py" --release /absolute/path/to/agent-worktree
# A finished local agent branch whose worktree was already removed
python3 "$common/devfolder/cleanup_worktrees.py" --release-branch codex/finished-task
```

In a new shell, recalculate `common` with the command from setup. Before
authorizing removal, `--release PATH` checks that the worktree is clean.
Preserve or move any wanted files first, including ignored analysis outputs.

Until release, the hook leaves the workspace and branch alone. Before
resuming released work, run `--reclaim PATH` (or `--reclaim-branch NAME`
for a branch handed off on its own). All writers sharing a clone need to
honor this handoff for automatic deletion to be appropriate.
For a detached worktree, the same path-based handoff records its exact
commit. Cleanup retires just that checkout after the commit reaches the
integration branch.

Reports are the default. Confirm the observed keep/remove decisions in a
disposable clone, then set `git config --local devfolder.cleanupMode apply`
to enable automatic local removal. `--apply` runs a single cleanup by hand.
The default grace period is two days from release or more recent Git
activity and can be changed with `devfolder.cleanupGraceDays`. A later update
to the integration branch triggers the next scan. On a quiet repository the
manual command can process an expired grace period.

The cleaner requires a released, merged tip within the configured scope.
Dirty, untracked or ignored files, locks, nested worktrees, and uncertain
state keep a checkout. A squash or cherry-pick can leave a tip outside the
integration branch's ancestry. Review those cases manually. Remote branches
and missing worktree registrations are outside the cleaner's scope.
Use `DEVFOLDER_CLEANUP=0` for one Git command or set
`devfolder.cleanupMode` to `off` to suspend the hook.
