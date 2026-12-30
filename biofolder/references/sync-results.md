# Upload manual results

Use a remote already configured in rclone, such as a Box, OneDrive, or Google
Drive connection. `--remote` takes the configured name (for example, `my-box`),
with an optional trailing colon. Use the remote name shown by `rclone listremotes`.
`--destination` is the folder path within that remote. Quote paths with spaces.

```bash
# Preview: no files are uploaded. --dry-run is also accepted explicitly.
pixi run --locked sync-results --remote my-box --destination Project_Results

# Upload new or changed files when ready.
pixi run --locked sync-results --remote my-box --destination Project_Results --upload

# Limit either mode to one existing module.
pixi run --locked sync-results --remote my-onedrive --destination "Research/Project Results" --module transcriptomics
```

Without Pixi, replace `pixi run --locked sync-results` with
`python3 scripts/biofolder.py sync-results` from the project root.

The command selects existing files in `manual/results/`, `manual/figures/`,
and `manual/tables/` across all modules. Tasks without manual results contribute
no files. Sync never creates a manual workspace or falls back to agent outputs.
Use `--module` to limit the selection even when invoking from inside a module.
Existing numbered modules retain their full names.
The helper ignores inherited file filters and preserves remote configuration
and credentials.

The destination preserves each file's project-relative path.

```text
modules/transcriptomics/tasks/01-differential-expression/manual/tables/genes.csv
→ my-box:Project_Results/modules/transcriptomics/tasks/01-differential-expression/manual/tables/genes.csv
```

Agent workspaces and other task directories, including `code/`, `data/`, and
`logs/`, are outside the selection. Keep raw inputs in their designated data
directories. Notebook checkpoints, `.gitkeep`, `.DS_Store`, and symlinks are
excluded. The command uses [rclone copy](https://rclone.org/commands/rclone_copy/)
with checksum comparison to upload new or changed files. If the remote does not
support a common checksum, rclone falls back to file size for comparison.
It never deletes remote files, including results previously
uploaded from agent workspaces.

## Setup

Install the [project commands](scaffold-commands.md) and provide rclone in
the environment that runs the helper. Preserve existing customizations. In
an existing project, set up sync only when requested.

- With Pixi, use `pixi add rclone`, track the manifest and lockfile, then check
  `pixi run --locked rclone version` and `pixi run --locked sync-results --help`.
- Without Pixi, check `rclone version` and
  `python3 scripts/biofolder.py sync-results --help` in the selected runtime.
  Keep credentials separate from any container image.

The user configures credentials separately. List available remote names with
`rclone listremotes` in that environment. Preview the selection before the
first upload and report setup or access failures. Upload only on request.
