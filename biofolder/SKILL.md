---
name: biofolder
description: Organize bioinformatics projects into modules and tasks, set up reproducible environments, document settings and workflows, and generate project wiki.
---

# Biofolder

## Initialize a project

1. Inspect existing instructions, files, Git changes and environments. Clarify
   any missing goals, data locations, sample identifiers, initial tasks or
   compute constraints needed for setup.
2. Reuse the covering Git repository or initialize one at the project root.
   Adapt the [root README](assets/project-README.md) and merge the
   [project instructions](assets/AGENTS.md) into the root `AGENTS.md`.
   Preserve local instructions and include the full project rules so future
   sessions can work without Biofolder.
3. [Set up and verify the environment](references/pixi-environment.md).
   Install all eight [project commands](references/scaffold-commands.md)
   with both helpers and `config/access.yaml` for service references.
   For scaffold-only requests, skip package installation and runtime checks.
4. Create the requested modules and tasks following `AGENTS.md` and the
   [example layout](references/project-layout.md). Reference datasets in place.
5. Check the layout, links and Git exclusions. Commit the scaffold and
   environment definitions separately from unrelated work. Report incomplete
   setup and open decisions.

Leave token entry and project approvals to the user. Skip analysis, Jupyter
MCP setup, uploads, wiki generation and publication unless requested.

## Maintain an existing project

Follow the project's `AGENTS.md` for routine work. Use the
[project instructions](assets/AGENTS.md) for gaps, including guidance on
[runs](assets/AGENTS.md#analysis-runs), [result sync](references/sync-results.md)
and [project wiki requests](assets/AGENTS.md#project-wiki).

- When upgrading, merge changes to `AGENTS.md` and the
  [helpers and commands](references/scaffold-commands.md). Preserve project
  customizations, existing workspaces and task numbering.
- For requested moves, check downstream dependencies, update references and
  verify affected workflows.
- Use the [methods](assets/task-methods.md), [decision](assets/decisions.md)
  and [plotting](assets/plotting.yaml) templates as needed. Provide the
  [human review template](assets/task-review.md) on request.
- Follow the [credential guide](references/access.md) for service references,
  shared tokens, direct HTTPS requests and trusted scripts.

## Update source

Use the [Biofolder directory on GitHub](https://github.com/SpicyChicken6/bioinfo-skills/tree/main/biofolder) for updates.
