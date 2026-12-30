#!/usr/bin/env python3
"""Copy to <project>/scripts/biofolder.py and run directly or through Pixi."""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess


WORKSPACE_DIRS = (
    "code", "tests", "data/interim", "data/processed",
    "figures", "tables", "docs", "logs",
)
NUMBERED = re.compile(r"^(\d+)-(.+)$")
# Treat case variants as occupied even when a project moves between filesystems.
RUN_NUMBERED = re.compile(r"run-([0-9]+)", re.IGNORECASE)
RUN_OUTPUT_DIRS = ("figures", "tables", "logs")
RUN_CATEGORIES = ("docs/runs", *RUN_OUTPUT_DIRS, "code", "data/interim", "data/processed", "results")

# Keep in sync with task-methods.md; embed it so the installed helper is standalone.
TASK_METHODS_TEMPLATE = """# Methods: <task name>

Record what actually ran. Link shared procedures and relevant decisions when
available. Describe task-specific settings and deviations here. Label planned
steps and unknowns clearly. Update this record when inputs or methods change.

## Inputs

- Source files, dataset/reference versions, samples, and features.
- Data type, units/scale, dimensions, and relevant matrix/object/layer names.
- Preprocessing already applied, with links to upstream methods and any unknowns.

## Data processing

Describe all processing in execution order, including steps applied automatically
by analysis or plotting tools. Cover filtering, missing-value handling, normalization,
transformation/scaling, correction, and aggregation when applicable. State when
normalization or transformation was not applied; do not assume incoming data is raw.

Repeat the following block for each step:

### <number>. <processing step>

- **Input → output:** exact artifacts or objects/layers, units/scale, and
  sample/feature counts before and after where relevant.
- **Procedure:** software/version, function or command, code link, and exact
  parameters, thresholds, formulas, and material defaults.
- **Scope:** samples/features, groups, and reference or fitting data used to
  estimate parameters; distinguish training and evaluation data when applicable.
- **Rationale:** why this procedure and these settings were used.
- **Checks:** criteria, observed values, exclusions, and links to diagnostics.

For **normalization**, specify the method, denominator/reference or scaling
factors and how they were obtained, applicable axis/groups, and resulting units.
For **transformations**, specify the formula, log base, pseudocount,
centering/scaling axis and reference, and handling of zeros, negative/missing
values, or clipping where applicable. Record any imputation and batch correction
with their parameters and place in the processing sequence.

## Analysis

- Official workflow reference (URL or local documentation path) and package
  version, material deviations and rationale, and which outputs are standard
  results versus additional analyses.
- Method, settings, exact input artifact or object layer and data scale for
  each analysis and figure. Include plot-specific processing above.

### Statistical reporting

For each statistical analysis, record what ran and link to the output.
Omit inapplicable items and flag missing details as unknown.

- **Design and replication** — Define the independent unit and report `n` per
  group. Distinguish biological replicates, technical replicates, repeated
  measures and subsamples, such as cells from the same donor.
- **Tests and models** — State the groups or contrast, test or model, pairing,
  sidedness, covariates, assumptions and checks performed.
- **Significance and multiple testing** — Record the significance threshold,
  family of tests and correction method. Distinguish raw and adjusted p-values.
- **Estimates and uncertainty** — Report effect sizes with units or scale,
  intervals and confidence levels where available. Define what plotted
  points, error bars and significance symbols represent.

## Reproduction and outputs

- Code/notebook links, execution commands and working directory, exact run ID,
  lockfile or pinned image reference, and random seeds where applicable.
- Output paths, what they contain, and their processing state/units for reuse.
- Validation criteria and observed results, with links to evidence.

## Run summary and caveats

Append a dated entry for each analysis attempt, including partial or failed
runs. For a resumption, use the same run ID and explain what continued. Link
the exact outputs and any applicable decision records. Preserve earlier
entries and unresolved caveats. Cite evidence for resolutions and link this
record in the final response.

Link to stable details above or to logs and version checks from this run.
Mark missing versions as unknown. Never infer them from current installations.

### <YYYY-MM-DD> — <exact run ID>

- **Workflow** — Use `research-diagrams` to chart the recorded steps.
  Embed `../figures/run-NNN/workflow.svg` with the actual run ID and
  descriptive alt text. Mark any failed step or stopping point.
- **Provenance** — Record the command or notebook, Git revision, input
  versions and any figure-specific data versions.
- **Software and environment** — List exact tool, package and runtime versions
  (including Python or R), OS and architecture. Where applicable, identify the
  Pixi environment and `pixi.lock` revision, OCI image digest or SIF source
  and SHA-256 checksum.
- **Reference resources** — Identify the genome build, annotation release,
  database and gene set versions, and reference dataset accessions used.
- **Status and outcome** — Record the run status (completed, partial or
  failed), what ran, what changed and what you observed.
- **Agent interpretation** — Explain what the observations suggest about
  the research question, plausible alternatives and remaining uncertainty.
  If the run supports no interpretation, say why.
- **Outputs and checks** — Link artifacts and validation evidence. Identify
  checks that passed, failed or were skipped.
- **Caveats** — Explain how warnings, limitations and unresolved issues
  affect interpretation or reuse.
- **Follow-up** — List remaining work or decisions, if any.
"""


