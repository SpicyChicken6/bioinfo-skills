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
3. [Choose and verify the environment](references/pixi-environment.md).
   Skip installation for scaffold-only requests.
4. Install the four [core commands](references/scaffold-commands.md).
   Create the requested modules and tasks following `AGENTS.md` and the
   [example layout](references/project-layout.md). Reference datasets in place.
5. Check the layout, links and Git exclusions. Commit the scaffold and
   environment definitions separately from unrelated work. Report incomplete
   setup and open decisions.

Leave analysis, Jupyter MCP setup, credentials, uploads, wiki generation and
publication out of initialization unless requested.

## Maintain an existing project

Follow the project's `AGENTS.md` for routine work. Use the
[project instructions](assets/AGENTS.md) for gaps, including guidance on
[runs](assets/AGENTS.md#analysis-runs), [result sync](references/sync-results.md)
and [project wiki requests](assets/AGENTS.md#project-wiki).

- When upgrading, merge changes to `AGENTS.md` and the
  [helper and commands](references/scaffold-commands.md). Preserve project
  customizations, existing workspaces and task numbering.
- For requested moves, check downstream dependencies, update references and
  verify affected workflows.
- Use the [methods](assets/task-methods.md), [decision](assets/decisions.md)
  and [plotting](assets/plotting.yaml) templates as needed. Provide the
  [human review template](assets/task-review.md) on request.
- Adapt [access.yaml](assets/access.yaml) for service references as needed.
  Install [token commands for HTTPS and trusted scripts](references/access.md)
  only on request. Default to project scope. Leave token entry and approval
  of shared access to the user.

## Update source

Use the [Biofolder directory on GitHub](https://github.com/SpicyChicken6/bioinfo-skills/tree/main/biofolder) for updates.
