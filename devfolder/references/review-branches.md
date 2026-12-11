# Keep selected files on a development branch

Use this workflow when collaborators need the product code and you want to
version agent instructions, task notes, or workflow records on a personal
branch. A normal merge or squash from that branch can include those files.
The [export helper](../assets/export_review.py) builds one review commit whose
only parent is the shared tip. Its tree contains the committed development
snapshot minus the exact paths you select. Public additions, edits, renames
and deletions all carry through. Export when the entire product snapshot is
ready for review.

### Set up on the development branch

1. Identify the integration branch and the shared target. Below, `alice/dev`
   integrates local agent work, and `origin/main` is the shared target.
2. Choose exact repository-relative files or directories. Keep team guidance,
   build inputs, and shared documentation wherever collaborators need them.
   A directory entry covers its descendants. For example, `tasks` leaves
   `tasks.py` and `tasks-public/` in the export.
3. Copy the helper to a development-only path such as
   `agent-tools/export_review.py`. Record the export command and exclusions
   alongside it and commit both on the development branch. If you exclude
   `AGENTS.md`, the workflow YAML, or its preview, adapt the README template,
   relative links, and CI so the shared checkout works on its own.

A pushed development branch is readable by people with access to that
remote. Exclusions only control future shared snapshots. The helper stops if
the shared tip already tracks a selected path. Review any migration of
already-shared files separately. Existing history stays accessible.

### Create and review an export

Run from the project root in the development checkout. Fetch the target and
bring any new shared commits into development first. Resolve and test that
merge as usual. The helper checks ancestry against the local refs you supply.

```sh
git fetch origin
git switch alice/dev
git merge origin/main
python3 agent-tools/export_review.py --source alice/dev --base origin/main \
  --exclude AGENTS.md --exclude tasks --exclude agent-tools --check-only
```

Write the review commit message in a file outside the checkout. Describe the
product changes and include the project's normal attribution, including a
`Co-authored-by: Codex <noreply@openai.com>` trailer for Codex work.
Use the same exclusions to create a fresh local review branch.

```sh
python3 agent-tools/export_review.py --source alice/dev --base origin/main \
  --exclude AGENTS.md --exclude tasks --exclude agent-tools \
  --branch review/sample-validation --message-file ../review-message.txt
git diff --name-status origin/main..review/sample-validation
git log -1 --format=full review/sample-validation
```

Inspect the diff and test the exported checkout, including its docs and
build inputs. On an empty export, there is nothing to publish. When ready,
open the usual PR from the review branch into the shared branch. After it
merges, fetch and merge the updated shared branch back into development
before the next export. The branch-only files remain on development.