def slug(value):
    name = re.sub(r"[\s_]+", "-", value.strip().lower())
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("Use a name containing letters, digits, spaces, underscores or hyphens, not a path.")
    return name


def directory(path):
    if path.is_symlink():
        raise ValueError(f"Refusing to scaffold through a symbolic link: {path}")
    path.mkdir(exist_ok=True)
    return path


def write_missing(path, text):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Expected a regular file: {path}")
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(text)
    except FileExistsError:
        pass


def project_root():
    # The installed location identifies the project even without a Pixi manifest.
    helper = Path(__file__).absolute()
    if helper.parts[-2:] != ("scripts", "biofolder.py"):
        raise ValueError("Install this helper as <project>/scripts/biofolder.py first.")
    return helper.parents[1].resolve()


def module_path(root, name):
    normalized = slug(name)  # Validate before using the original name as a path.
    modules = root / "modules"
    if modules.is_symlink():
        raise ValueError(f"Refusing to scaffold through a symbolic link: {modules}")
    if not modules.exists():
        return modules / normalized
    entries = list(modules.iterdir())
    for path in entries:
        if path.name == name:
            return path
    matches = []
    for path in entries:
        if not (path.is_dir() or path.is_symlink()):
            continue
        try:
            existing = slug(path.name)
        except ValueError:
            continue
        if existing == normalized:
            matches.append(path)
    if len(matches) > 1:
        raise ValueError(f"Ambiguous module '{name}'; use an exact existing folder name.")
    return matches[0] if matches else modules / normalized


def add_module(root, name):
    path = module_path(root, name)
    directory(root / "modules")
    existed = path.exists()
    directory(path)
    directory(path / "tasks")
    write_missing(path / "tasks" / ".gitkeep", "")
    write_missing(
        path / "README.md",
        f"# {path.name}\n\n## Description\n\n## Requirements\n\n## Tasks\n\nSee [tasks/](tasks/).\n",
    )
    return path, existed


def caller_parts(root):
    # Pixi runs tasks from the root. Keep the original path so a symlinked
    # module or task can be rejected instead of silently selecting its target.
    caller = Path(os.path.abspath(os.environ.get("INIT_CWD") or Path.cwd()))
    try:
        return caller.relative_to(root / "modules").parts
    except ValueError:
        return ()


def infer_module(root):
    parts = caller_parts(root)
    if not parts:
        raise ValueError("Supply <module> <task> from the project root or just <task> inside a module.")
    return parts[0]


def add_task(root, module, name):
    path, _ = add_module(root, module)
    tasks = path / "tasks"
    matches = []
    highest = 0
    for candidate in tasks.iterdir():
        if not (candidate.is_dir() or candidate.is_symlink()):
            continue
        match = NUMBERED.fullmatch(candidate.name)
        if match:
            highest = max(highest, int(match[1]))
        if candidate.name == name or (match and match[2] == name):
            matches.append(candidate)
    if len(matches) > 1:
        raise ValueError(f"Multiple tasks named '{name}' exist in {tasks}; resolve the duplicate names first.")
    if matches:
        return directory(matches[0]), True
    task = tasks / f"{highest + 1:02d}-{name}"
    task.mkdir()
    write_missing(
        task / "README.md",
        f"# {name}\n\n## Description\n\n## Plan\n\n"
        "See [methods and run summaries](agent/docs/methods.md).\n\n## Output\n",
    )
    agent = directory(task / "agent")
    for relative in WORKSPACE_DIRS:
        leaf = agent
        for part in Path(relative).parts:
            leaf = directory(leaf / part)
        write_missing(leaf / ".gitkeep", "")
    write_missing(
        agent / "docs/methods.md",
        TASK_METHODS_TEMPLATE.replace("<task name>", name, 1),
    )
    return task, False


