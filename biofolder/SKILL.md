---
name: biofolder
description: Organize bioinformatics projects into modules and tasks, set up reproducible environments, and document methods, workflows, and results.
---

# Biofolder

Organize work under `modules/<module>/tasks/<NN-task>/`. Each new task gets
a shared `README.md` and one workspace, `agent/`. Users can add `manual/`
alongside it when needed.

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
   while the rest of the project stays on Pixi. Use `config/environment.yaml`
   only for runtime settings that existing configuration doesn't cover.
4. Install the [project commands](references/scaffold-commands.md). Create an
   unnumbered module per modality or major component, including integration
   when needed. Give tasks stable, zero-padded numbers. Preserve existing
   names and reference datasets in place.
5. Check the layout, links, runtime and packages. Review Git exclusions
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
- Keep group colors and reference figures by plot type in `config/plotting.yaml`.
  Adapt the [plotting example](assets/plotting.yaml) when the project has
  preferences to record. Reuse existing choices across tasks.
- In task READMEs, explain the purpose under **Description**, list steps under
  **Plan** and describe expected deliverables under **Output**. Link accepted
  artifacts there.
- Before resuming work or starting a dependent task, read any human
  [review](assets/task-review.md) in `agent/docs/review.md`. Leave reviews
  to the user unless asked to edit them. Reference upstream artifacts with
  their provenance.
- Give every task its own [methods record](assets/task-methods.md) in
  `agent/docs/methods.md` and link it from **Plan**. Add a missing record
  or link when working on an existing task. Distinguish planned work,
  upstream processing and executed steps. Follow the
  [analysis rules](assets/AGENTS.md#analysis-and-execution) for standard
  workflows, diagnostics and justified deviations.
- Keep routine rationale in the methods record. Create `agent/docs/decisions.md`
  only for choices that materially affect the task. Record the choice,
  alternatives, rationale and trade-offs.
- When multiple tasks share a procedure or decision, document it once in
  `modules/<module>/docs/methods.md` or `modules/<module>/docs/decisions.md`.
  Create only the file needed and link it from the affected tasks.
- Each task can have multiple [analysis runs](references/project-layout.md#analysis-runs).
  Keep outputs separate by run ID. Append dated summaries, checks, caveats
  and follow-ups to the task's methods record, including partial and failed
  attempts. Preserve earlier entries and link the record in the response.
- For requested moves, check affected consumers, update references and verify
  them. Document the original path, reason and replacement for archived work.
  Follow the [Git rules](assets/AGENTS.md#git) for session checkpoints.

## Sync results

For [result sync](references/sync-results.md), preview existing manual outputs
using a configured rclone remote. Upload only on request. Never substitute
agent outputs when a task has no manual results.

## Related skills

Use the installed skill when available. Otherwise follow its linked instructions.

- [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  creates custom workflow charts and methods diagrams.
- [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
  checks or updates Quarto reports on request. Checks are read-only. Render
  updates locally without rerunning analyses or publishing.
