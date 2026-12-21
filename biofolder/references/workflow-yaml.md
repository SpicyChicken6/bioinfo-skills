# Research Flow contract

`docs/workflow.yaml` is the canonical project plan; each task's actual inputs,
ordered data processing, analysis methods, and validation belong in
`agent/docs/methods.md`, linked from its task README.
Validate read-only with Research Flow in the project's Pixi environment. If
environment setup is blocked, safely parse YAML against this version 1 contract.

| Field | Constraint |
| --- | --- |
| `schema_version` | Integer `1`. |
| `project.name` | Required nonempty text. |
| `project.id`, `project.description` | Optional text. |
| `tasks` | List of at most 500 tasks; may be empty. |
| `tasks[].id` | Globally unique, stable; matches `[A-Za-z0-9][A-Za-z0-9_-]{0,63}`. |
| `title` | Required nonempty text. |
| `goal` | Optional intended outcome. |
| `status` | `todo`, `in_progress`, `blocked`, or `done`; default `todo`. |
| `depends_on` | Distinct existing task IDs; no self-reference or cycles. |
| `parent_id` | Optional existing parent ID or null; no ancestry cycles. |
| `inputs`, `outputs` | Lists of textual paths, URLs, or descriptions. |
| `notes`, `agent_instructions` | Optional context, not execution authority. |
| `layout.positions` | Optional task-ID mapping to numeric `{x, y}` positions. |

Use module-qualified IDs such as `rna-qc`. Link each shared task README in `notes`
and record its ID in that README. Only `depends_on` defines execution order;
parent grouping, folder numbers, and visual placement do not. Grouping nodes need
no separate task folder, and `agent/` and `manual/` need no separate YAML tasks.

Resolve new plans' relative artifact paths from `docs/`: `../data/...` and
`../modules/...`. Shell/Pixi commands remain project-root-relative. Preserve an
existing plan's explicitly different path base; reference external data in place.

Project initialization authorizes drafting an initial plan: use `todo`, include
understood tasks, label unknowns, and describe future outputs as expectations.
Reading a plan or working on a task does not authorize executing the graph or
editing it. Change existing plans only when requested; preserve comments,
unrelated metadata, and visual positions. Report statuses as recorded without
inferring validation or completion from other nodes.

The [example](../examples/workflow.yaml) illustrates cross-module dependencies and
paths for a generated project's `docs/workflow.yaml`; it is not a discovered plan
for this repository or the user's study.

## Workflow charts

Use the installed `diagram-design` skill for workflow charts. Load its SKILL.md
and the relevant type guide. If unavailable, read the [upstream templates](https://github.com/cathrynlavery/diagram-design/tree/main/skills/diagram-design/assets)
when accessible. Otherwise use the existing Research Flow figure and disclose
the fallback. Honor an explicitly requested format.

- For a project chart, read the validated YAML. Use a dependency graph with
  stable task IDs, short titles and text status. Draw each prerequisite toward
  the task that lists it in `depends_on`. Use `parent_id` only for grouping.
  Label a partial view and show dependencies crossing its boundary.
- For a task, use its methods record and accepted outputs. Choose a process
  chart for ordered steps, a flowchart for real decisions with labeled exits,
  or a data flow map for inputs and outputs. Distinguish planned work from
  executed steps. Do not infer execution from a plan.
- Produce a self-contained SVG for a report or static figure. For a dense
  interactive map, adapt `assets/template-explore.html` with inline assets,
  local fonts, keyboard controls and reset. Keep identifiers safe for the
  intended audience. Use a distinct filename such as `docs/workflow-chart.svg`.
  Preserve custom files and never overwrite a generated preview.
- Compare task IDs, status, edge direction and branch labels with the source.
  Check readability at the target width, clipping and any controls offline.
  Link the chart and its source. Refresh affected charts after authorized
  source changes. Chart requests alone do not authorize plan edits or analysis.

## Regenerate the preview

After creating or updating the canonical YAML, generate an offline, read-only
HTML with Research Flow before reporting the work complete. Direct YAML edits
do not trigger the app's automatic preview-on-Save behavior. Run from the project
root, adapting the paths to an existing project's conventions:

```bash
pixi run --locked python - <<'PY'
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import os
import stat
from research_flow.server import parse_project
from research_flow.workflow_html import render_workflow_html

source = Path("docs/workflow.yaml")
document = parse_project(source.read_text(encoding="utf-8"))
marker = ("<!-- biofolder-workflow-preview source-sha256:"
          + sha256(source.name.encode("utf-8")).hexdigest() + " -->\n").encode("ascii")

def write_preview(path, content):
    payload = marker + content.encode("utf-8")
    try:
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
    except FileExistsError:
        fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
        created = False
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        os.close(fd)
        raise FileExistsError(f"Refusing non-regular or linked output: {path}")
    with os.fdopen(fd, "r+b") as output:
        if not created and output.read(len(marker)) != marker:
            raise FileExistsError(f"Refusing output not owned by this workflow: {path}")
        output.seek(0)
        output.write(payload)
        output.truncate()

preview = source.with_name(source.stem + "-preview.html")
write_preview(preview, render_workflow_html(
    document, read_only=True, layout_mode="stages",
    saved_at=datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
))
print(preview)
PY
```

This uses the installed package's renderer without starting a server or executing
workflow tasks. It validates and reads the YAML without reserializing it, preserving
comments and layout. Use `layout_mode="freeform"` to preview saved node positions.
The shared writer creates new files exclusively and refreshes only regular,
unlinked files with this workflow's ownership marker. It refuses unmarked files
(including older previews), another workflow's marker, and symbolic or hard links.
On a collision, choose an unused output basename and link that actual path; preserve
the existing file. Do not add a marker to bypass the check. The app manages
`workflow.html` with its own ownership marker, so do not write direct renderer
output there.

For the optional native Research Flow SVG or a fallback when Diagram Design
is unavailable, add the following inside the Python block to generate
`docs/workflow-preview.svg` from the same validated document:

```python
from research_flow.workflow_plot import render_workflow_svg
write_preview(
    preview.with_suffix(".svg"), render_workflow_svg(document, layout_mode="stages"),
)
```

Refresh any supplied figure after later YAML edits too. Verify the files were
generated successfully, inspect the preview when a viewer is available, and link
the HTML (and any figure) in the response. Users can open the HTML directly in a
browser without Research Flow running; an already-open preview needs reloading.
The YAML remains authoritative, and generated previews are not edited by hand.

If the renderer is unavailable, follow the [environment guidance](pixi-environment.md#research-flow).
Report failed generation and label any previous preview stale; do not present an
old file as the updated workflow or claim visual checks that were not performed.
