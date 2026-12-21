# Project instructions

Read the project README, `docs/workflow.yaml`, and relevant module/task READMEs
before work. Follow the user's scope and existing project conventions.

## Communication and documentation

- Default to concise, clear responses and documentation.
- Keep root `README.md` limited to project background and research questions.
  Track tasks and dependencies in `docs/workflow.yaml`, with details in
  module/task READMEs.
- Module READMEs use **Description**, optional **Requirements**, and **Tasks** links.
  Reference shared configuration for conventions such as sample-group colors.
- Task READMEs use **Description**, **Plan**, and **Output**: briefly state
  what the task does and why, its main steps, and expected deliverables.
- Create and maintain `agent/docs/methods.md` in each task; add it if missing when
  working on an existing task and link it from the task README's **Plan** section.
  Document actual inputs, data processing in execution order, analysis methods,
  reproduction commands, and validation, with links to code and outputs. Identify
  upstream preprocessing and incoming data scale. For normalization and
  transformations, record exact methods, parameters/formulas, reference or
  scaling factors, applicable axes/groups, and resulting scale. Include filtering,
  missing-value handling, and other processing when used, plus observed checks.
  Identify the data version used by each analysis and figure. Mark unknowns and
  unexecuted steps explicitly; update this record when methods or inputs change.
  After each agent run on a task, including partial or failed runs, append a dated
  summary with run ID, command, code revision, environment and input versions,
  outcomes, output links, checks, caveats, and follow-ups before the final
  response. Preserve earlier entries and unresolved caveats, record evidence for
  resolutions, and link the record in the response.
- Include decision points only when user input is needed or the choice
  materially changes the analysis. Use sensible defaults for routine choices.
- Keep implementation details, alternative approaches, and troubleshooting
  out of the overview unless needed to understand the work. Expand when asked.

## Project wiki (when enabled)

- Update the Quarto report in `docs/report/` only on request. Read its README
  first. Check for changes and inspect any deployment hooks before rendering.
- Use the project's local-only render command. Keep the workflow and methods
  records authoritative. Show accepted evidence beside findings, linking each
  to its task, run and data version. Update the overview, map sections to task
  IDs for the left contents panel, and record dated changes and open caveats.
- Never rerun analyses, edit generated HTML, or publish during a wiki update.
  Verify figures, tables and references, then link the validated HTML. Report
  failures and identify any previous render as stale.

## Structure and ownership

- Use `modules/<module>/tasks/<NN-task>/`: unnumbered modules and stable task
  numbers. Preserve existing names. Each task has a shared `README.md` plus
  `agent/` and `manual/` workspaces.
- Use `pixi run add-module <module>` and `pixi run add-task <module> <task>`.
- Put agent work in `agent/`, using `code/`, `tests/`, `data/interim/`,
  `data/processed/`, `figures/`, `tables/`, `docs/`, and `logs/` as needed.
  Read human work for context; change `manual/` only when explicitly requested.
- Human reviews and next-task guidance live in each task's `agent/docs/review.md`.
  Read relevant reviews, when present, before continuing work or starting a
  dependent task. These files are human-written; preserve them unless asked to
  edit. Agents do not need to create or update reviews.
- Keep the task README's **Output** section current with links to accepted artifacts;
  preserve human notes. Keep the methods record in `agent/docs/methods.md`, with
  supporting evidence in workspace notebooks or reports. Ownership does not imply validation.
- Keep data at its shared scope: project data across modules, module data across
  tasks, and task derivatives in their producing workspace. Reference one
  authoritative copy and preserve raw inputs unchanged.
- Use `interim/` for intermediate datasets, `processed/` for analysis-ready data,
  and `tables/` for findings. Archive retired work under root `.archive/` with
  provenance; active work must not depend on archived files.
- For requested uploads, use `pixi run sync-results --remote <name> --destination <folder>`
  (preview; add `--upload` to copy). Only manual `results/`, `figures/`, and `tables/`
  are included; use `--help` for options.

## Analysis and execution

- For packages with an established workflow, consult the official documentation,
  vignette, or maintained tutorial applicable to the installed package version,
  assay, inputs, and study design before implementing the analysis. Follow its
  core steps and produce the relevant standard results and recommended
  diagnostics within the requested scope; reuse verified upstream steps.
- Adapt settings to the data and question rather than copying tutorial defaults
  blindly. Record the workflow source, package version, and material deviations
  with their rationale in `agent/docs/methods.md`. If the official workflow is
  unsuitable or unavailable, explain the limitation and justify the alternative.