def check_directory_chain(root, path):
    """Check existing ancestors before writing or scanning run directories."""
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        if current.is_symlink() or (current.exists() and not current.is_dir()):
            raise ValueError(f"Expected a directory, not a symbolic link or file: {current}")


def existing_task(root, module, name):
    normalized = slug(name)
    tasks = module_path(root, module) / "tasks"
    check_directory_chain(root, tasks)
    if not tasks.is_dir():
        raise ValueError(f"No existing task directory: {tasks}")
    exact = tasks / name
    if exact.is_symlink() or exact.exists():
        selected = exact
    else:
        matches = []
        for candidate in tasks.iterdir():
            match = NUMBERED.fullmatch(candidate.name)
            if ((candidate.is_symlink() or candidate.is_dir())
                    and (candidate.name == normalized or (match and match[2] == normalized))):
                matches.append(candidate)
        if not matches:
            raise ValueError(f"No task matching '{name}' in {tasks}.")
        if len(matches) > 1:
            raise ValueError(f"Ambiguous task '{name}' in {tasks}. Use its full folder name.")
        selected = matches[0]
    check_directory_chain(root, selected)
    return selected


def run_context(root, names):
    if len(names) == 2:
        return names
    parts = caller_parts(root)
    if len(names) == 1 and parts:
        return parts[0], names[0]
    if not names and len(parts) >= 3 and parts[1] == "tasks":
        return parts[0], parts[2]
    raise ValueError("Supply MODULE TASK from the root, TASK inside a module, or no names inside a task.")


def add_run(root, module, name):
    task = existing_task(root, module, name)
    agent = task / "agent"
    # Check every category before writing, including optional and legacy paths.
    highest = 0
    for relative in RUN_CATEGORIES:
        category = agent / relative
        check_directory_chain(root, category)
        if category.is_dir():
            for entry in category.iterdir():
                match = RUN_NUMBERED.fullmatch(entry.name)
                if match:
                    highest = max(highest, int(match[1]))
    directory(agent)
    docs = directory(agent / "docs")
    runs = directory(docs / "runs")
    outputs = [directory(agent / relative) for relative in RUN_OUTPUT_DIRS]
    # Atomic reservation gives simultaneous callers different IDs. A partial setup
    # keeps its reservation, so a later call cannot reuse or overwrite its output.
    number = highest + 1
    while True:
        run_id = f"run-{number:03d}"
        run = runs / run_id
        try:
            run.mkdir()
            break
        except FileExistsError:
            number += 1
    write_missing(run / ".gitkeep", "")
    for parent in outputs:
        output = parent / run_id
        output.mkdir()
        write_missing(output / ".gitkeep", "")
    return run, False


