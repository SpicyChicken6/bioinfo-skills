# Project instructions

Read the project README, `docs/workflow.yaml`, and relevant module/task READMEs
before work. Follow the user's scope and existing project conventions.

## Communication and documentation

- Keep responses and overviews concise. Raise decisions when user input is
  needed or the choice materially changes the analysis.
- Limit the root `README.md` to project background and research questions.
  Keep tasks and dependencies in `docs/workflow.yaml`.
- Module READMEs use **Description**, optional **Requirements** and **Tasks**
  with links to task READMEs. Reference shared configuration for conventions
  such as sample-group colors.
- Task READMEs use **Description**, **Plan** and **Output**. State the purpose,
  main steps and expected deliverables. Link accepted artifacts and preserve
  human notes. Workspace ownership does not establish validation.
- Maintain `agent/docs/methods.md` for each task. Create it if missing when
  working on a task and link it from **Plan**. Record inputs, upstream processing,
  ordered steps, methods, commands and validation. Link code and outputs.
  For each analysis and figure, identify the input version and scale. Record
  filtering, missing-value handling, normalization and transformations as
  applicable, including parameters, formulas, reference factors, axes, groups,
  resulting scale and observed checks. Mark unknown and planned steps explicitly.
- Update methods when inputs or procedures change. Before responding after
  each run, even a partial or failed one, append a dated summary with run ID,
  command, revision, environment and input versions, outcomes, output links,
  checks, caveats and follow-ups. Preserve earlier entries and unresolved
  caveats. Cite evidence for resolutions and link the record in the response.

## Diagrams and project wiki

Load the relevant installed skill or follow its linked instructions.

- Use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  for workflow charts and methods diagrams in docs, figures and reports.
  Keep these separate from the automatic Research Flow preview.
