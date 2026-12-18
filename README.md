# bioinfo-skills

Portable skills for bioinformatics and research, usable by Codex and Claude Code.

| Skill | Purpose |
| --- | --- |
| [biofolder](biofolder/SKILL.md) | Organize modality modules and agent/manual task workspaces; initialize Pixi and Git, curate Quarto project wikis, and upload manual results. |
| [devfolder](devfolder/SKILL.md) | Start software projects with Pixi, a lightweight monorepo, UI design guidance, and a visual development plan. Set up branch-only agent files and worktree cleanup when needed. |
| [research-flow](research-flow/SKILL.md) | Read workflow YAML as context for requested work, without automatically executing or changing the plan. |
| [cellxgene-browser](cellxgene-browser/SKILL.md) | Set up and launch CELLxGENE Annotate for single-cell H5AD data, locally or over SSH. |
| [consensus-mcp](consensus-mcp/SKILL.md) | Search academic literature and retrieve full-text excerpts through Consensus MCP or its API. |
| [semantic-scholar-literature-search](semantic-scholar-literature-search/SKILL.md) | Search the Semantic Scholar API, enrich records, and export literature tables. |
| [over-representation-analysis](over-representation-analysis/SKILL.md) | Run unranked-gene pathway ORA with GSEApy and MSigDB, including paired plots. |
| [plotbook-reference](plotbook-reference/SKILL.md) | Download/update the private Plotbook collection and inspect figure images, code, and provenance as references. |

## Start a project

```text
Use biofolder to initialize this project for bulk RNA-seq, proteomics, and
clinical metadata. Our goal is to identify disease-associated pathways.
Inspect existing files, ask for missing information, and use the default
Pixi environment. Reference datasets in place; do not run analyses yet.
```

Biofolder includes a [project README template](biofolder/assets/project-README.md)
for project background and research questions, a
[full example tree](biofolder/references/project-layout.md),
[project instruction template](biofolder/assets/AGENTS.md), and
[starter environment](biofolder/references/pixi-environment.md) with Python, R,
and Research Flow. The project plan lives at `docs/workflow.yaml`.

Initialization also installs [module/task commands](biofolder/references/scaffold-commands.md):

```bash
pixi run add-module transcriptomics
pixi run add-task transcriptomics differential-expression
cd modules/transcriptomics
pixi run add-task enrichment
```

Modules are unnumbered; tasks receive the next number within their module.

For an optional [Quarto project wiki](biofolder/references/project-wiki.md), ask
Biofolder to “create the project wiki” or “update the wiki.” A single offline
HTML report combines findings, figures, interactive tables and a numbered left
contents panel with task statuses. Run `pixi run wiki-check` after setup to see
what changed. Rendering and publishing are separate.

Upload manual results with the [result sync command](biofolder/references/sync-results.md):

```bash
# Preview all modules, using a remote already configured in rclone.
pixi run sync-results --remote my-box --destination Project_Results

# Upload when ready; optionally select one module with --module.
pixi run sync-results --remote my-box --destination Project_Results --upload
```

The command copies `manual/results/`, `manual/figures/`, and `manual/tables/`,
preserving paths from `modules/` onward. Agent outputs are excluded, and files
already on the cloud drive are never deleted. Any configured rclone remote can
be used, including Box, OneDrive, and Google Drive.

To read that plan:

```text
Use research-flow to explain which tasks the multimodal integration depends on.
Read docs/workflow.yaml.
```

For the visual editor, see the [Research Flow installation guide](https://github.com/SpicyChicken6/research-flow/blob/main/docs/install.md)
and [releases](https://github.com/SpicyChicken6/research-flow/releases).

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
- [Pathway over-representation analysis](over-representation-analysis/examples/example_prompt.md)

## Consult Plotbook

```text
Use plotbook-reference to find heatmap examples for these expression data.
Inspect the images and relevant code, then adapt the design to my data.
Tell me where Plotbook is downloaded on first use.
```

The skill requires Python 3.10+, Git, and GitHub access to the private
[Plotbook repository](https://github.com/SpicyChicken6/plotbook). It clones on first
use and checks for updates on every invocation, preserving local changes.
The shared checkout defaults to `~/.local/share/plotbook`
(`$XDG_DATA_HOME/plotbook` when configured); set `PLOTBOOK_ROOT` to use another
location. The skill reports the absolute path on first download. Plotbook does
not need to be running, and its private figures are not bundled in this repository.
