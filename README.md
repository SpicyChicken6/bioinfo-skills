# bioinfo-skills

Portable skills for bioinformatics and research, usable by Codex and Claude Code.

| Skill | Purpose |
| --- | --- |
| [biofolder](biofolder/SKILL.md) | Organize modules and tasks, set up reproducible environments, document settings and workflows, and generate a project wiki with [project-wiki](project-wiki/SKILL.md). |
| [research-diagrams](research-diagrams/SKILL.md) | Draw project dependency graphs, methods flowcharts and data flow maps for reports, papers and slides. |
| [project-wiki](project-wiki/SKILL.md) | Create and update offline Quarto research reports or check which findings need review. |
| [devfolder](devfolder/SKILL.md) | Start software projects with Pixi, a lightweight monorepo, UI design guidance, and a visual development plan. Set up branch-only agent files and worktree cleanup when needed. |
| [research-flow](research-flow/SKILL.md) | Read workflow YAML as context for requested work, without automatically executing or changing the plan. |
| [consensus-mcp](consensus-mcp/SKILL.md) | Search academic literature and retrieve full-text excerpts through Consensus MCP or its API. |
| [semantic-scholar-literature-search](semantic-scholar-literature-search/SKILL.md) | Search the Semantic Scholar API, enrich records, and export literature tables. |
| [plotbook-reference](plotbook-reference/SKILL.md) | Find and adapt scientific figures through Plotbook MCP, or add and edit library entries on request. |

## Omics

Install each skill from its own directory under [`omics/`](omics/), such as
`omics/cellxgene-browser/`.

| Skill | Purpose |
| --- | --- |
| [cellxgene-browser](omics/cellxgene-browser/SKILL.md) | Set up and launch CELLxGENE Annotate for single-cell H5AD data, locally or over SSH. |
| [over-representation-analysis](omics/over-representation-analysis/SKILL.md) | Run unranked-gene pathway ORA with GSEApy and MSigDB, including paired plots. |

## Start a project

```text
Use biofolder to initialize this project for bulk RNA-seq, proteomics, and
clinical metadata. Our goal is to identify disease-associated pathways.
Inspect existing files, ask for missing information, and use the default
Pixi environment. Reference datasets in place and skip analysis for now.
```

Biofolder adapts the [example layout](biofolder/references/project-layout.md)
and [project README](biofolder/assets/project-README.md), then merges the
[project instructions](biofolder/assets/AGENTS.md) into the project's `AGENTS.md`.
Future agents can follow that file without loading Biofolder. Updating the
skill leaves existing projects unchanged until you request an upgrade.

Each task gets a shared README and an `agent/` workspace. Users can add
`manual/` alongside it when needed.

[Choose an environment](biofolder/references/pixi-environment.md) for the
project or individual tools. Pixi is the default for Python, R and JupyterLab.
For containers on shared servers, prefer Singularity or Apptainer and
[pull Docker images into reusable SIF files](biofolder/references/pixi-environment.md#containers).
The [project commands](biofolder/references/scaffold-commands.md)
work through Pixi or directly with Python.

```bash
pixi run --locked add-module transcriptomics
pixi run --locked add-task transcriptomics differential-expression
cd modules/transcriptomics
pixi run --locked add-task enrichment
```

Modules are unnumbered. Tasks receive the next number within their module.

For projects that need API tokens, enable the optional [secret commands](biofolder/references/access.md).
Users enter tokens privately with `set-secret`. Agents use `with-secret` to
pass a token to the configured program without copying its value into chat.
[HPC jobs without a keyring](biofolder/references/access.md#hpc-without-a-keyring)
can unlock the token interactively or through a site-provided passphrase file.

To [reserve a new analysis run](biofolder/references/scaffold-commands.md#reserve-an-analysis-run)
for an existing task, run this from the project root.

```bash
pixi run --locked add-run transcriptomics 01-differential-expression
```

Each call reserves folders for figures, tables, logs and a run report without
executing an analysis. The task's `agent/docs/methods.md` records procedures
and links to `agent/docs/runs/run-NNN/report.md` for each attempt's results,
interpretation and caveats. Major decisions require human approval before implementation.

Upload manual results with the [result sync command](biofolder/references/sync-results.md):

```bash
# Preview all modules, using a remote already configured in rclone.
pixi run --locked sync-results --remote my-box --destination Project_Results

# Upload when ready; optionally select one module with --module.
pixi run --locked sync-results --remote my-box --destination Project_Results --upload
```

The command copies `manual/results/`, `manual/figures/`, and `manual/tables/`,
preserving paths from `modules/` onward. Agent outputs are excluded, and files
already on the cloud drive are never deleted. Any configured rclone remote can
be used, including Box, OneDrive, and Google Drive.

## Read the plan, draw a diagram or update the wiki

Install these skills independently as needed. [Research Flow](research-flow/SKILL.md)
reads existing plans. [Research Diagrams](research-diagrams/SKILL.md) draws
custom figures. The [Project Wiki toolkit](project-wiki/references/toolkit.md)
uses an existing plan to check and render its bundled report.

```text
Use research-flow to explain which tasks the multimodal integration depends on.
Read docs/workflow.yaml.

Use research-diagrams to draw the integration dependencies as a standalone SVG.

Use project-wiki to check whether the results report is current without editing it.
```

For the visual editor, see the [Research Flow installation guide](https://github.com/SpicyChicken6/research-flow/blob/main/docs/install.md)
and [releases](https://github.com/SpicyChicken6/research-flow/releases).

New wikis render to `docs/wiki/report.html`. Existing wikis in `docs/report/`
stay in place. Use `pixi run wiki-check` and `pixi run wiki-render` as before.
The final **Software and environments** section lists tool versions, runtime
details and reference resources for the runs behind the findings. Publishing
requires a separate request.

## Start a development project

```text
Use devfolder to start a sample-sheet validation app with a web UI and
Python backend. Use Pixi, keep frontend and backend separate, and record
components and development tasks in docs/workflow.yaml with its HTML preview.
Start with a small working version.
```

Devfolder includes [project instructions](devfolder/assets/AGENTS.md), a
[README template](devfolder/assets/README.md), an
[example layout](devfolder/assets/project-layout.md), and a
[workflow template](devfolder/assets/workflow.yaml). For web projects, the
[design template](devfolder/assets/DESIGN.md) records the theme and links to
a visual preview. Design resources and moon task tooling are optional.

For existing Git projects, Devfolder can also
[export a review branch without selected development files](devfolder/references/review-branches.md)
or [set up cleanup for finished agent worktrees](devfolder/references/worktree-cleanup.md).

## Analysis examples

- [Consensus search and setup](consensus-mcp/examples/example_prompt.md)
- [Semantic Scholar literature search](semantic-scholar-literature-search/examples/example_prompt.md)
- [Pathway over-representation analysis](omics/over-representation-analysis/examples/example_prompt.md)

## Consult Plotbook

```text
Use plotbook-reference to find heatmap examples for these expression data.
Inspect the previews, reuse guidance and relevant R code, then adapt the
design to my data.
```

The [Plotbook MCP server](plotbook-reference/references/mcp.md) runs locally
with Node.js 22.12+, npm and the GitHub CLI. With access to private Plotbook,
agents can search its catalog and fetch selected previews, code, example files
and reuse guidance. The server caches files locally. The public skill contains
only the tools, instructions and shared editor code.

Use `--write` for reviewed local changes or `--library` to work directly
with an existing local collection. The [Git helper](plotbook-reference/references/git-fallback.md)
is an optional read-only fallback for users who want a full checkout.
