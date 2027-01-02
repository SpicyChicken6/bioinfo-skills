---
name: devfolder
description: Set up or upgrade a software project, resume work from its development plan, or design, implement and review web UI with Emil Kowalski's skills, Plotbook references and component libraries. Also use for branch-only agent files or cleanup of agent-created worktrees and branches.
---

# Devfolder

## Choose the scope

Read applicable project instructions, READMEs and existing decisions. Identify
the project root, inspect manifests, lockfiles and checks, and review Git
status and relevant staged and unstaged changes. Preserve unrelated edits.
Ask only about missing goals, users or constraints that block the next step.

- **Git workflow only** — go straight to [optional Git workflows](#optional-git-workflows).
- **Web UI in an existing project** — go to [web UI work](#web-ui-work).
  A review or a screen change does not require scaffolding.
- **Start or upgrade** — follow the setup steps below. For routine maintenance,
  [resume from the project](#resume-work).

## Start or upgrade a project

1. Reuse the covering repository. For a new standalone project, initialize
   Git at the root. Choose a maintained stack that fits the main workflow.
2. Merge the [development rules](assets/AGENTS.md) into `AGENTS.md`. Adapt
   [README.md](assets/README.md) and the [layout](assets/project-layout.md)
   to `README.md` and `docs/project-layout.md`. Leave enough local guidance
   for a future session without this skill. Preserve project instructions,
   human notes, scripts, settings and existing paths on upgrades.
3. For web projects, adapt [the design brief](assets/DESIGN.md) to `DESIGN.md`
   and [the resource guide](assets/design-resources.md) to
   `docs/design-resources.md`. For other projects omit the web section and
   UI links. Resolve template links relative to their destinations.
4. For new projects configure the root Pixi workspace described in the
   development rules. Reuse established toolchains on upgrades. Configure
   [the development plan and preview](references/workflow.md). Generate or
   update locks with the package manager before running locked checks.
5. Implement only the requested scope. Follow [web UI work](#web-ui-work)
   for any screens being built. Verify setup from the root, including the
   documented commands, links and Git exclusions. Report checks run, pending
   steps and open decisions.

For **scaffold only**, write the agreed structure, configuration, plan and
documentation. Skip installs, builds, runtime checks and preview generation.
Check paths and links statically. Mark unverified commands and pending setup.

## Resume work

Follow local instructions and use the [development rules](assets/AGENTS.md)
for gaps. Identify the relevant task, prerequisites, previous review, outputs
and next check. Treat a plan as context. A pending item alone does not authorize
work. Preserve task IDs and dependencies when updating the plan. Check callers,
links, tests and CI after a move. Refresh the [preview](references/workflow.md)
when the plan changes, subject to scaffold-only scope.

## Web UI work

1. Inspect any existing `DESIGN.md`, components and tokens. Use the
   [screen workflow](assets/DESIGN.md) for gaps. Define the user action,
   failure state and observable success condition.
2. Use the project's `docs/design-resources.md` or the
   [resource guide](assets/design-resources.md). Invoke the most relevant
   available Emil skill. For example, use `emil-design-eng` to polish a
   control or `improve-animations review` to assess existing motion. Respect
   user-only invocations. Use the guide's fallback if a skill is unavailable.
3. For an open design choice, look up a comparable interaction in Plotbook
   when available. Turn one relevant principle into a check and adapt a
   reference to the current stack. Skip broad research for a known local fix.
4. For a review, return evidence, impact and prioritized fixes without
   editing. For implementation, build the smallest complete interaction,
   verify the affected states and record only confirmed design decisions.
   Report what was observed and which checks remain unverified.

## Optional Git workflows

- To track agent instructions and task notes on a personal development branch
  while sending product changes to a shared branch, use the
  [filtered review branch workflow](references/review-branches.md).
- To retire finished agent worktrees and branches, use the
  [clone-local cleanup hook](references/worktree-cleanup.md). Establish which
  workspaces the agents own and start with its report mode.
