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
| Reserve a run | `pixi run --locked add-run <module> <task>` | `python3 scripts/biofolder.py run <module> <task>` |
| Preview manual results | `pixi run --locked sync-results --remote <name> --destination <folder>` | `python3 scripts/biofolder.py sync-results --remote <name> --destination <folder>` |

- Supply an unnumbered name for a new task. The helper assigns the next
  number, starting at `01` and skipping past gaps. Use the existing folder
  name, including its number, to reserve a run.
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
  Link accepted artifacts by exact path under **Output**. Workspace ownership
  and run order alone do not establish acceptance.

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
- Maintain one `agent/docs/methods.md` per task and link it from **Plan**.
  Add a missing record or link when working on an older task. Distinguish
  upstream processing, planned work, executed steps and unknowns.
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

## Analysis runs

- New tasks start with no runs. Reserve a run once per new attempt, including
  changed inputs, parameters or methods and repeats of completed analyses.
  Each call allocates a new task-specific ID starting at `run-001`. A
  reservation creates folders only and grants no approval.
- Resume an unchanged, incomplete attempt under its existing ID. Planning,
  inspection and reporting on existing results need no reservation.
- Use the ID printed under `agent/docs/runs/run-NNN/` for optional reports
  and matching `run-NNN/` folders in `agent/figures/`, `agent/tables/` and
  `agent/logs/`. Version code and derived data by run only when needed.
  Preserve earlier results.
- After each attempt, including partial or failed runs, append a dated entry
  to the task's methods with the ID, command, revision, environment and input
  versions, outcomes, output links, checks, caveats and follow-ups. Keep
  earlier entries and unresolved caveats. Cite evidence for resolutions and
  link the record in the response.

## Analysis and execution

- Follow the official documentation, vignette or maintained tutorial for the
  installed package version, assay, inputs and study design. Adapt settings
  to the data and question. Reuse verified upstream steps and produce relevant
  standard results and diagnostics within scope before adding labeled extensions.
  Cite the workflow and package version in methods. Explain material deviations
  or why an alternative was needed.
- Run scripts and notebooks in the chosen environment with a matching kernel.
  Keep cells runnable in order, save key outputs and extract complex or
  reusable logic into scripts.
- Set up or use Jupyter MCP and collaboration only on request. Verify the
  connection, shared editing and execution. Report limitations and use
  scripts or executed notebooks when needed.
- On Slurm, run kernels in compute-node allocations. Request suitable memory
  and walltime and reuse compatible sessions. Use Slurm for substantial
  unattended jobs and Nextflow for multi-step or parallel workflows.
  Standalone scripts can use `sbatch` directly.
- Reuse cluster profiles, record run details and verify saved results without
  automatically resubmitting jobs. Save expensive intermediates and preserve
  Nextflow caches and work directories while resume is needed.
- For direct cluster runs, use the Slurm executor. The launch-workflow skill
  in [Nextflow Agent Skills](https://github.com/nextflow-io/agent-skills)
  targets Seqera Platform.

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
  the user. Record the image source, SIF SHA-256 when applicable, runtime
  version and command for each run.
- Reuse `pixi.toml` or a Pixi-enabled `pyproject.toml`. Track the manifest and
  `pixi.lock`, enforce the lock and ignore `.pixi/`. Preserve constraints and
  prefer managed packages. Reserve named environments for incompatible tools.
- If Pixi cannot provide a package, consider a pinned image. For a required
  native install, use the Pixi runtime with an ignored project-local library.
  Preserve managed packages and record pinned sources, dependencies and
  reproduction commands separately from `pixi.lock`.
- Review package provenance and hook contents before allowing post-link
  scripts for a single command. Respect execution policy denials.

## Sync manual results

Preview with a configured rclone remote. The command covers all modules
regardless of working directory. Add `--module <module>` for one module.
Only on request, repeat the preview command with `--upload` to copy existing
`manual/results/`, `manual/figures/` and `manual/tables/`. Skip tasks without
manual results. Never substitute agent outputs.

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

## Figures

- Follow `config/plotting.yaml` when present. Record agreed group colors
  under `palettes` by metadata field and exact group label. Under `plots`,
  set `color_by` and `style` as needed for each plot type. Link reference
  figures with a project-relative `example_file` or `plotbook_id`.
- Use [nature-figure](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-figure/SKILL.md)
  to create or review publication figures and
  [plotbook-reference](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/plotbook-reference/SKILL.md)
  for figure examples and code.
- Use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  for workflow charts and methods diagrams.

## Project wiki

On request, use [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
to generate, check or update a Quarto wiki from existing findings. Read
local report instructions first. Use `docs/report/` for a new wiki.

If the bundled toolkit lacks a compatible project plan, follow existing
report conventions or agree on a format with the user. Leave plans intact.
Checks are read-only. Render locally without rerunning analyses or publishing.

## Git

- Use Git throughout the project. Checkpoint reviewed, in-scope changes
  observed unchanged for at least 24 hours. If age is unknown, keep a local
  first-observation record and update it when content changes. Reuse existing
  records. File timestamps and the latest commit alone cannot establish age.
- Commit coherent completed agent work at session end without waiting a day.
  These local commits are authorized unless the user requests otherwise.
- Preserve unrelated human changes and staged selections. Defer checkpoints
  that would disturb them or interfere with ongoing Git operations. A
  checkpoint preserves work without certifying results. Push only when
  authorized.
- Track source, docs, configuration, environment definitions and selected
  small artifacts. Exclude raw, private or large datasets, credentials,
  environments, container images and caches according to project policy.
  Report commits and anything left uncommitted.