def sync_results(root, remote, destination, module=None, upload=False):
    """Copy manual outputs with project-relative paths; preview unless requested."""
    remote = remote[:-1] if remote.endswith(":") else remote
    # Accept configured remote names, not backend connection strings or paths.
    # https://rclone.org/docs/#valid-remote-names
    if (not remote or remote.startswith(("-", " ")) or remote.endswith(" ")
            or any(not (char.isalnum() or char in "_-.+@ ") for char in remote)):
        raise ValueError("Use an rclone remote name, such as box or box:, without a path.")
    if not destination.strip() or any(ord(char) < 32 for char in destination):
        raise ValueError("Supply a nonempty destination folder without control characters.")
    modules = root / "modules"
    if modules.is_symlink() or not modules.is_dir():
        raise ValueError(f"Expected a modules directory, not a symbolic link: {modules}")
    selected_module = "*"
    if module is not None:
        selected = module_path(root, module)
        if selected.is_symlink() or not selected.is_dir():
            raise ValueError(f"Module does not exist or is a symbolic link: {module}")
        selected_module = selected.name
    rclone = shutil.which("rclone")
    if rclone is None:
        raise ValueError("Install rclone in the active environment and configure a remote with rclone config.")

    # Start at the project root to keep module names in the destination layout.
    # Ordered inclusions let rclone prune everything outside these output trees.
    filters = ["- .gitkeep", "- .ipynb_checkpoints/**", "- .DS_Store"]
    filters.extend(
        f"+ /modules/{selected_module}/tasks/*/manual/{output}/**"
        for output in ("results", "figures", "tables")
    )
    filters.append("- **")
    target = f"{remote}:{destination}"
    command = [rclone, "copy", str(root), target]
    for rule in filters:
        command.extend(("--filter", rule))
    command.extend((
        f"--dry-run={'false' if upload else 'true'}",
        "--copy-links=false", "--links=false", "--local-links=false", "--checksum",
        "--transfers", "4", "--checkers", "4",
        "--contimeout", "15s", "--timeout", "2m",
        "--retries", "3", "--low-level-retries", "5",
        "--stats", "30s", "--stats-one-line", "--log-level", "INFO",
    ))
    print(f"Source:      {root}", flush=True)
    print(f"Destination: {target}", flush=True)
    print(f"Scope:       {selected_module} module(s), manual results/figures/tables only", flush=True)
    print("Mode:        upload (keeps destination-only files)" if upload
          else "Mode:        preview only; add --upload to copy files", flush=True)
    # Rclone combines inherited filter arrays with CLI rules, so they can widen
    # this command's scope. Keep only our selection while retaining remote
    # configuration, credentials, and unrelated transport settings.
    selection_options = (
        "FILTER", "FILTER_FROM", "INCLUDE", "INCLUDE_FROM",
        "EXCLUDE", "EXCLUDE_FROM", "EXCLUDE_IF_PRESENT",
        "FILES_FROM", "FILES_FROM_RAW", "FILES_FROM0",
        "IGNORE_CASE", "HASH_FILTER", "MIN_AGE", "MAX_AGE",
        "MIN_SIZE", "MAX_SIZE", "MAX_DEPTH",
    )
    env = os.environ.copy()
    for option in selection_options:
        env.pop(f"RCLONE_{option}", None)
    # Argument lists preserve spaces and never interpret destination text as shell code.
    return subprocess.run(command, env=env, check=False).returncode


def main():
    parser = argparse.ArgumentParser(description="Manage biofolder workspaces and copy manual results to cloud storage.")
    commands = parser.add_subparsers(dest="command", required=True)
    module = commands.add_parser("module", help="Create an unnumbered module.")
    module.add_argument("name")
    task = commands.add_parser("task", help="Create the next numbered task; infer the module when inside one.")
    task.add_argument("names", nargs="+", metavar="NAME", help="TASK, or MODULE TASK from the project root")
    run = commands.add_parser(
        "run", aliases=["add-run"], help="Reserve the next run for an existing task."
    )
    run.add_argument("names", nargs="*", metavar="NAME",
                     help="MODULE TASK, TASK inside a module, or no names inside a task")
    sync = commands.add_parser("sync-results", help="Preview or upload manual results with rclone.")
    sync.add_argument("--remote", required=True, help="Configured rclone remote name, with optional trailing colon")
    sync.add_argument("--destination", required=True, help="Destination folder on the remote; quote spaces")
    sync.add_argument("--module", help="Limit to one existing module; default: all modules regardless of current directory")
    mode = sync.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Preview without uploading (default)")
    mode.add_argument("--upload", action="store_true", help="Copy new/changed files; never delete destination-only files")
    args = parser.parse_args()
    try:
        root = project_root()
        if args.command == "sync-results":
            return sync_results(root, args.remote, args.destination, args.module, args.upload)
        if args.command == "module":
            path, existed = add_module(root, args.name)
        elif args.command in ("run", "add-run"):
            path, existed = add_run(root, *run_context(root, args.names))
        else:
            if len(args.names) not in (1, 2):
                raise ValueError("Supply TASK inside a module, or MODULE TASK from the project root.")
            name = slug(args.names[-1])
            module = args.names[0] if len(args.names) == 2 else infer_module(root)
            path, existed = add_task(root, module, name)
    except (ValueError, OSError) as error:
        parser.exit(2, f"biofolder: {error}\n")
    print(f"{'Existing' if existed else 'Created'}: {path.relative_to(root)}")


if __name__ == "__main__":
    raise SystemExit(main())
