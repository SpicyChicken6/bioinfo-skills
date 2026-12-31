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
tool versions and access to requested data. If a check fails, finish independent
scaffolding and report what remains unverified.

Use `config/environment.yaml` only for runtime settings such as image pins,
mounts, working directories or resource limits. Skip it when existing
configuration covers these settings. Keep Pixi dependencies in the manifest
and lockfile, and record actual commands in task methods.

## Containers

- Prefer Singularity or Apptainer on shared servers and clusters. Reuse a
  trusted SIF when available. Use Docker directly only where permitted.
- Set `IMAGE` to a trusted Docker/OCI registry path pinned by digest.
  Run [`singularity pull tool.sif "docker://$IMAGE"`](https://docs.sylabs.io/guides/latest/user-guide/cli/singularity_pull.html)
  or [`apptainer pull tool.sif "docker://$IMAGE"`](https://apptainer.org/docs/user/latest/cli/apptainer_pull.html)
  once and reuse the SIF. Neither command needs a Docker daemon.
- Verify the tool and paths on the target node. Mount only required paths,
  keep inputs read-only and write outputs to the task's run directories.
- In `agent/docs/methods.md`, record the runtime version and command for each
  run. Include the source image and SIF SHA-256 checksum or link to them in
  `config/environment.yaml`.

## Pixi starter packages

Reuse an existing `pixi.toml` or Pixi-enabled `pyproject.toml`. Preserve
constraints, channels, tasks and unrelated dependencies. Declare target
platforms. Share the default environment across modules and add named
environments only for incompatible dependencies.

Install the baseline from conda-forge and add domain packages as needed.

| Purpose | Python packages | R packages (conda names) |
| --- | --- | --- |
| Runtime | `python>=3.9` | `r-base` |
| Data handling | `numpy`, `pandas` | `r-dplyr`, `r-tidyr`, `r-readr`, `r-data.table` |
| Statistics/modeling | `scipy`, `statsmodels`, `scikit-learn` | Base R `stats` |
| Plotting | `matplotlib`, `seaborn` | `r-ggplot2` |
| Notebooks | `jupyterlab`, `ipykernel` | `r-irkernel` |
| File formats | `openpyxl` | `r-readxl`, `r-jsonlite`, `r-yaml` |
| [Credential commands](access.md) | `pyyaml`, `cryptography>=44`, `keyring>=25` for desktop keyrings | — |
| Testing | `pytest` | Base R checks |

Include `rclone` for [result sync](sync-results.md). Use `keyring` for macOS
Keychain or Linux Secret Service. On [HPC without a keyring](access.md#hpc-without-a-keyring)
omit `keyring` and verify Argon2id support in `cryptography`. Test imports,
both runtimes, notebook kernels and `pixi run --locked rclone version`.
Do not read or create credentials during setup.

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

## Jupyter and MCP

Configure Jupyter MCP only on request. Follow the
[official setup guide](https://github.com/datalayer/jupyter-mcp-server#-getting-started)
for the deployment. Add `jupyter-collaboration` and `jupyter-mcp-tools` to the
JupyterLab environment and `jupyter-mcp-server` to the connector environment.
Reuse compatible installations and pin versions in the chosen environment.
Register the connection separately in the agent client. Verify shared editing,
saved outputs and execution with the project kernel. Report incomplete setup
and use scripts or executed notebooks for independent work.
