# Quarto project wiki toolkit

## Enable the bundled wiki

The toolkit reads a Research Flow plan at `docs/workflow.yaml` with
`project.name` and a `tasks` list. It needs no other installed skill.
If the project lacks a compatible plan, use its existing report conventions
or agree on a report format with the user. Do not invent tasks or create a
plan as part of a wiki request.

For a new wiki, copy the complete [report toolkit](../assets/report/) into
`scripts/biofolder-wiki/` at the project root, including the hidden
`template/.gitignore`. Keep the template pristine. Preserve any customized
helper or existing files. Use Python 3.10+ with PyYAML and a working
Quarto CLI. Prefer project Pixi dependencies. Reuse a compatible
existing CLI via PATH or set `QUARTO_BIN` to its executable path. Verify
`quarto --version` or its equivalent. Do not install these tools on unrelated
projects.

For Pixi projects, add these tasks to the existing `[tasks]` or
`[tool.pixi.tasks]` table, preserving other tasks. Run from the project root.

```toml
wiki-init = "python -B scripts/biofolder-wiki/wiki.py init"
wiki-check = "python -B scripts/biofolder-wiki/wiki.py check"
wiki-render = "python -B scripts/biofolder-wiki/wiki.py render"
```

Run `pixi run wiki-init`. It scaffolds `docs/wiki/` and preserves existing
wikis in `docs/report/`. Keep a single active wiki. If both locations contain
wikis, confirm which one to keep before moving any files.
Follow the active wiki's `README.md`, copied from the
[authoring guide](../assets/report/template/README.md).
Without Pixi, run the Python commands above directly with the project
interpreter. Track the helpers, sources, config and report ignore file. Keep HTML,
render caches and local snapshot out of Git. Do not change existing projects as
part of a skill update.

## Optional publishing

Keep hosting project-specific. Only configure a publisher for a requested
deployment. For example, if a reviewed project uploader takes the approved
HTML file as its final argument, a separate Pixi task can invoke it.

```toml
wiki-publish = "python -B scripts/biofolder-wiki/wiki.py publish -- python scripts/upload_report.py"
```

This uploader is a project-provided example, never installed automatically.
The helper checks the current source snapshot and HTML digest, then passes the
verified file path to the explicit command without a shell. Only run the task
when the user requests publication to the intended destination. Confirm the
audience and contents, including downloadable data, and verify the deployed
result. Keep passwords out of sources, command lines, logs and Git.
