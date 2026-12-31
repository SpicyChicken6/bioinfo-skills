# Project instructions

Read relevant project, module and task READMEs. Check `git status` before editing.
Follow local conventions and the user's scope. Keep updates concise.
Use installed skills or consult the relevant `SKILL.md` in
[Bioinfo Skills](https://github.com/SpicyChicken6/bioinfo-skills)
or [Nature Skills](https://github.com/Yuan1z0825/nature-skills).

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

- Each call reserves folders only, starting at `run-001` per task. It does
  not authorize analysis. Reserve a new ID for changed inputs, parameters
  or methods, or a repeat of a completed run. Resume an unchanged, incomplete
  attempt under its ID. Skip reservations for planning, inspection and reporting.
- Use matching `run-NNN/` folders under `agent/figures/`, `agent/tables/`
  and `agent/logs/`. Preserve earlier outputs. Version code and data as needed.
- In `agent/docs/methods.md`, keep one dated entry per run ID. Record the
  command or notebook, Git revision, input versions, seeds and deviations.
  Link the report at `runs/run-NNN/report.md` using the actual ID.
- For every attempt, including partial or failed runs, write
  `agent/docs/runs/run-NNN/report.md`. Record status, results, output links
  and validation outcomes. Separate agent interpretation from observations.
  Note uncertainty, caveats and follow-ups. Append dated updates on resumption.
  Preserve history and cite evidence for resolved issues. Link both records
  in the response.
- Use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md)
  to chart each run from methods and logs. Show inputs, steps, branches,
  outputs and any stopping point. Save `workflow.svg` beside the run report.
  Verify the self-contained SVG and embed `runs/run-NNN/workflow.svg` in
  the methods entry with descriptive alt text. Refresh it on resumption.
- In methods, record or link exact tool, package and runtime versions, OS,
  architecture, Pixi environment and `pixi.lock` revision or pinned image.
  Include reference builds, releases and accessions. Flag unknown versions.
- Link accepted artifacts by exact path under **Output** in the task README.
  Workspace ownership and run order alone do not establish acceptance.

## Environments

- Respect project constraints and site policies. Verify tools, packages and
  data access on the target system. Use `config/environment.yaml` only for
  runtime settings missing elsewhere, such as image pins, mounts or resources.
- Keep only references in `config/access.yaml`. Prefer existing logins.
  The user saves or replaces tokens privately with `pixi run --locked set-secret <service>`.
  Services default to project scope. For `scope: user`, including the starter
  `cloudflare` entry, the user runs `pixi run --locked allow-secret <service>`
  in each additional trusted project. Replacing a shared token resets its approvals.
  On HPC without a keyring, add `--backend passphrase` when saving. Batch jobs
  use `BIOFOLDER_PASSPHRASE_FILE` for the private, site-provided file path.
- For authorized requests, check `api_base` and use
  `pixi run --locked api-request <service> GET /path`. For trusted scripts,
  check the command, script and `token_env` before running
  `pixi run --locked with-secret <service> -- python scripts/example.py`.
  Leave grants and token entry to the user. Never request or print secrets.
  Keep them out of chat, arguments, project files, logs and reports.
- Default to shared Pixi with Python, R, JupyterLab and kernels. Reuse
  `pixi.toml` or `pyproject.toml`. Track the manifest and `pixi.lock`, enforce
  the lock and ignore `.pixi/`. Isolate incompatible dependencies.
- Containers can cover one tool or the whole project. Prefer Singularity
  or Apptainer on servers. Reuse trusted SIFs or set `IMAGE` to a digest-pinned
  OCI image and run `singularity pull tool.sif "docker://$IMAGE"` or equivalent
  `apptainer pull`. Use Docker directly only where permitted. Mount required
  paths only, with read-only inputs and writable outputs. Record the OCI digest
  or SIF source and SHA-256 per run.
- Prefer managed packages or pinned images. For native installs, use Pixi's
  runtime with a Git-ignored project library. Record pinned sources,
  dependencies and commands outside `pixi.lock`. Review package sources
  and hooks before enabling post-link scripts for a single command.
  Respect policy denials.

## Data and governance

Preserve raw inputs in place. Use the [dataset template](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/biofolder/assets/data-README.md)
in project or module `data/README.md` for sources, versions, locations and
permissions. Link upstream artifacts to their tasks, runs and methods.
Use `nature-data` to check provenance, FAIR metadata and sharing terms.
Flag gaps. Share restricted data externally only when terms permit and
a human explicitly approves.

When archiving, record original paths, reasons and replacements in
`.archive/YYYY-MM-DD_description/README.md`. Update and verify references.

## Methods and decisions

- Before resuming or starting dependent work, read run reports and
  `agent/docs/review.md` for relevant tasks, including upstream work.
  Edit human reviews only on request.
- Maintain one `agent/docs/methods.md` per task, linked from the task README
  under **Plan**. Add missing records or links. Distinguish upstream,
  planned, executed and unknown steps.
- Follow and cite the installed version's official workflow. Adapt it to the
  assay and study, reuse verified upstream steps and explain deviations.
  Include standard results and diagnostics within scope. Label extensions.
- Document shared steps once. For each analysis and figure, identify input
  versions, units and scales. Record processing in order, including automatic
  steps, filtering, missing values, normalization and transformations. Give
  relevant parameters, formulas, reference factors, axes, groups and validation
  criteria.
- Use `nature-statistics` for methods, results and legends. Verify what `n`
  counts, replication, tests, assumptions, corrections, effect sizes and
  uncertainty against code and outputs. Flag gaps. Run new analyses only
  on request.
- Keep routine rationale in methods. Link `agent/docs/decisions.md` for major
  design, execution or interpretation choices. For shared procedures or
  decisions, create `methods.md` or `decisions.md` under `modules/<module>/docs/`
  as needed. Link from the module README and affected task methods.
- Check task and module decisions first. Record major proposals, scope,
  rationale, alternatives and trade-offs as **Pending human review**.
  Require explicit human approval before acting. A direct user instruction
  or prior approval covering the choice suffices. Never self-approve or infer
  consent from silence. Continue independent work while waiting.
- Record outcome, date and source in the decision file. Preserve history
  and reopen materially changed proposals.

## Execution

Use the chosen runtime and matching kernel. Keep notebooks runnable in order,
save outputs and extract reusable scripts. Use Jupyter MCP or collaboration
only on request. Verify sharing and execution or report limitations.

On Slurm, run kernels on compute nodes. Request suitable memory and walltime.
Reuse allocations and profiles. Use `sbatch` for standalone jobs and Nextflow's
Slurm executor for pipelines.
The `launch-workflow` skill in [Nextflow Agent Skills](https://github.com/nextflow-io/agent-skills)
targets Seqera Platform. Preserve costly intermediates, caches and work
directories for resumption. Verify outputs before resubmitting.

## Figures

Follow `config/plotting.yaml` when present. Under `palettes` map exact group
labels to colors by metadata field. Under `plots` set `color_by`, `style` and
a project-relative `example_file` or `plotbook_id` as needed. Use `nature-figure`
for publication figures and `plotbook-reference` for examples and code.

## Research and writing

Follow journal requirements and keep claims within the evidence. Use
`nature-academic-search` to find papers, `nature-paper-xray` to assess reasoning,
`nature-writing` to draft, `nature-polishing` to revise and `nature-ref-verifier`
to check citations. Distinguish `nature-reviewer` simulations from human reviews.

## Project wiki

On request, use `project-wiki` and local instructions. Default to `docs/wiki/`.
Keep existing paths such as `docs/report/`. Leave plans intact. Without a
compatible plan, follow local conventions or agree on a format. Checks are
read-only. Render locally without rerunning analyses or publishing.

End with **Software and environments**. Trace versions and reference resources
to cited runs' methods and logs. Mark gaps **Not recorded**. Never infer past
versions from current installations.

## Sync manual results

Preview from the project root with a configured rclone remote.

| Pixi | Direct Python |
| --- | --- |
| `pixi run --locked sync-results --remote <name> --destination <folder>` | `python3 scripts/biofolder.py sync-results --remote <name> --destination <folder>` |

Default to all modules or limit with `--module <module>`. Only on request,
repeat with `--upload` to copy existing `manual/results/`, `manual/figures/`
and `manual/tables/`. Skip tasks without manual results. Never substitute
agent outputs.

## Git

Commit completed agent work locally at session end unless asked otherwise.
Push only when authorized. Report commits and pending changes. Checkpoint
other reviewed, in-scope work after 24 hours unchanged. Track first observation
locally and restart on edits. Preserve staging, unrelated work and active Git
operations. Track code, docs, configuration, environment definitions and small
selected artifacts. Exclude raw, private or large data, secrets, environments,
container images and caches.
