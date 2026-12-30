# Example project layout

This example shows a Pixi project with three modules. Choose modules for the
study and create only the directories needed. Keep Pixi dependencies in the
manifest and lockfile. Omit Pixi files for [container-only projects](pixi-environment.md#containers).

```text
project/
├── README.md                          # Project background and research questions only
├── AGENTS.md                          # Project commands and rules for tasks, reviews and runs
├── pixi.toml                          # One project workspace and repeatable tasks
├── pixi.lock                          # Committed dependency resolution
├── .pixi/                             # Generated environments (Git-ignored)
├── .git/                              # Git metadata (a file in a worktree)
├── .gitignore
├── scripts/
│   ├── biofolder-wiki/                # Optional local wiki tools and starter files
│   └── biofolder.py                   # Module, task, run and result sync commands
├── config/                            # Shared configuration without credentials
│   ├── environment.yaml               # Optional runtime settings such as image pins and mounts
│   └── plotting.yaml                  # Optional group colors and reference plots
├── data/                              # Inputs and datasets shared across modules
│   ├── README.md                      # Shared datasets, versions, provenance and access
│   ├── raw/                           # Original shared inputs (read-only)
│   ├── metadata/                      # Sample sheets and data dictionaries
│   ├── interim/                       # Shared intermediate datasets
│   └── processed/                     # Shared analysis-ready datasets
├── docs/
│   └── wiki/                          # Optional Quarto wiki, created on request
│       ├── README.md                  # Local update and render instructions
│       ├── _quarto.yml
│       ├── index.qmd                  # Section order
│       ├── sections/                  # Findings by research question
│       │   └── 95-software.qmd        # Software, environments and reference resources
│       └── report.html                # Generated offline HTML, Git-ignored
├── modules/
│   ├── transcriptomics/
│   │   ├── README.md                  # Module description, requirements, task links
│   │   ├── config/                    # Modality-specific parameters, if needed
│   │   ├── docs/                      # Optional, only for content shared across tasks
│   │   │   ├── methods.md             # Only for shared procedures
│   │   │   └── decisions.md           # Only for decisions affecting multiple tasks
│   │   ├── data/                      # Data specific to this module
│   │   │   ├── README.md              # Module-specific datasets and terms of use
│   │   │   ├── raw/                   # Original transcriptomics inputs
│   │   │   ├── metadata/
│   │   │   ├── interim/               # Intermediate data reused across tasks
│   │   │   └── processed/             # Analysis-ready data reused across tasks
│   │   └── tasks/
│   │       ├── 01-quality-control/    # Two runs in this example
│   │       │   ├── README.md          # Task description, plan, and output
│   │       │   └── agent/             # Agent-owned work and its artifacts
│   │       │       ├── code/
│   │       │       ├── tests/
│   │       │       ├── data/
│   │       │       │   ├── interim/
│   │       │       │   └── processed/
│   │       │       ├── figures/
│   │       │       │   ├── run-001/
│   │       │       │   │   └── workflow.svg  # Chart of the recorded steps
│   │       │       │   └── run-002/
│   │       │       │       └── workflow.svg
│   │       │       ├── tables/
│   │       │       │   ├── run-001/
│   │       │       │   └── run-002/
│   │       │       ├── docs/
│   │       │       │   ├── methods.md   # One per task, includes all run summaries
│   │       │       │   ├── decisions.md # Optional, for significant task decisions
│   │       │       │   ├── review.md    # Optional human review and next steps
│   │       │       │   └── runs/        # One reservation per attempt
│   │       │       │       ├── run-001/
│   │       │       │       └── run-002/
│   │       │       │           └── report.md  # Optional supporting report
│   │       │       └── logs/
│   │       │           ├── run-001/
│   │       │           └── run-002/
│   │       └── 02-differential-expression/  # One run so far
│   │           ├── README.md
│   │           └── agent/             # Abbreviated here
│   │               ├── docs/methods.md
│   │               ├── docs/runs/run-001/
│   │               ├── figures/run-001/
│   │               ├── tables/run-001/
│   │               └── logs/run-001/
│   ├── proteomics/
│   │   ├── README.md
│   │   ├── config/
│   │   ├── data/                      # README.md, raw/, metadata/, interim/, processed/
│   │   └── tasks/
│   │       ├── 01-quality-control/    # README.md + agent/
│   │       └── 02-differential-abundance/ # README.md + agent/
│   └── multimodal-integration/
│       ├── README.md
│       ├── config/
│       ├── data/                      # Same data categories, only where needed
│       └── tasks/
│           ├── 01-sample-alignment/   # README.md + agent/
│           └── 02-joint-analysis/     # README.md + agent/
└── .archive/
    └── YYYY-MM-DD_description/
        └── README.md                  # Retirement reason, original paths, replacements
```

## Dataset records

Adapt the [dataset template](../assets/data-README.md) for shared inputs in
`data/README.md` or module-specific inputs in `modules/<module>/data/README.md`.
Link each task's methods to the dataset version it used. Reuse existing
records and add entries only when there are datasets to document.

## Plotting preferences

The [plotting example](../assets/plotting.yaml) shows how to reuse group
colors across plots and reference a volcano plot in `config/plotting.yaml`.
See [Figures](../assets/AGENTS.md#figures) for the plotting settings.

## Task and module documentation

The [scaffold commands](scaffold-commands.md) create the task README, `agent/`
subdirectories and [methods record](../assets/task-methods.md) linked from
**Plan**. Existing tasks keep their contents and numbers.

For example, a major threshold choice specific to quality control belongs in
that task's `agent/docs/decisions.md`. Two tasks that share a sample matching
procedure can link to `modules/transcriptomics/docs/methods.md`. See the
[decision template](../assets/decisions.md) and
[human approval rules](../assets/AGENTS.md#methods-and-decisions).

## Analysis runs

New tasks start with no runs. [`add-run`](scaffold-commands.md#reserve-an-analysis-run)
reserves the next ID for one existing task under `agent/docs/runs/` and creates
matching folders in `agent/figures/`, `agent/tables/` and `agent/logs/`.
Numbering starts at `run-001` independently for each task. The helper skips
past the highest ID in these folders and any run-specific code, data or
legacy `agent/results/` folders. It never fills gaps.

In the example, quality control has two runs and differential expression
has one. Each task keeps one methods record across its runs. When documenting
a run, embed its workflow chart using a path relative to `agent/docs/methods.md`,
such as `../figures/run-001/workflow.svg`. See the
[run rules](../assets/AGENTS.md#analysis-runs) for resuming work, versioning
outputs and recording results.

## Human work

Users can add `manual/` beside `agent/` when needed. For example, a user who
wants to keep their own figures can run this from the project root.

```bash
mkdir -p modules/transcriptomics/tasks/01-quality-control/manual/figures
```

Agents create this folder only on explicit request. Keep
[human reviews](../assets/task-review.md) in `agent/docs/review.md` even
when there is no manual workspace. See the [project rules](../assets/AGENTS.md)
for ownership and data placement.
