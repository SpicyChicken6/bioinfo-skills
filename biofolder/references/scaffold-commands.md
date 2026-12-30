# Project commands

Copy [the helper](../assets/biofolder.py) to `<project>/scripts/biofolder.py`.
It finds the project root from that location and uses only the Python 3
standard library for scaffolding. [Result sync](sync-results.md) also needs
rclone. During initialization, set up all four commands. Existing projects
keep their own helper. To enable `add-run`, update that copy and add the
Pixi task below if using Pixi. Preserve project customizations.

Check existing copies of the helper when adding tasks. If a legacy helper
creates `manual/` automatically, update its task creation logic or create the
new task by hand. Leave existing workspaces intact.

## Pixi

Merge the tasks into `pixi.toml`, or use `[tool.pixi.tasks]` in a Pixi-enabled
`pyproject.toml`. Keep the default task working directory and preserve
`INIT_CWD` so the helper can identify the caller's module and task.

```toml
[tasks]
add-module = "python scripts/biofolder.py module"
add-task = "python scripts/biofolder.py task"
add-run = "python scripts/biofolder.py run"
sync-results = "python scripts/biofolder.py sync-results"
```

After setup, ensure the lockfile matches the manifest before running tasks.

```bash
pixi run --locked add-module transcriptomics
pixi run --locked add-task transcriptomics differential-expression
cd modules/transcriptomics
pixi run --locked add-task enrichment
```

## Without Pixi

Run from the project root in the chosen environment. For a container, mount
the project so the helper can read existing files and write new task folders.

```bash
python3 scripts/biofolder.py module transcriptomics
python3 scripts/biofolder.py task transcriptomics differential-expression
cd modules/transcriptomics
python3 ../../scripts/biofolder.py task enrichment
```

## Reserve an analysis run

Run `add-run` once per new attempt on an existing task. Choose one invocation
based on the current directory. Each call reserves another ID.

| Where you are | Pixi | Direct Python |
| --- | --- | --- |
| Project root | `pixi run --locked add-run transcriptomics 01-differential-expression` | `python3 scripts/biofolder.py run transcriptomics 01-differential-expression` |
| Module | `pixi run --locked add-run differential-expression` | `python3 ../../scripts/biofolder.py run differential-expression` |
| Task | `pixi run --locked add-run` | `python3 ../../../../scripts/biofolder.py run` |

From a task subdirectory, omit both names and adjust the path to the helper
when calling Python directly. The helper also accepts `add-run` as an alias
for `run`. Use the full numbered folder name if a short name is ambiguous.

The command prints the new `agent/docs/runs/run-NNN` path and creates matching
directories under `agent/figures/`, `agent/tables/` and `agent/logs/`. Each
contains a `.gitkeep`. The command reserves space only. It leaves the README,
methods, decisions, reviews, existing results and human work untouched.
See [analysis runs](project-layout.md#analysis-runs) for numbering and resuming.

## Module and task defaults

- Modules are unnumbered. A new module contains `tasks/` and a README with
  **Description**, **Requirements** and **Tasks**. Omit **Requirements**
  when none apply.
- Task creation adds a missing module. Inside a module, supply the task name
  alone. The next number is one above the highest existing number in the
  module, starting at `01`. Never fill gaps.
- Quote names with spaces. New names become lowercase and hyphenated. Existing
  module names match exactly first, then by unique normalized name. Use the
  full name for ambiguous matches or legacy numbered modules.
- Each new task gets a shared README with **Description**, **Plan** and
  **Output**, plus the [standard `agent/` folders](project-layout.md). **Plan**
  links to `agent/docs/methods.md` from the [methods template](../assets/task-methods.md).
  Empty directories contain `.gitkeep`. When creating tasks by hand, include
  the same methods record and link.
- New tasks start with no [analysis runs](project-layout.md#analysis-runs).
  Create `agent/docs/decisions.md` and shared module docs only as needed
  under the [project rules](../assets/AGENTS.md#methods-and-decisions).
- Users can create `manual/` alongside `agent/` when they need it. Only add
  the requested subfolders, such as `manual/figures/`, on explicit request.
- Module and task commands print the path and leave existing tasks untouched.
  After adding a task, link its README under **Tasks** in the module README.
  The helper only links the tasks directory.

Verify project, module and task invocations in a temporary project. Repeating
`add-task` preserves the task. Repeating `add-run` gives it a new run ID.