- Add extra tests, sensitivity analyses, and custom summaries after establishing
  the standard results, and label them as extensions. Do not silently replace the
  established workflow or omit relevant diagnostics in favor of a custom analysis.
- Optionally use [plotbook-reference](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/plotbook-reference/SKILL.md)
  for figure examples and plotting code when helpful. Continue without Plotbook
  when you judge another approach better suited to the task, while following the
  project's plotting conventions.
- Use scripts or notebooks in `agent/code/` for analysis and figures.
  Agents may run scripts directly through the project Pixi environment.
  For notebooks, use the project Pixi kernel, keep cells focused and runnable
  in order, and save key outputs.
- Use the configured Jupyter MCP connection only when instructed by the user.
  If a requested connection is unavailable, report the limitation and use
  scripts or executed notebooks as appropriate.
- On Slurm clusters, run notebook kernels in compute-node allocations.
  Request suitable memory and walltime; reuse suitable existing sessions.
- Extract reusable or complex logic into scripts. When using notebooks, keep
  their parameters, steps, and results understandable.
- Use Slurm for substantial unattended jobs and Nextflow for multi-step
  or parallel workflows. Standalone scripts may use sbatch directly.
- Reuse cluster profiles, record run details, and verify outputs.
- Review persisted results without automatically resubmitting jobs.
  Save expensive intermediates.
- Consult [Nextflow Agent Skills](https://github.com/nextflow-io/agent-skills)
  when needed. Its launch-workflow skill targets Seqera Platform;
  use the Slurm executor for direct cluster runs.
- Preserve Nextflow caches and work directories while resume is needed.

## Pixi

- Use one project-root Pixi workspace shared by all modules and both workspaces.
  Default new projects to Python and R with the starter data-science packages;
  add analysis-specific dependencies as needed. Use named environments only
  for incompatible toolchains.
- During project setup, provision JupyterLab and kernels through Pixi.
  Set up Jupyter MCP and collaboration support only when the user requests
  MCP use or setup. Reuse compatible installations, configure the agent's
  MCP connection separately, and verify shared notebook editing and execution.
- If Research Flow is missing from the project environment, install a versioned
  wheel from its [official releases](https://github.com/SpicyChicken6/research-flow/releases)
  as a Pixi-managed PyPI dependency.
- Prefer Pixi-managed dependencies and run through its locked environment.
  Preserve constraints and diagnose failures before using a fallback. If Pixi
  cannot provide a package, use its native installer with the Pixi runtime and a
  project-local library visible to project sessions. Do not overwrite Pixi-managed
  packages or use user/system libraries. Track pinned sources, versions/checksums,
  dependencies, and reproduction commands separately from `pixi.lock`; ignore
  installed libraries and verify affected packages and required data.
- Agents may use command-scoped `--run-post-link-scripts` after reviewing package
  provenance and hook contents for appropriate setup actions. Avoid persistent
  opt-ins. If execution policy denies the action, explain it and request approval;
  do not retry the denied action through another mechanism.
- Track the manifest and generated `pixi.lock`; ignore `.pixi/`. Reuse an existing
  Pixi-enabled `pyproject.toml` instead of adding a competing `pixi.toml`.
  Report failed or incomplete environment setup.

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
- Use [Diagram Design](https://github.com/cathrynlavery/diagram-design/tree/main/skills/diagram-design)
  (`diagram-design`) by default for workflow charts in docs, methods and reports.
  Follow the [chart guide](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/references/workflow-yaml.md#workflow-charts).
  Verify prerequisite arrows against `depends_on` and analysis steps against
  recorded methods. Keep the chart separate from the generated preview.
- Reading the plan does not authorize executing tasks or editing the plan.
  Change only requested fields and preserve unrelated content and layout.
- After creating or updating the YAML, run Research Flow through the project
  Pixi environment to regenerate `docs/workflow-preview.html`, a self-contained,
  read-only viewer. Use the
  [preview recipe](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/references/workflow-yaml.md#regenerate-the-preview);
  it also supports an SVG figure when needed. Verify and link the refreshed file
  in the response. If generation fails, report it and mark any old preview stale.
  Keep YAML canonical; preview generation must not rewrite it or execute tasks.
- YAML artifact paths are relative to `docs/`; commands run from the project root.
  Preserve another path base if an existing plan explicitly declares one.
