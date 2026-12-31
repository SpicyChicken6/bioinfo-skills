# Project commands

Copy [the helper](../assets/biofolder.py) to `<project>/scripts/biofolder.py`.
It finds the project root from that location and uses only the Python 3
standard library for scaffolding. [Result sync](sync-results.md) also needs
rclone. Set up all four commands during initialization. The optional
[secret commands](access.md) have separate dependencies. For upgrades, merge
the helper changes and any missing Pixi tasks. Check that the project copy
supports `run` and leaves `manual/` out of new tasks.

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
based on the current directory. To resume an unchanged attempt, follow the
[run rules](../assets/AGENTS.md#analysis-runs).

| Where you are | Pixi | Direct Python |
| --- | --- | --- |
| Project root | `pixi run --locked add-run transcriptomics 01-differential-expression` | `python3 scripts/biofolder.py run transcriptomics 01-differential-expression` |
| Module | `pixi run --locked add-run differential-expression` | `python3 ../../scripts/biofolder.py run differential-expression` |
| Task | `pixi run --locked add-run` | `python3 ../../../../scripts/biofolder.py run` |

From a task subdirectory, omit both names and adjust the path to the helper
when calling Python directly. The helper also accepts `add-run` as an alias
for `run`. Use the full numbered folder name if a short name is ambiguous.

The command prints the new `agent/docs/runs/run-NNN` path for `report.md`
and `workflow.svg`. It reserves matching directories under `agent/figures/`,
`agent/tables/` and `agent/logs/`. Each starts with only a `.gitkeep`.
The command leaves the README, methods, decisions, reviews, existing results
and human work untouched.

### Run numbering

Each task has its own sequence. `add-run` checks `docs/runs/`, `figures/`,
`tables/`, `logs/`, `code/`, `data/interim/`, `data/processed/` and legacy
`results/` under the task's `agent/` directory. If it finds no run IDs, it
starts at `run-001`. Otherwise it adds one to the highest number and leaves
gaps untouched.

## Module and task defaults

- Task creation adds a missing module. Inside a module, supply the task name
  alone. The helper assigns the next number above the highest existing one.
- Quote names with spaces. New names become lowercase and hyphenated. Existing
  module names match exactly first, then by unique normalized name. Use the
  full name for ambiguous matches or legacy numbered modules.
- The helper creates the task README, [`agent/` folders](project-layout.md)
  and linked [methods record](../assets/task-methods.md). Empty directories
  contain `.gitkeep`. Both commands print the path and preserve existing tasks.
- Follow the [project instructions](../assets/AGENTS.md#modules-and-tasks)
  to complete the READMEs and link the task from its module.

Verify project, module and task invocations in a temporary project. Repeating
`add-task` preserves the task. Repeating `add-run` gives it a new run ID.
