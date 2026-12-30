# Project instructions

Before starting work, read the project README and the relevant module and task
READMEs. Follow the user's scope and existing project conventions.

## Communication and documentation

- Keep responses and overviews concise. Raise decisions when user input is
  needed or the choice materially changes the analysis.
- Limit the root `README.md` to project background and research questions.
- Module READMEs use **Description**, optional **Requirements** and **Tasks**
  with links to task READMEs. Link shared configuration where it applies.
- Task READMEs use **Description**, **Plan** and **Output**. State the purpose,
  main steps and expected deliverables. Link accepted artifacts and preserve
  human notes. Workspace ownership does not establish validation.

## Methods and decisions

- Maintain `agent/docs/methods.md` for each task. Create it if missing when
  working on a task and link it from **Plan**. Record inputs, upstream processing,
  ordered steps, methods, commands and validation. Link code and outputs.
  For each analysis and figure, identify the input version and scale. Record
  filtering, missing-value handling, normalization and transformations as
  applicable, including parameters, formulas, reference factors, axes, groups,
  resulting scale and observed checks. Mark unknown and planned steps explicitly.
- Keep routine explanations in the methods record. Create a task's
  `agent/docs/decisions.md` only for major choices that affect its design,
  execution or interpretation. Link decisions from the relevant methods.
- Create `modules/<module>/docs/` only for material shared by multiple tasks.
  Use `methods.md` for common procedures and `decisions.md` for shared choices.
  Create each file only when needed and link it from the module README and
  affected task methods. Keep task-specific settings, deviations and run
  summaries in each task's own methods record.
- Review the task and module decision records before dependent work. For
  each major decision, record the proposal, rationale, alternatives and
  trade-offs as **Pending human review**. Ask for explicit human approval
  before applying it. Continue work that does not depend on the decision.
- Record the human response, date and source in `decisions.md`. An explicit
  user instruction or existing human approval covering the same choice is
  sufficient. Never self-approve or infer approval from silence. Reopen
  materially changed proposals for review.

## Analysis runs

- Before each new analysis attempt on an existing task, reserve a run with
  `pixi run --locked add-run <module> <task>` or
  `python3 scripts/biofolder.py run <module> <task>` from the project root.
  The command reserves output directories. A run ID does not imply approval.
- Use a new ID when inputs, parameters or methods change or when rerunning
  a completed analysis. Resume an unchanged, incomplete attempt under its
  existing ID. Planning, inspection and report edits using existing results
  need no reservation.
- Use the assigned `run-NNN` under `agent/figures/`, `agent/tables/`,
  `agent/logs/` and `agent/docs/runs/` for optional reports. Keep earlier
  results intact. Link accepted files in **Output** by their exact run paths.
- Update methods when inputs or procedures change. Before responding after
  each run, even a partial or failed one, append a dated summary with run ID,
  command, revision, environment and input versions, outcomes, output links,
  checks, caveats and follow-ups. Preserve earlier entries and unresolved
  caveats. Cite evidence for resolutions and link the record in the response.

## Diagrams and project wiki

Load the relevant installed skill or follow its linked instructions.

- Use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  for workflow charts and methods diagrams in docs, figures and reports.
- Use [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
  to create, check or update the Quarto report in `docs/report/` on request.
  Read existing report instructions first. Checks are read-only. Updates
  render locally without rerunning analyses or publishing.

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
- Follow `config/plotting.yaml` when present.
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
- Use `config/environment.yaml` only for runtime settings missing from existing
  configuration, such as a container image pin, mounts or resource limits.
- For containers, pin an OCI image by digest or record the SIF source and
  checksum. Record the exact launch command and image in the task's run summary.
  Keep inputs read-only and outputs writable by the user. Verify the tool and
  paths on the target platform. Exclude images, caches and credentials from Git.
- For Pixi, reuse `pixi.toml` or a Pixi-enabled `pyproject.toml`. Track the
  manifest and `pixi.lock`, run with the lock enforced and ignore `.pixi/`.
  Preserve constraints and prefer managed dependencies. Reserve named
  environments for incompatible tools. Review package provenance and hook
  contents before allowing post-link scripts for a single command. Respect
  execution policy denials. Follow the
  [environment guide](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/references/pixi-environment.md)
  for package fallbacks.
- Verify packages and required data in their selected runtimes.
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
