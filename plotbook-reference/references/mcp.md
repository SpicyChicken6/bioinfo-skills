# Plotbook MCP

The [server](../mcp/server.mjs) runs over stdio and shares [storage and
validation](../mcp/core/) with the Plotbook editor. The server reads a
separate collection on demand and sends selected
content directly to the client. It opens no network port, executes no archived
scripts and performs no Git operations or publication.

## Connect a library

Use Node.js 22.12+ and npm. Run these commands from the installed
`plotbook-reference/` folder. Keep private data outside the skill.

1. Choose an existing Plotbook `library/` containing `catalog.json`,
   `templates/` and `assets/`. For a new checkout of the private collection,
   follow the [Git helper's download instructions](git-fallback.md#sync-before-reading)
   and use the `library/` inside the returned root.
2. Run the [setup helper](../scripts/setup.mjs) to install locked dependencies
   and print the Codex registration command. Add `--register` to register
   the server as `plotbook` directly.

   ```sh
   node scripts/setup.mjs --library /absolute/path/to/library --register
   codex mcp get plotbook
   ```

3. For a trusted editor, add `--write`. An optional inbox accepts files by
   plain filename. Use an existing dedicated directory containing only
   approved uploads. Keep the working library separate from any deployment
   checkout.

   ```sh
   node scripts/setup.mjs --library /absolute/path/to/library --write --import-dir /absolute/path/to/inbox --register
   ```

For manual setup, run `npm ci --prefix mcp`. Configure the client to launch
the absolute Node executable with the absolute path to `mcp/server.mjs`
and the chosen server flags. When migrating an existing client, point it
at the skill's server and retain the same library and intended write mode.
Reconnect and verify that `search_figures` reads the expected collection.

The server resolves the library in order from `--library`, `DATA_DIR`,
`$PLOTBOOK_ROOT/library`, `$XDG_DATA_HOME/plotbook/library` and
`~/.local/share/plotbook/library`. The first two specify the library
directory itself. Local changes and the hosted gallery can differ. Preserve
uncommitted edits when refreshing the collection.

## Read references

| Tool | Inputs and results |
| --- | --- |
| `search_figures` | Use `query` and optional `category`, `analysis`, `language`, `hasCode` and `hasData` filters. Choose `collection` of `figures` (default), `workflows` or `all`. Pass `nextOffset` as `offset` to read another page. |
| `get_figure` | Pass `id` for metadata, attribution, `updatedAt`, a file list and an inline preview. Set `includeImage: false` for text only or choose an image `fileId` for a particular panel. |
| `get_code` | Pass `id` for the main script. Select a chapter by `fileId` or a `section` such as `intro`, `environment`, `interpretation` or `notes`. Follow `nextOffset` until null for full text. |
| `get_reuse_guide` | Pass `id` and optional `analysis`. Check `reviewed`, date and adaptation evidence. A missing review gives no assurance of suitability. |
| `get_example_data` | Pass `id` and a listed data `fileId`. Preview up to 25 plain-text lines or 8,192 characters. |
| `search_inspiration`, `get_inspiration` | Search the inspiration board by `query` or `kind`. Retrieve a preview, notes and source by `id`. |

## Save a requested change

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

The catalog and per-record files live in the selected library. The optional
inspiration board uses `inspiration.json` and `inspiration/` there. A dated
review belongs in the adjacent `docs/` folder. The latest matching
`analysis-reuse-review-YYYY-MM-DD.json` supplies reuse records by figure ID.
Keep the entire collection, reviews and inbox outside this public repository.