- Use [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
  to create, check or update the Quarto report in `docs/report/` on request.
  Read existing report instructions first. Checks are read-only. Updates
  render locally without rerunning analyses, editing the plan or publishing.

## Structure and ownership

- Use `modules/<module>/tasks/<NN-task>/` with unnumbered modules and stable
  task numbers. Preserve existing names. New tasks contain a shared `README.md`
  and only the `agent/` workspace.
- In Pixi, run `pixi run --locked add-module <module>` or `pixi run --locked add-task <module> <task>`.
  Without Pixi, run `python3 scripts/biofolder.py module <module>` or
  `python3 scripts/biofolder.py task <module> <task>` from the project root.
- Put agent work under `agent/` in `code/`, `tests/`, `data/interim/`,
  `data/processed/`, `figures/`, `tables/`, `docs/` and `logs/`.
- Users can add a sibling `manual/` for their work. Read it for context if
  present. Create or change it only on explicit request.
- Before resuming work or starting a dependent task, read any human review
  in `agent/docs/review.md`. Leave its creation and editing to the user
  unless asked.
- Keep shared data at project or module level and task derivatives in the
  producing workspace. Reference one authoritative copy. Preserve raw inputs.
  Use `interim/` for intermediate datasets, `processed/` for analysis-ready data
  and `tables/` for findings. Document provenance for retired work in root
  `.archive/` and remove active dependencies on it.
- For requested uploads, preview with `pixi run --locked sync-results` or
  `python3 scripts/biofolder.py sync-results` plus `--remote <name> --destination <folder>`.
  Add `--upload` to copy only existing `manual/results/`, `manual/figures/`
  and `manual/tables/`. Skip tasks without manual outputs.

## Analysis and execution

- Follow the official documentation, vignette or maintained tutorial for the
  installed package version, assay, inputs and study design. Adapt settings
  to the data and question. Reuse verified upstream steps and produce relevant
  standard results and diagnostics within scope before adding labeled extensions.
  In `agent/docs/methods.md`, cite the workflow and package version. Explain
  material deviations or the need for an alternative if guidance is unavailable
  or unsuitable.
- Use [plotbook-reference](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/plotbook-reference/SKILL.md)
  for figure examples and code when useful. Follow project plotting conventions.
- Keep analysis scripts and notebooks in `agent/code/`. Run them in the chosen
  environment with a matching kernel. Keep cells runnable in order, save key
  outputs and extract complex or reusable logic into scripts.
- Use Jupyter MCP only on request. If unavailable, report the limitation and
  use scripts or executed notebooks as appropriate.
- On Slurm, run kernels in compute-node allocations. Request suitable memory
  and walltime and reuse compatible sessions. Use Slurm for substantial
  unattended jobs and Nextflow for multi-step or parallel workflows.
  Standalone scripts can use `sbatch` directly.
- Reuse cluster profiles, record run details and verify saved results without
  automatically resubmitting jobs. Save expensive intermediates and preserve Nextflow caches
  and work directories while resume is needed.
- Consult [Nextflow Agent Skills](https://github.com/nextflow-io/agent-skills)
  when needed. Its launch-workflow skill targets Seqera Platform. Use the
  Slurm executor for direct cluster runs.

## Environments

- Respect existing environments and site policy. Default to one shared Pixi
  workspace with Python, R, JupyterLab and kernels. Use a pinned Docker or
  Singularity/Apptainer image when it simplifies dependencies or suits the
  platform. An image can cover one tool or the whole project.
- For containers, record the runtime, OCI digest or SIF source and checksum,
  mounts, working directory and launch command. Link the image to each run.
  Keep inputs read-only and outputs writable by the user. Verify the tool and
  paths on the target platform. Exclude images, caches and credentials from Git.
- For Pixi, reuse `pixi.toml` or a Pixi-enabled `pyproject.toml`. Track the
  manifest and `pixi.lock`, run with the lock enforced and ignore `.pixi/`.
  Preserve constraints and prefer managed dependencies. Reserve named
  environments for incompatible tools. Review package provenance and hook
  contents before allowing post-link scripts for a single command. Respect
  execution policy denials. Follow the
  [environment guide](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/references/pixi-environment.md)
  for package fallbacks and Research Flow setup.
- Verify packages, required data and Research Flow in their selected runtimes.
  Set up Jupyter MCP and collaboration only on request. Verify the connection,
  shared editing and execution. Report incomplete setup.

## Git

- Use Git throughout the project. At session start, review staged, unstaged, and
  untracked changes before editing.
- Checkpoint reviewed, in-scope changes observed unchanged for at least 24 hours.
  If age is unknown, keep a lightweight local first-observation record; update it
  when content changes. Reuse existing records rather than guessing age from file
  timestamps or the latest commit.
- Commit coherent completed agent work at session end without waiting a day.
  These local commits are authorized unless the user requests otherwise.
- Preserve unrelated human changes and staged selections. Defer checkpoints that
  would disturb them or interfere with an ongoing Git operation. A checkpoint
  preserves work; it does not certify results. Push only when authorized.
- Track source, docs, configuration, environment definitions, and selected small
  artifacts. Exclude raw/private/large datasets, secrets, environments, and caches
  according to project policy. Report commits and anything left uncommitted.

## Workflow documentation

- Keep the canonical plan in `docs/workflow.yaml` and task methods in
  `agent/docs/methods.md`. An optional `agent/docs/workflow.md` can describe
  orchestration and link to the methods record.
- Use [research-flow](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-flow/SKILL.md)
  to interpret dependencies, recorded progress and artifacts.
  Reading the plan does not authorize executing tasks or editing the plan.
  Change only requested fields and preserve unrelated content and layout.
- After creating or updating the YAML, run Research Flow in its configured
  environment to regenerate `docs/workflow-preview.html`, a self-contained,
  read-only viewer. Use the
  [preview recipe](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/references/workflow-yaml.md#regenerate-the-preview);
  it also supports an SVG figure when needed. Verify and link the refreshed file
  in the response. If generation fails, report it and mark any old preview stale.
  Keep YAML canonical. Preview generation must never rewrite it or execute tasks.
- YAML artifact paths are relative to `docs/`; commands run from the project root.
  Preserve another path base if an existing plan explicitly declares one.
