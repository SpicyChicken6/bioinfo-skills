# Development guidance

## Before editing

Read relevant instructions, READMEs and prior decisions. Check Git status,
staged changes and local modifications. Preserve human notes, custom commands
and unrelated work. Follow the project's [layout](docs/project-layout.md).

When resuming, find the relevant task in [the plan](docs/workflow.yaml).
Check its dependencies, last review and actual outputs. Work on the requested
scope only. Preserve IDs and links when updating a task. After plan edits,
refresh the read-only preview with the README command. If it fails, report
the failure and identify any previous preview as stale. For scaffold-only
work, skip installs, builds, runtime checks and preview generation. Check
paths and links statically and flag pending setup.

## Stack and configuration

- Prefer a maintained stack and a monorepo for related applications. Separate
  frontend and backend responsibilities. Share packages only for actual reuse.
- Keep one root Pixi workspace for runtimes and development tools. Use
  `pyproject.toml` for Python projects or `pixi.toml` otherwise. Track manifests
  and lockfiles. Run `pixi run --locked <task>` after locking the environment.
  Preserve existing toolchains and document exceptions.
- Manage JavaScript packages with npm or pnpm. Reuse the project's package
  manager and workspace configuration. Avoid global installs.
- Use [moon](https://moonrepo.dev/docs) only when useful for task coordination.
  Keep tasks in the Pixi environment and declare dependencies moon cannot infer.
- Reuse shared settings. Keep secrets and local data out of Git. Use placeholder
  values in example configuration and synthetic fixtures for shared examples.
  Check exclusions for local environment files, `.pixi/` and `node_modules/`.

## Web UI

Follow [the design brief](DESIGN.md) and [resource guide](docs/design-resources.md).
Use the matching Emil skill when available. Respect review-only scope and
user-only invocations. For open questions, connect one
design principle to a testable behavior and choose a reference that fits the
project. Reuse existing primitives first. Check the result on desktop and phone,
including keyboard focus, long content and reduced motion. Keep UI decisions
in `DESIGN.md` and link them from related tasks.

## Decisions and handoff

- Record consequential choices in the existing decision log or, if needed,
  `docs/decisions.md`. Include date, scope, proposal, rationale and trade-offs.
  Record acceptance only with a confirmed outcome and its source. Preserve
  earlier entries when a decision changes.
- Run focused checks for changed behavior. Add regression coverage for
  meaningful failures and broaden testing when risk warrants. Update affected
  commands, links and configuration examples in the README.
- Summarize results, remaining risks and the next check for unfinished work.
  Use Codex as the contributor for Codex-authored GitHub work.
