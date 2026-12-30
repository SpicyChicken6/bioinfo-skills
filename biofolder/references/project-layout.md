# Example project layout

This example shows a Pixi project with three modules. Choose modules for the
study and create only the directories needed. For [container projects](pixi-environment.md#containers),
document the pinned image and launch command in `docs/environment.md`. Omit
Pixi files if the project runs entirely in containers.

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
│   └── biofolder.py                   # Module, task and result sync commands
├── config/                            # Shared configuration without credentials
├── data/                              # Inputs and datasets shared across modules
│   ├── README.md                      # Sources, locations, provenance, access notes
│   ├── raw/                           # Original shared inputs (read-only)
│   ├── metadata/                      # Sample sheets and data dictionaries
│   ├── interim/                       # Shared intermediate datasets
│   └── processed/                     # Shared analysis-ready datasets
├── docs/
│   ├── report/                        # Optional Quarto wiki, created on request
│   │   ├── README.md                  # Local update and render instructions
│   │   ├── _quarto.yml
│   │   ├── index.qmd                  # Section order
│   │   ├── sections/                  # Findings by research question
│   │   └── report.html                # Generated offline HTML, Git-ignored
│   ├── workflow.yaml                  # Canonical task list and dependencies (Research Flow)
│   ├── workflow-preview.html          # Offline viewer refreshed after YAML edits
│   ├── environment.md                 # Image pins, runtime and launch details if needed
│   ├── methods.md                     # Optional cross-task methods overview
│   └── decisions.md                   # Decisions that affect multiple tasks
├── modules/
│   ├── transcriptomics/
│   │   ├── README.md                  # Module description, requirements, task links
│   │   ├── config/                    # Modality-specific parameters, if needed
│   │   ├── data/                      # Data specific to this module
│   │   │   ├── README.md
│   │   │   ├── raw/                   # Original transcriptomics inputs
│   │   │   ├── metadata/
│   │   │   ├── interim/               # Intermediate data reused across tasks
│   │   │   └── processed/             # Analysis-ready data reused across tasks
│   │   └── tasks/
│   │       ├── 01-quality-control/
│   │       │   ├── README.md          # Task description, plan, and output
│   │       │   └── agent/             # Agent-owned work and its artifacts
│   │       │       ├── code/
│   │       │       ├── tests/
│   │       │       ├── data/
│   │       │       │   ├── interim/
│   │       │       │   └── processed/
│   │       │       ├── figures/
│   │       │       ├── tables/
│   │       │       ├── docs/
│   │       │       │   ├── methods.md  # Task inputs, data processing, analysis, and validation
│   │       │       │   ├── review.md   # Optional human-written review and next-task guidance
│   │       │       │   └── workflow.md # Optional orchestration notes linking to methods.md
│   │       │       └── logs/
│   │       └── 02-differential-expression/
│   │           ├── README.md
│   │           └── agent/             # Same structure as above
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

The [scaffold commands](scaffold-commands.md) create the task README, `agent/`
subdirectories and [methods record](../assets/task-methods.md) linked from
**Plan**. Existing tasks keep their contents and numbers. Dependencies belong
in the [workflow plan](workflow-yaml.md).

Users can add `manual/` beside `agent/` when needed. For example, a user who
wants to keep their own figures can run this from the project root.

```bash
mkdir -p modules/transcriptomics/tasks/01-quality-control/manual/figures
```

Agents create this folder only on explicit request. Keep
[human reviews](../assets/task-review.md) in `agent/docs/review.md` even
when there is no manual workspace. See the [project rules](../assets/AGENTS.md)
for ownership and data placement.
