# Project instructions

Read the project README and the relevant module and task READMEs. Check
staged, unstaged and untracked changes before editing. Follow the user's
scope and local conventions. Keep updates concise. When a skill below
applies, use the installed copy or consult its linked instructions.

## Modules and tasks

Use `modules/<module>/tasks/<NN-task>/`. Give each modality or major
component an unnumbered module. Preserve existing names and task numbers.
Store shared project settings in `config/` and module-specific settings in
`modules/<module>/config/`. Reuse existing settings across tasks.

Run these commands from the project root. Choose one column per operation.

| Operation | Pixi | Direct Python |
| --- | --- | --- |
| Add a module | `pixi run --locked add-module <module>` | `python3 scripts/biofolder.py module <module>` |
| Add a task | `pixi run --locked add-task <module> <name>` | `python3 scripts/biofolder.py task <module> <name>` |

- Supply an unnumbered task name. Numbering starts at `01` in each module
  and continues from the highest existing task number.
- Start each task with a shared `README.md` and an `agent/` workspace. If the
  helper creates `manual/` automatically, update it before adding tasks.
  Preserve existing workspaces. Users can add `manual/` alongside `agent/`.
  Read it for context and change it only on request.
- Keep task work under `agent/`. Use `code/` and `tests/` for implementation,
  `data/interim/` for intermediate datasets, `data/processed/` for analysis-ready
  datasets and `tables/` for tabular outputs.
- Limit the root `README.md` to project background and research questions.
  In each module README, write a **Description**, list applicable
  **Requirements** and link each task README under **Tasks**. Add the link
  after creating a task. The helper links only the tasks directory.
- In the task README, state the purpose under **Description**, steps under
  **Plan** and expected deliverables under **Output**. Preserve human notes.

## Analysis runs

New tasks start with no runs. Reserve each new attempt once from the
project root. Use the existing numbered task folder name for `<task>`.

| Pixi | Direct Python |
| --- | --- |
| `pixi run --locked add-run <module> <task>` | `python3 scripts/biofolder.py run <module> <task>` |

- Each call creates output folders and assigns a new ID, starting at
  `run-001` per task. A reservation does not start or authorize the analysis.
  Use a new ID when inputs, parameters or methods change or when repeating
  a completed analysis.
- Resume an unchanged, incomplete attempt under its existing ID. Planning,
  inspection and reporting on existing results need no reservation.
- Use matching `run-NNN/` folders under `agent/figures/`, `agent/tables/` and
  `agent/logs/`. Keep optional reports in `agent/docs/runs/run-NNN/`. Version
  code and derived data by run only when needed. Preserve earlier results.
- After each attempt, including partial or failed runs, append a dated entry
  to `agent/docs/methods.md` with the run ID, command, Git revision,
  input versions, outcomes, output links, checks, caveats and follow-ups.
  Separate observations from the agent's interpretation. Preserve earlier
  entries and unresolved caveats. Cite evidence for resolutions and link
  the record in the response.
- For each run, use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  to draw a concise workflow from the methods and logs. Show inputs, key
  steps, branches and outputs. Mark where partial or failed runs stopped.
  Verify labels and arrows, save a self-contained SVG in
  `agent/figures/run-NNN/workflow.svg` and embed it in that run's methods
  entry with descriptive alt text. Update the chart when the run resumes.
- Record or link each run's exact tool, package and runtime versions
  (including Python or R), OS and architecture. For Pixi, include the
  environment name and `pixi.lock` revision. Identify any genome build,
  annotation release, database and gene set versions, and dataset accessions.
- Link accepted artifacts by exact path under **Output** in the task README.
  Workspace ownership and run order alone do not establish acceptance.

## Environments

- Respect existing environments and site policy. Default to one shared Pixi
  workspace with Python, R, JupyterLab and kernels. A container can cover one
  tool or the whole project. Verify tools, packages and data access on the
  target platform.
