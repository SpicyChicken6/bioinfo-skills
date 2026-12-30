# Plotbook MCP

The [server](../mcp/server.mjs) runs locally over stdio and shares its
[storage and validation](../mcp/core/) with the Plotbook editor. The MCP
client starts the process. It opens no network port and never runs archived
scripts, commits changes or publishes the library.

## Connect to private GitHub

Use Node.js 22.12+, npm and the GitHub CLI (`gh`). Every host needs read
access to [private Plotbook](https://github.com/SpicyChicken6/plotbook).
Sign in with `gh auth login` on that host or supply `GH_TOKEN` through
the client's secret environment. Never put a token in a command or skill.
Make sure the server can find `gh` on its PATH.

From the installed skill directory, run the [setup helper](../scripts/setup.mjs).
It installs locked dependencies. Without `--register` it prints the registration
command. Add `--write` only for an editing client.

```sh
node scripts/setup.mjs --github --register
codex mcp get plotbook
```

For another MCP client, run `npm ci --prefix mcp --ignore-scripts` and configure
the client to launch Node with the absolute path to `mcp/server.mjs` and
`--github`. Reconnect and check `search_figures` with `collection: "all"`.

### Sync and caching

- The first tool call in each MCP server process checks the private
  repository's main branch and loads its catalog and file index. Reads
  keep using that revision until a manual `sync_catalog` or the check
  before `apply_change`. There are no timed catalog checks.
- A search needs no figure files. A figure lookup loads its own metadata
  and optionally an image. Scripts, datasets, inspiration and review files
  download when requested. Unchanged files are reused across commits and
  sessions. A code edit preview reads the previous script for comparison.
- Results report `sync.revision`, `sync.checkedAt` and `sync.stale`. If a
  refresh fails, disclose that cached results may be outdated. Use
  `sync_catalog` to retry after reconnecting. A missing file requires
  GitHub access. Never substitute an older file for a changed one.
- The private download cache defaults to `~/.cache/plotbook-reference`.
  Override with `--cache-dir` or set `XDG_CACHE_HOME`. Objects are verified
  by Git blob ID. They persist until the cache is cleared. To free space,
  stop the server and clear only this cache. Reconnect online to repopulate it.
- Local additions and edited records live separately under
  `~/.local/share/plotbook-reference/edits` by default. Use `--edits-dir`
  or set `XDG_DATA_HOME`. A local edit takes precedence in search and pins
  its original attachments. Check `localEdit` and `upstreamChanged` on hits
  or in a record's `sync` field. Review differences before publishing.
  Drafts can reference private files by ID. Keep the edits directory backed
  up and never copy its partial catalog over the full collection.

### Work directly with a local library

Pass `--library` to select a local collection with no GitHub traffic.
This mode reads and writes that directory directly. For an editing client
an optional dedicated inbox accepts plain filenames in either mode.

```sh
node scripts/setup.mjs --library /absolute/path/to/library --write --import-dir /absolute/path/to/inbox --register
```

With no explicit source, `DATA_DIR` or `$PLOTBOOK_ROOT/library` selects a
local library, in that order. Otherwise the server uses GitHub. To switch
an existing checkout-based client, replace `--library` and its path with
`--github`. Retain intentional write and inbox flags. Keep the old checkout
for unpublished work. Its changes do not transfer automatically.

## Read references

| Tool | Inputs and results |
| --- | --- |
| `sync_catalog` | GitHub only. Refresh now and check the revision, freshness and total records. |
| `search_figures` | Use `query` and optional `category`, `analysis`, `language`, `hasCode` and `hasData` filters. Choose `collection` of `figures` (default), `workflows` or `all`. Pass `nextOffset` as `offset` to read another page. |
| `get_figure` | Pass `id` for metadata, attribution, `updatedAt`, a file list and an inline preview. Set `includeImage: false` for text only or choose an image `fileId` for a particular panel. |
| `get_code` | Pass `id` for the main script. Select a chapter by `fileId` or a `section` such as `intro`, `environment`, `interpretation` or `notes`. Follow `nextOffset` until null for full text. |
| `cache_file` | GitHub only. Pass `id` and a listed `fileId` for an original file up to 50 MiB, or omit `fileId` for the cover. Use the read-only `localPath` on the server host and `name` for its original extension. Never execute downloaded files. |
| `get_reuse_guide` | Pass `id` and optional `analysis`. Check `reviewed`, date and adaptation evidence. A missing review gives no assurance of suitability. |
| `get_example_data` | Pass `id` and a listed data `fileId`. Preview up to 25 plain-text lines or 8,192 characters. |
| `search_inspiration`, `get_inspiration` | Search the inspiration board by `query` or `kind`. Retrieve a preview, notes and source by `id`. |

## Save a requested change

In GitHub mode the first save of an upstream record rechecks its version.
If the record changed or GitHub is unavailable, refresh before retrying.
Saved edits remain local in both modes.

1. **Preview.** For an edit, use `get_figure` to obtain the current `id` and
   `updatedAt`. Read the full text or list before replacing it. Send only
   intended changes to `update_figure`. A bookmark request looks like this.

   ```json
   {
     "id": "<record ID>",
     "expectedUpdatedAt": "<exact updatedAt from get_figure>",
     "changes": { "favorite": true }
   }
   ```

   For an addition, check for duplicates before calling `add_figure`.
   Supply a title, preview and approved code, files and attribution. Use
   `collection: "workflows"` and `intro` for a tutorial. An inbox upload
   takes `{"filename":"plot.png"}` and an inline upload takes
   `{"name":"plot.png","base64":"…"}`. Prefer the inbox for large files.

2. **Review and save.** Both tools validate without saving. Stop for a
   preview-only request. If the proposal matches the requested change, call
   `apply_change` with its `previewId` once in the same session. The latest
   three previews remain available for up to ten minutes.
3. **Verify.** Read the saved record again with `get_figure`. Confirm
   `updatedAt` and the changed fields. Use `get_code` for changed code or
   truncated text and refresh file IDs. Report the record ID and verified
   changes. On a conflict, reread before previewing again. If the save
   outcome is uncertain, check the collection before attempting another save.

## Library layout

A local library uses `catalog.json`, `templates/` and `assets/`. The private
GitHub library also publishes `metadata/<id>.json` with the file inventory
and attribution, omitting embedded script fields. The optional
inspiration board uses `inspiration.json` and `inspiration/` there. A dated
review belongs in the adjacent `docs/` folder. The latest matching
`analysis-reuse-review-YYYY-MM-DD.json` supplies reuse records by figure ID.
Keep the entire collection, reviews and inbox outside this public repository.
