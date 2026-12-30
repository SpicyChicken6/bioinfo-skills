---
name: biofolder
description: Initialize, maintain or reorganize bioinformatics projects. Use for module and task folders, methods records, Git setup, Pixi or container environments, workflow plans and previews, and syncing manual results.
---

# Biofolder

Organize work under `modules/<module>/tasks/<NN-task>/`. Each new task gets
a shared `README.md` and one workspace, `agent/`. Users can add `manual/`
alongside it when needed. Create or edit `manual/` only on explicit request
and preserve existing human work.

Follow the [project rules](assets/AGENTS.md) and adapt the
[example layout](references/project-layout.md) to the user's conventions.

## Update source

The update source is [the Biofolder directory on GitHub](https://github.com/SpicyChicken6/bioinfo-skills/tree/main/biofolder).

## Initialize a project

1. Inspect existing instructions, files, Git changes and environments. Ask only
   for missing essentials such as goals, modalities, data locations, sample
   identifiers, initial tasks and compute constraints.
2. Reuse the covering Git repository or initialize one at the project root.
   Adapt the [root README](assets/project-README.md) for background and research
   questions only. Merge the project rules into `AGENTS.md`, preserving local
   instructions.
3. Choose and verify the [environment](references/pixi-environment.md). Reuse
   existing setups. Default to Pixi for shared Python, R and notebook tools.
   Prefer a pinned Docker or Singularity/Apptainer image when it simplifies a
   toolchain or fits the compute platform. A single task can use an image
   while the rest of the project stays on Pixi.
4. Install the [project commands](references/scaffold-commands.md). Create an
   unnumbered module per modality or major component, including integration
   when needed. Give tasks stable, zero-padded numbers. Preserve existing
   names and reference datasets in place.
5. Draft the initial [workflow plan](references/workflow-yaml.md) and generate
   its preview as described below. Offer a project wiki.
6. Check the layout, links, runtime, packages and preview. Review Git exclusions
   and commit the scaffold and environment definitions separately from unrelated
   work. Report incomplete setup and outstanding decisions.

Keep analysis, Jupyter MCP setup, cloud credentials, uploads and publication
separate from initialization unless requested.

## Maintain modules and tasks

- Add modules and tasks with the [project commands](references/scaffold-commands.md).
  Check for older helpers that still create `manual/`. Preserve customizations,
  existing tasks and numbering.
- In module READMEs, describe the module, list applicable **Requirements** and
  link task READMEs under **Tasks**. Define shared conventions once in project
  configuration. Document module inputs in `data/README.md`.
- In task READMEs, explain the purpose under **Description**, list steps under
  **Plan** and describe expected deliverables under **Output**. Link accepted
  artifacts there.
- Before resuming work or starting a dependent task, read any human
  [review](assets/task-review.md) in `agent/docs/review.md`. Leave reviews
  to the user unless asked to edit them. Reference upstream artifacts with
  their provenance.
- Keep [methods](assets/task-methods.md) in `agent/docs/methods.md` and link
  them from **Plan**. Add any missing file or link when working on a task.
  Distinguish planned work, upstream processing and executed steps. Follow the
  [analysis rules](assets/AGENTS.md#analysis-and-execution) for standard
  workflows, diagnostics and justified deviations.
- After each run, including partial or failed runs, append a dated summary,
  checks, caveats and follow-ups to the methods record. Preserve earlier entries
  and link the record in the response.
- For requested moves, check affected consumers, update references and verify
  them. Document the original path, reason and replacement for archived work.
  Follow the [Git rules](assets/AGENTS.md#git) for session checkpoints.

## Workflow and results

Keep task status and dependencies in `docs/workflow.yaml`. Edit an existing
plan only when requested. After creating or changing the plan,
[regenerate and verify the preview](references/workflow-yaml.md#regenerate-the-preview)
and link `docs/workflow-preview.html` in the response. If generation fails,
report the failure and flag any previous preview as stale.

For [result sync](references/sync-results.md), preview existing manual outputs
using a configured rclone remote. Upload only on request. Never substitute
agent outputs when a task has no manual results.

## Related skills

Use the installed skill when available. Otherwise follow its linked instructions.

- [research-flow](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-flow/SKILL.md)
  interprets recorded status, dependencies and artifacts.
- [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  creates custom workflow charts and methods diagrams.
- [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
  checks or updates Quarto reports on request. Checks are read-only. Render
  updates locally without rerunning analyses or publishing.