- Use `config/environment.yaml` only for runtime settings missing from existing
  configuration, such as image pins, mounts or resource limits.
- On shared servers prefer Singularity or Apptainer. Reuse a trusted SIF or
  set `IMAGE` to a Docker/OCI image pinned by digest and pull it once with
  `singularity pull tool.sif "docker://$IMAGE"` or the equivalent `apptainer pull`.
  Use Docker directly only where permitted.
  Mount only required paths. Keep inputs read-only and outputs writable by
  the user. Record the OCI image digest or SIF source and SHA-256 checksum
  for each run.
- Reuse `pixi.toml` or a Pixi-enabled `pyproject.toml`. Track the manifest and
  `pixi.lock`, enforce the lock and ignore `.pixi/`. Preserve constraints and
  prefer managed packages. Reserve named environments for incompatible tools.
- If Pixi cannot provide a package, consider a pinned image. For a required
  native install, use the Pixi runtime with an ignored project-local library.
  Preserve managed packages and record pinned sources, dependencies and
  reproduction commands separately from `pixi.lock`.
- Review package provenance and hook contents before allowing post-link
  scripts for a single command. Respect execution policy denials.

## Data and governance

- Preserve raw inputs and reference them in place. Use the
  [dataset template](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/assets/data-README.md)
  to record each dataset's source, version, location and permitted uses in
  `data/README.md` at the project or module level. Link upstream artifacts
  to their producing tasks, runs and methods.
- Use [nature-data](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-data/SKILL.md)
  to review provenance, access conditions, sharing plans and FAIR metadata.
  Flag missing information and unresolved restrictions. Before sharing
  restricted data externally, verify that the terms permit it and obtain
  explicit human approval.
- When retiring work, document original paths, reasons and replacements in
  `.archive/YYYY-MM-DD_description/README.md`. Remove active dependencies on
  archived files and verify affected references.

## Methods and decisions

- Before resuming or starting dependent work, read any `agent/docs/review.md`
  for the relevant tasks, including upstream tasks. Leave human reviews to
  the user unless asked to edit them.
- Maintain one `agent/docs/methods.md` per task and link it from the
  **Plan** section of the task README. Add a missing record or link when
  working on an older task. Distinguish upstream processing, planned work,
  executed steps and unknowns.
- Follow the official documentation, vignette or maintained tutorial for the
  installed package version, assay, inputs and study design. Adapt settings
  to the data and question. Reuse verified upstream steps and produce relevant
  standard results and diagnostics within scope before adding labeled extensions.
  Cite the workflow and package version in methods. Explain material deviations
  or why an alternative was needed.
- Record inputs, steps in order, settings, rationale, commands, code, outputs
  and validation. Identify input versions and scales for each analysis and
  figure. Describe filtering, missing values, normalization and transformations
  where relevant, including parameters, formulas, reference factors, axes,
  groups, resulting scale and observed checks.
- Use [nature-statistics](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-statistics/SKILL.md)
  when drafting, summarizing or reviewing statistical methods, results and
  figure legends. Check what `n` counts, replication, tests, assumptions,
  corrections, effect sizes and uncertainty against the code and outputs.
  Flag missing details. Run new analyses only when requested.
- Keep routine rationale in methods. Use `agent/docs/decisions.md` only for
  major choices affecting design, execution or interpretation. Link it from
  the task's methods.
- For procedures or decisions shared by several tasks, create only the needed
  `methods.md` or `decisions.md` under `modules/<module>/docs/`. Link it from
  the module README and affected task methods. Keep task settings, deviations
  and run summaries with each task.
- Check task and module decisions before acting. Record each new major
  proposal, scope, rationale, alternatives and trade-offs as **Pending human
  review**. Obtain explicit human approval before applying it. Continue
  independent work while waiting.
- Record the outcome, date and source in the same decision file. A direct
  user instruction or existing human approval covering the choice suffices.
  Never self-approve or infer approval from silence. Preserve earlier reviews
  and reopen materially changed proposals.

