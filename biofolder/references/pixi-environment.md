# Project environment

Respect the user's runtime choice, existing project constraints and site policy.
For scaffold-only requests, skip installation. Otherwise choose the simplest
reproducible setup for the work.

| Situation | Approach |
| --- | --- |
| A new project needs shared Python, R and notebooks | Start with one project-root [Pixi workspace](#pixi-starter-packages). |
| A tool ships a maintained image, has conflicting dependencies or needs system libraries | Use a [container](#containers) for that tool. Keep the rest of the project on its existing runtime. |
| The project already runs in a validated image or the site requires containers | Reuse that environment. Run the [project commands](scaffold-commands.md) directly without adding Pixi. |

Verify the chosen runtime on the target platform. Test required package imports,
tool versions and access to requested data. Record external requirements and
unresolved setup in `docs/environment.md`. If a check fails, finish independent
scaffolding and report what remains unverified.

## Containers

Use Docker where it is supported or Singularity/Apptainer on clusters that
provide it. Reuse the project's scheduler or workflow profile. For example, if
one tool has a validated cluster image, run just that step with the image and
keep notebooks and Research Flow in the existing Pixi environment.

- Prefer an image from the project, tool maintainers or a trusted registry.
  Pin the repository and digest for an OCI image. For a local SIF, record its
  source and SHA-256 checksum. Keep image files and caches out of Git.
- Record the runtime version, image identifier, working directory, mounts,
  required resources and exact launch command in `docs/environment.md` or
  tracked workflow configuration. Link the setup from `agent/docs/methods.md`
  and identify the image used for each run.
- Mount only required paths. Keep inputs read-only, direct outputs to the
  task's `agent/` workspace and ensure the user can write the results.
  Keep credentials out of images and tracked files.
- Check the image on the target architecture and compute node with a version
  or import check. Verify input visibility and output permissions before
  starting work. Report runtime or site restrictions that block verification.

For a container-only project, run the helper with Python 3 in a suitable
environment with the project mounted at its working directory. Verify
[Research Flow](#research-flow) there for previews and provide rclone for
[result sync](sync-results.md). Keep project tools out of specialized analysis
images that do not need them.

## Pixi starter packages

Reuse an existing `pixi.toml` or Pixi-enabled `pyproject.toml`. Preserve
constraints, channels, tasks and unrelated dependencies. Declare target
platforms. Share the default environment across modules and add named
environments only for incompatible dependencies.

Install the baseline from conda-forge and add domain packages as needed.

| Purpose | Python packages | R packages (conda names) |
| --- | --- | --- |
| Runtime | `python` | `r-base` |
| Data handling | `numpy`, `pandas` | `r-dplyr`, `r-tidyr`, `r-readr`, `r-data.table` |
| Statistics/modeling | `scipy`, `statsmodels`, `scikit-learn` | Base R `stats` |
| Plotting | `matplotlib`, `seaborn` | `r-ggplot2` |
| Notebooks | `jupyterlab`, `ipykernel` | `r-irkernel` |
| File formats | `pyyaml`, `openpyxl` | `r-readxl`, `r-jsonlite`, `r-yaml` |
| Testing | `pytest` | Base R checks |

Include [Research Flow](#research-flow) and `rclone`. Install the environment
and verify both runtimes, package loading, notebook kernels and
`pixi run --locked rclone version`. Keep cloud credential setup separate.

## Pixi maintenance

- Track the manifest and generated `pixi.lock`. Ignore `.pixi/`. Enforce the
  lockfile for Pixi-managed scripts, tests, notebooks and tools. Ordinary
  shell inspection and Git need no wrapper.
- Diagnose conflicts and stale locks before changing dependencies. Prefer
  Pixi-managed packages, including PyPI support. Consider a pinned image for
  hard-to-install tools before maintaining a custom library.
- If a package must run in Pixi but Pixi cannot provide it, use its native
  installer with the Pixi runtime and a project-local library visible to
  project sessions. Preserve managed packages and avoid user/system libraries.
  Record pinned sources, versions or checksums, dependencies and reproduction
  commands separately from `pixi.lock`. Ignore the installed library and verify
  the package and any required data.
- Use command-scoped `--run-post-link-scripts` only after reviewing package
  provenance and hook contents. Avoid persistent opt-ins. Verify package loading
  and any downloaded annotation data. If execution policy denies the action,
  explain the blocker and request approval without retrying by another route.

See the [Pixi documentation](https://pixi.prefix.dev/latest/) for command details.

## Research Flow

Reuse a compatible installation. Otherwise use a versioned wheel from the
[official releases](https://github.com/SpicyChicken6/research-flow/releases)
or a source build pinned to a full upstream commit if the required renderers
are unreleased. In Pixi, use a managed PyPI dependency and track the resolved
source in the manifest and lockfile. For containers, pin it in the image build.
Preserve explicit project pins.

Verify the CLI and read-only YAML parser without starting a server. Check
`research_flow.workflow_html.render_workflow_html` in the selected Python
runtime and `research_flow.workflow_plot.render_workflow_svg` for figures.
[Generate the preview](workflow-yaml.md#regenerate-the-preview) to confirm
support. Report any constraint that blocks generation.

## Jupyter and MCP

Configure Jupyter MCP only on request. Follow the
[official setup guide](https://github.com/datalayer/jupyter-mcp-server#-getting-started)
for the deployment. Add `jupyter-collaboration` and `jupyter-mcp-tools` to the
JupyterLab environment and `jupyter-mcp-server` to the connector environment.
Reuse compatible installations and pin versions in the chosen environment.
Register the connection separately in the agent client. Verify shared editing,
saved outputs and execution with the project kernel. Report incomplete setup
and use scripts or executed notebooks for independent work.
