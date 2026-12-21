# Quarto project wiki

Use for a requested project report, wiki, or freshness check. Keep the root README
focused on research questions. The wiki is a dated synthesis. The workflow plan,
task READMEs, methods, human reviews and original outputs retain their roles.

## First inspect the project

Read project instructions, the root README, `docs/workflow.yaml`, relevant task
READMEs, methods and human reviews. If a report exists, read its README, Quarto
config, extensions, hooks and deployment instructions. Preserve its conventions,
source tree, and paths. Use its documented local-only switch if a render would
publish. If none exists, isolate a nonpublishing build or report the blocker.
Do not run an unknown publisher, migrate an existing report, reconfigure hosting,
or copy project credentials into this skill. A request to check freshness alone
does not authorize installation, edits, rendering or deployment.

## Enable the bundled wiki

For a new wiki, copy the complete [report toolkit](../assets/report/) into
`scripts/biofolder-wiki/` at the project root, including the hidden
`template/.gitignore`. Keep the template pristine. Preserve any customized
helper or existing files. Use Python 3.10+ with PyYAML (in the Biofolder starter)
and a working Quarto CLI. Prefer project Pixi dependencies. Reuse a compatible
existing CLI via PATH or set `QUARTO_BIN` to its executable path. Verify
`quarto --version` or its equivalent. Do not install these tools on unrelated
projects.

Add the following tasks to the existing `[tasks]` or `[tool.pixi.tasks]` table,
preserving other tasks. Keep the working directory at the project root.

```toml
wiki-init = "python -B scripts/biofolder-wiki/wiki.py init"
wiki-check = "python -B scripts/biofolder-wiki/wiki.py check"
wiki-render = "python -B scripts/biofolder-wiki/wiki.py render"
```

Run `pixi run wiki-init`. It scaffolds `docs/report/` and preserves existing
reports. Follow the [installed README](../assets/report/template/README.md).
If Pixi is unavailable, the equivalent commands work directly with the project
Python. Track the helpers, sources, config and report ignore file. Keep HTML,
render caches and local snapshot out of Git. Do not change existing projects as
part of a skill update.

## Update only when requested

1. Run `pixi run wiki-check` first. Report new runs, changed inputs, status
   changes, stale evidence, and potentially affected downstream sections.
   Compare the relevant records manually if there is no local baseline. For a
   check-only request, stop after reporting findings.
2. Use stable task IDs. Read the task README **Output** links and supporting
   methods to determine which artifacts were accepted. Planned outputs,
   completion, workspace ownership and a higher run number never establish
   acceptance. Keep accepted evidence when a later run fails. Flag conflicts,
   changed cohorts and unresolved caveats for review. Distinguish exploratory
   work from supported findings. Preserve human authorship and review notes.
3. Curate the scientific narrative by question across modules. Include the
   cohort, denominator, comparison, effect size and uncertainty where available.
   Show relevant plots and tables beside each claim. Reference exact artifacts
   in place. Cite the task, workspace, run ID, data version and methods entry.
   Avoid private identifiers, secrets, and unapproved embedded rows or columns.
   Revisit synthesis, limitations and next steps when evidence changes.
   Keep the linked workflow block generated from recorded dependencies.
   Use [Diagram Design](workflow-yaml.md#workflow-charts) for authored workflow
   charts. Place the offline SVG beside the relevant question or methods, with
   alt text and a caption. Avoid duplicating the automatic task map.
   For an overview of related questions, findings and decisions, use the
   optional linked mind map in the [authoring guide](../assets/report/template/README.md#flowcharts-and-mind-maps).
4. Map each task-backed section to its workflow IDs in the numbered left contents
   panel. Use up to three levels of heading and concise bold lead-ins where
   useful. Under headings, include known section update dates, sources and
   review notes as documented in the report README. Do not reset dates on
   untouched sections. Keep editorial labels independent of task state. Refresh
   the overview and add a dated changelog entry explaining material changes and
   superseded findings. Preserve history. A render alone never writes conclusions.
5. Run `pixi run wiki-render`. Inspect logs and the offline page, including table
   values against the source, figure readability, captions, links, the status
   labels, and narrow-screen navigation. Confirm `wiki-check` reports no changes.
   Link `docs/report/report.html` and summarize remaining limitations. On failure,
   report the failure and treat the previous output as stale.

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
