---
name: devfolder
description: Start a lightweight software project, design or review web UI, or manage branch-only agent files and cleanup of agent worktrees and branches.
---

# Devfolder

For an existing project, go directly to [web UI](#web-ui) or the
[requested Git workflow](#optional-git-workflows).

## Start a project

1. Clarify the goal, users and constraints if the brief is unclear.
2. Apply the [development rules](assets/AGENTS.md) and adapt these templates.
   - [AGENTS.md](assets/AGENTS.md) → `AGENTS.md`
   - [README.md](assets/README.md) → `README.md`
   - [Project layout](assets/docs/project-layout.md) → `docs/project-layout.md`
   - Web only — [DESIGN.md](assets/DESIGN.md) → `DESIGN.md` and
     [design resources](assets/docs/design-resources.md) → `docs/design-resources.md`
3. Create `docs/workflow.yaml` and its preview using the
   [workflow reference](references/workflow.md).
4. Implement the requested scope.

## Web UI

Follow the project's `DESIGN.md` or the [UI guide](assets/DESIGN.md).
Use the matching Emil skill when available. Consult only the relevant
[design resources](assets/docs/design-resources.md) for skill selection, Plotbook
inspiration, principles or components. Keep reviews read-only.

## Optional Git workflows

- To track agent instructions and task notes on a personal development branch
  while sending product changes to a shared branch, use the
  [filtered review branch workflow](references/review-branches.md).
- To retire finished agent worktrees and branches, use the
  [clone-local cleanup hook](references/worktree-cleanup.md). Establish which
  workspaces the agents own and start with its report mode.
