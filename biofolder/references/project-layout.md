# Example project layout

This example shows a Pixi project with three modules. Choose modules for the
study and create only the directories needed. Keep Pixi dependencies in the
manifest and lockfile. Omit Pixi files for [container-only projects](pixi-environment.md#containers).

```text
project/
├── README.md                          # Project background and research questions only
├── AGENTS.md                          # Ownership, Git and environment rules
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
│   ├── README.md                      # Sources, locations, provenance, access notes
│   ├── raw/                           # Original shared inputs (read-only)
│   ├── metadata/                      # Sample sheets and data dictionaries
│   ├── interim/                       # Shared intermediate datasets
│   └── processed/                     # Shared analysis-ready datasets
├── docs/
│   └── report/                        # Optional Quarto wiki, created on request
│       ├── README.md                  # Local update and render instructions
│       ├── _quarto.yml
│       ├── index.qmd                  # Section order
│       ├── sections/                  # Findings by research question
│       └── report.html                # Generated offline HTML, Git-ignored
├── modules/
│   ├── transcriptomics/
│   │   ├── README.md                  # Module description, requirements, task links
│   │   ├── config/                    # Modality-specific parameters, if needed
│   │   ├── docs/                      # Optional, only for content shared across tasks
│   │   │   ├── methods.md             # Only for shared procedures
│   │   │   └── decisions.md           # Only for decisions affecting multiple tasks
│   │   ├── data/                      # Data specific to this module
│   │   │   ├── README.md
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
│   │       │       │   └── run-002/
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

## Plotting preferences

Adapt the [plotting example](../assets/plotting.yaml) into `config/plotting.yaml`
when the project has shared preferences. Key palettes by metadata field and
exact group label. Under `plots`, record a project-relative example file or
Plotbook figure ID and what to reuse for each plot type. Keep analysis
parameters in the task methods.

## Task and module documentation

The [scaffold commands](scaffold-commands.md) create the task README, `agent/`
subdirectories and [methods record](../assets/task-methods.md) linked from
**Plan**. Existing tasks keep their contents and numbers.

Create `agent/docs/decisions.md` only when a task needs a record of a significant
choice, its alternatives and trade-offs. For example, a decision about a
threshold used only in quality control belongs with that task.

If several tasks share a procedure or decision, create only the relevant file
under the module's `docs/`. For example, two tasks that use the same sample
matching procedure can link to `modules/transcriptomics/docs/methods.md`.
Each task keeps its own inputs, settings, deviations and run summaries.

For a major task or module decision, use the [decision template](../assets/decisions.md).
Obtain explicit human approval before applying the proposal and record the
outcome in the same file. A human can approve directly in conversation or
in an existing review. Keep human-written `review.md` intact.

## Analysis runs

New tasks start with no runs. [`add-run`](scaffold-commands.md#reserve-an-analysis-run)
reserves the next ID for one existing task under `agent/docs/runs/` and creates
matching folders in `agent/figures/`, `agent/tables/` and `agent/logs/`.
Numbering starts at `run-001` independently for each task. The helper skips
past the highest ID in these folders and any run-specific code, data or
legacy `agent/results/` folders. It never fills gaps.

Reserve a new ID for changed inputs, parameters or methods, or when rerunning
a completed analysis. Resume an unchanged, incomplete attempt with its
existing ID. Leave earlier results and unversioned files in place.

Keep common code and inputs shared. Use matching run folders under `agent/code/`,
`agent/data/interim/` or `agent/data/processed/` only when needed. Append all
run summaries to the task's single `agent/docs/methods.md`. Link accepted
artifacts by exact path in the task README.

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
