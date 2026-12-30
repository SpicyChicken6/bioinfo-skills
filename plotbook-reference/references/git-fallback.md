# Plotbook read fallback

The Git helper uses a full checkout. Prefer [MCP](mcp.md) for on-demand
reads. If MCP is unavailable and the user has or requests a full checkout,
use the bundled
[Python helper](../scripts/plotbook.py) with Python 3.10+, Git and access
to the private [Plotbook repository](https://github.com/SpicyChicken6/plotbook).
Resolve the script relative to the installed skill. No web app is required.

## Sync before reading

Run `sync` once each time the skill falls back to Git. It clones `main` on
first use or fast-forwards a clean checkout. Reuse configured GitHub
credentials and keep credentials out of commands, URLs and files.

```bash
python3 /path/to/plotbook-reference/scripts/plotbook.py sync
```

- The checkout defaults to `PLOTBOOK_ROOT`, then `$XDG_DATA_HOME/plotbook`,
  then `~/.local/share/plotbook`. For a specific destination put
  `--root /absolute/path/plotbook` before every subcommand.
- On first download, tell the user the host and absolute location when
  cloning begins and confirm the resulting location in the final response.
  Report permission issues at the chosen location instead of silently moving it.
- If another sync is active, wait for it to finish. Preserve local work,
  branches and remotes when a refresh fails. Explain access or checkout
  conflicts without retrying unchanged failures. Use a stale cache only when
  the task permits, disclosing the failed update and cached commit.

## Inspect a selection

Use the same checkout for all reads. Search returns catalog summaries.
`show` resolves the selected record's paths against the checkout.

```bash
python3 /path/to/plotbook-reference/scripts/plotbook.py search "heatmap 热图" --limit 6
python3 /path/to/plotbook-reference/scripts/plotbook.py show FIGURE_ID
python3 /path/to/plotbook-reference/scripts/plotbook.py search "color 配色" --kind inspiration
```

Open `preview_path` in an image viewer on the checkout host. Inspect
`record.code`, `record.codeFilename`, `record.files` and the relevant chapter
files at `local_path`. Check `record.paper`, `record.source` and
`record.sourceAttribution` for provenance. Do not assume the Git snapshot
includes edits made in another library.
