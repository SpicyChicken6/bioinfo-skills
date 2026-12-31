```text
project/                              # Omit Pixi files for container-only projects
├── README.md                          # Project background and research questions only
├── AGENTS.md                          # Project commands and rules for tasks, reviews and runs
├── pixi.toml                          # One project workspace and repeatable tasks
├── pixi.lock                          # Committed dependency resolution
├── .pixi/                             # Generated environments (Git-ignored)
├── .git/                              # Git metadata (a file in a worktree)
├── .gitignore
├── scripts/
│   ├── biofolder-wiki/                # Optional local wiki tools and starter files
│   ├── biofolder_secrets.py           # Optional encrypted token storage and command access
│   └── biofolder.py                   # Module, task, run and result sync commands
├── config/                            # Shared configuration without credentials
│   ├── access.yaml                    # Optional service endpoints and credential references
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
│   │       │       ├── figures/         # Analysis plots by run
│   │       │       │   ├── run-001/
│   │       │       │   └── run-002/
│   │       │       ├── tables/
│   │       │       │   ├── run-001/
│   │       │       │   └── run-002/
│   │       │       ├── docs/
│   │       │       │   ├── methods.md   # Task methods, run settings and report links
│   │       │       │   ├── decisions.md # Optional, for significant task decisions
│   │       │       │   ├── review.md    # Optional human review and next steps
│   │       │       │   └── runs/        # One reservation per attempt
│   │       │       │       ├── run-001/
│   │       │       │       │   ├── report.md  # Results, checks, interpretation and caveats
│   │       │       │       │   └── workflow.svg  # Chart of the recorded steps
│   │       │       │       └── run-002/
│   │       │       │           ├── report.md
│   │       │       │           └── workflow.svg
│   │       │       └── logs/
│   │       │           ├── run-001/
│   │       │           └── run-002/
│   │       └── 02-differential-expression/  # One run so far
│   │           ├── README.md
│   │           └── agent/             # Abbreviated here
│   │               ├── docs/methods.md
│   │               ├── docs/runs/run-001/report.md
│   │               ├── docs/runs/run-001/workflow.svg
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