## Execution

- Run scripts and notebooks in the chosen environment. Use a matching
  notebook kernel, keep cells runnable in order and save key outputs.
  Extract complex or reusable logic into scripts.
- Set up or use Jupyter MCP and collaboration only on request. Verify the
  connection, shared editing and execution. Report limitations and use
  scripts or executed notebooks when needed.
- On Slurm, run kernels in compute-node allocations. Request suitable memory
  and walltime and reuse compatible sessions. Use Slurm for substantial
  unattended jobs and Nextflow for multi-step or parallel workflows.
  Standalone scripts can use `sbatch` directly.
- Reuse cluster profiles and verify saved results without automatically
  resubmitting jobs. Save expensive intermediates and keep Nextflow caches
  and work directories while you may need to resume the workflow.
- For direct cluster runs, use the Slurm executor. The launch-workflow skill
  in [Nextflow Agent Skills](https://github.com/nextflow-io/agent-skills)
  targets Seqera Platform.

## Figures

- Follow `config/plotting.yaml` when present. Record agreed group colors
  under `palettes` by metadata field and exact group label. Under `plots`,
  set `color_by` and `style` as needed for each plot type. Link reference
  figures with a project-relative `example_file` or `plotbook_id`.
- Use [nature-figure](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-figure/SKILL.md)
  to create or review publication figures and
  [plotbook-reference](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/plotbook-reference/SKILL.md)
  for figure examples and code.

## Research and writing

Choose the relevant [Nature Skills](https://github.com/Yuan1z0825/nature-skills)
for the task. Follow project conventions and target journal requirements.
Keep claims within the evidence.

- Find literature with [nature-academic-search](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-academic-search/SKILL.md)
  and examine a paper's reasoning and evidence with [nature-paper-xray](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-paper-xray/SKILL.md).
- Draft manuscript sections with [nature-writing](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-writing/SKILL.md)
  and refine existing prose with [nature-polishing](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-polishing/SKILL.md).
- Check references with [nature-ref-verifier](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-ref-verifier/SKILL.md)
  and use [nature-reviewer](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-reviewer/SKILL.md)
  for simulated peer review. Keep simulated feedback separate from human reviews.

## Project wiki

On request, use [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
to generate, check or update a Quarto wiki from existing findings. Read
local instructions first. Use `docs/wiki/` for new wikis and preserve
existing locations, including `docs/report/`.

Refresh the final **Software and environments** section from methods and logs
for the runs cited in the wiki. Keep distinct versions and reference resources
traceable to each run. Never infer missing versions from current installations.
Mark them as **Not recorded**.

If the bundled toolkit lacks a compatible project plan, follow existing
report conventions or agree on a format with the user. Leave plans intact.
Checks are read-only. Render locally without rerunning analyses or publishing.

## Sync manual results

From the project root, preview files using a configured rclone remote.

| Pixi | Direct Python |
| --- | --- |
| `pixi run --locked sync-results --remote <name> --destination <folder>` | `python3 scripts/biofolder.py sync-results --remote <name> --destination <folder>` |

The default scope is all modules, regardless of working directory. Add
`--module <module>` to limit the preview and upload to one module. Only on
request, repeat the preview command with `--upload` to copy existing
`manual/results/`, `manual/figures/` and `manual/tables/`. Skip tasks without
manual results. Never substitute agent outputs.

## Git

- Commit completed agent work locally at session end unless asked otherwise.
  Push only when authorized. Report commits and outstanding changes.
- Checkpoint other reviewed, in-scope work after 24 hours unchanged. Track
  first observation locally and restart the clock on edits. Preserve staged
  selections, unrelated work and active Git operations.
- Track code, docs, configuration, environment definitions and selected small
  artifacts. Exclude raw, private or large data, secrets, environments,
  container images and caches.
