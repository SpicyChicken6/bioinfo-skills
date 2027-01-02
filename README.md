# bioinfo-skills

Portable skills for bioinformatics and research, usable by Codex and Claude Code.

| Skill | Purpose |
| --- | --- |
| [biofolder](biofolder/SKILL.md) | Organize modules and tasks, set up reproducible environments, document settings and workflows, and generate a project wiki with [project-wiki](project-wiki/SKILL.md). |
| [research-diagrams](research-diagrams/SKILL.md) | Draw project dependency graphs, methods flowcharts and data flow maps for reports, papers and slides. |
| [project-wiki](project-wiki/SKILL.md) | Create and update offline Quarto research reports or check which findings need review. |
| [devfolder](devfolder/SKILL.md) | Set up and maintain software projects with Pixi and a visual plan. Design and review web UI with [Emil’s skills, Plotbook, principles and component libraries](devfolder/assets/design-resources.md). Manage branch-only agent files and worktree cleanup. |
| [research-flow](research-flow/SKILL.md) | Read workflow YAML as context for requested work, without automatically executing or changing the plan. |
| [plotbook-reference](plotbook-reference/SKILL.md) | Find and adapt scientific figures through Plotbook MCP, or add and edit library entries on request. |

## Literature

Install each skill from its own directory under [`literature/`](literature/).

| Skill | Purpose |
| --- | --- |
| [consensus-mcp](literature/consensus-mcp/SKILL.md) | Search academic literature and retrieve full-text excerpts through Consensus MCP or its API. |
| [semantic-scholar-literature-search](literature/semantic-scholar-literature-search/SKILL.md) | Search the Semantic Scholar API, enrich records, and export literature tables. |

## Omics

Install each skill from its own directory under [`omics/`](omics/), such as
`omics/cellxgene-browser/`.

| Skill | Purpose |
| --- | --- |
| [cellxgene-browser](omics/cellxgene-browser/SKILL.md) | Set up and launch CELLxGENE Annotate for single-cell H5AD data, locally or over SSH. |
| [over-representation-analysis](omics/over-representation-analysis/SKILL.md) | Run unranked-gene pathway ORA with GSEApy and MSigDB, including paired plots. |
