---
name: devfolder
description: Start a lightweight software project, or add a Git workflow for branch-only agent files or cleanup of agent-created worktrees and branches.
---

# Devfolder

For a Git workflow request on an existing project, go directly to the
applicable workflow below. Keep the existing project structure.

## Start a project

1. If the brief is missing or unclear, ask focused questions about the goal,
   users, main workflow, and constraints before recommending a stack.
2. Apply the [development rules](assets/AGENTS.md) during setup and adapt these
   templates to the project:
   - [AGENTS.md](assets/AGENTS.md) → `AGENTS.md`
   - [README.md](assets/README.md) → `README.md`
   - [Project layout](assets/project-layout.md) → `docs/project-layout.md`
   - [DESIGN.md](assets/DESIGN.md) → `DESIGN.md`, for web UI projects
3. Create `docs/workflow.yaml` and its preview using the
   [workflow reference](references/workflow.md).
4. Implement the requested scope; leave future plan items pending.

## Optional Git workflows

- To track agent instructions and task notes on a personal development branch
  while sending product changes to a shared branch, use the
  [filtered review branch workflow](references/review-branches.md).
- To retire finished agent worktrees and branches, use the
  [clone-local cleanup hook](references/worktree-cleanup.md). Establish which
  workspaces the agents own and start with its report mode.
