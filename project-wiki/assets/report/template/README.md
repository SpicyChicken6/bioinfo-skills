# Biofolder project wiki

The Quarto sources here tell the scientific story. Edit `sections/*.qmd`, add or
reorder the corresponding include lines in `index.qmd`, and use the project
commands below. Paths in every section start at `docs/report/`. Keep the title
from `docs/workflow.yaml` or set `title` and `subtitle` in `_quarto.yml`.

Use [project-wiki](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md)
for report work. For a freshness check alone, stop after step 1 and report
any changes or errors without editing files or rendering.

## Requested updates

1. From the project root run `pixi run wiki-check`. Review the changes and read
   the project README, workflow, relevant task READMEs, actual methods and human
   reviews. Check task README **Output** links for accepted artifacts. A workflow
   status of done or a more recent run does not establish validation.
2. Organize results by research question. State what changed, the population,
   effect and uncertainty when known, interpretation, and unresolved limitations.
   Put the evidence next to the claim. Identify the exact task, workspace, run,
   input version and methods entry. Keep important caveats visible, including
   those from failed or partial runs. Reference figures and tables in place.
   Follow the [scientific reporting guidance](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/project-wiki/SKILL.md#scientific-writing-and-reporting)
   and verify dataset versions and access terms in the relevant project or
   module `data/README.md` when available.
3. Refresh the overview and status mappings, and record the date and substantive
   changes in `sections/90-changelog.qmd`. Keep previous entries and explain
   replaced findings. Remove unused starter headings and include lines.
4. Run `pixi run wiki-render`. The wrapper expands the local table and workflow
   shortcodes and runs Quarto in a temporary directory with execution disabled.
   A direct Quarto call skips this preparation. Never hand-edit `report.html`.
5. Review the render log and open the resulting HTML offline. Check table values,
   units, figure detail, links, section badges and mobile navigation. Resolve any
   warnings affecting the report. Link the verified HTML in your response.

The report is updated only on request. No analyses, workflow edits or publishing
belong in an update. Keep the source, helper files and `.gitignore` in Git.
The HTML and `.wiki-state.json` are local. Publishing requires a separately
configured command and an explicit request. Review the whole file for sensitive
data, including all embedded rows, full precision values, metadata and images.

## Section headings and status

Use a stable, lowercase section label and double-quoted, comma-separated
workflow task IDs. Keep the workflow block in the report. For example,

```markdown
# Cohort quality {#sec-qc data-tasks="rna-qc,protein-qc"}

## RNA quality {#sec-rna-qc data-tasks="rna-qc" data-updated="2026-10-14" data-source="Cohort v2" data-note="Review pending"}

### Summary {#sec-rna-summary}

# Future analyses {#sec-future data-tasks="none"}
```

Use `#` for a major topic, `##` for a question or analysis, and `###` for a
summary, evidence or interpretation when useful. Keep a short topic together.
Use bold lead-ins for lists of findings that readers need to scan.

The desktop and mobile contents show section status labels. Below the heading,
the report displays the date, source and review note as plain text, for example
`2026-10-14 · Cohort v2 · Review pending`. Set these optional fields with
`data-updated` (YYYY-MM-DD), `data-source` and `data-note`.
Use the actual date of the last substantive section change. Omit unknown dates
and leave untouched sections unchanged on a new render. Keep important caveats
and links in the narrative too.

Map task-backed sections and subsections explicitly. A shared status appears once.
Mixed states show counts per status. Hover a task label to see its IDs, or consult
the full workflow table. Use `none` only for an explicitly unplanned section. Omit
the attribute on purely narrative sections. The optional editorial label
`data-evidence` can be `summarized`, `preliminary`, `validated` or `superseded`.
Use it only when supported by project records. It is independent of task state.

## Flowcharts and mind maps

The `{{< workflow >}}` block shows a task flowchart above the table when
`docs/workflow.yaml` contains dependencies. Each arrow points from a prerequisite
to a dependent task. Select a task to jump to its table row. The chart uses the
same names and statuses as the table and starts collapsed above 12 tasks.
Check the links and the direction of the arrows after changes to the workflow.

For a custom figure, use [research-diagrams](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md).
Place an offline SVG with alt text and a caption near the relevant methods
or finding. Verify readability in the rendered report and keep the linked
workflow block intact.

For a mind map, put a short question and a Markdown list inside a `.mind-map`
block. Give each branch a descriptive link to a section, figure or table in
the report. Use nested bullets for short findings or open questions. For example,

```markdown
## Study mind map {#sec-mind-map}

::: {.mind-map}
Which samples can we compare?

- [Study design](#sec-design)
    - How were samples paired?
- [Results](#sec-results)
    - Which pairs passed both checks?
- [Limitations](#sec-limitations)
    - Where do the measurements disagree?
- [Next steps](#sec-next)
    - Which pairs still need review?
:::
```

Curate these branches when the evidence changes. Keep the numerical evidence
in the linked plots and tables. Both diagrams work offline. With JavaScript
disabled, readers can still use the linked outline and the workflow table.

## Finding template

Adapt the example to real files and IDs. Use existing layouts and run identifiers.
Each include or shortcode goes on its own line with blank lines around it.

```markdown
# Sample quality {#sec-quality}

## Which samples met quality criteria? {#sec-passing data-tasks="rna-qc" data-source="run-003"}

Give the answer and denominator. Refer to @fig-qc and @tbl-qc.

### Summary {#sec-qc-summary}

- **Retained samples.** Report the count and relevant threshold.
- **Exclusions.** State the reasons and how the groups were affected.

![Describe the comparison, scale and key observation.](../../modules/rna/tasks/01-qc/agent/figures/run-003/qc.svg){#fig-qc fig-alt="Describe the plotted pattern and axes."}

::: {#tbl-qc}

{{< tsv "../../modules/rna/tasks/01-qc/agent/tables/run-003/qc.tsv" columns="group,n,rate" labels="Group,Samples,Pass rate" sort=rate order=desc digits=3 limit=100 >}}

Quality metrics by group. State how the rate was calculated.
:::

**Interpretation.** Explain what the data support and where uncertainty remains.

<details>
<summary>Methods and supplementary evidence</summary>

Cite the input version and relevant checks. For example, see the
[run record](../../modules/rna/tasks/01-qc/agent/docs/methods.md) for run-003.

</details>
```

- Use descriptive captions, meaningful alternative text and unique `fig-`,
  `tbl-` and `sec-` IDs. Use normal Quarto cross-references such as `@sec-quality`.
  Refer to project-local PNG or SVG plots using Markdown images. For spaces in
  the filename, wrap the path in angle brackets. Use separate captions for panels.
  Figures zoom on click. The index links to numbered figures and tables.
- For related panels, use a Quarto layout. Leave blank lines between images.

```markdown
::: {#fig-comparison layout-ncol=2}

![Before](../../modules/rna/tasks/01-qc/agent/figures/run-003/before.png){#fig-before}

![After](../../modules/rna/tasks/01-qc/manual/figures/after.svg){#fig-after}

Before and after filtering, with matched scales.
:::
```

- `tsv` and `csv` both infer the delimiter from the extension. Use UTF-8 files
  with distinct named columns. All options are optional. Pick approved columns
  explicitly. Labels follow the selected order. Sort by a selected source column
  before limiting rows. Default order is ascending. The default limit is 200,
  maximum 2,000. A note identifies truncated tables. Search, sort and paging
  operate on the embedded subset. `digits` uses 1–16 significant figures for
  decimal/scientific values. Integer strings are preserved.
- Add `download=true` only for shareable tables. CSV download includes filtered
  rows across pages, selected columns and original precision. Disabling the
  button does not hide embedded values. Use a preapproved summary for large or
  private data. Ordinary file links to methods and full datasets need a project
  checkout or an authorized URL. The embedded plots and tables work offline.
- Use literal paths, without globs or symlinks. Keep YAML metadata in
  `_quarto.yml`. Avoid executable cells, filters, remote resources and hooks.

## What the check covers

The local baseline records source fingerprints after a successful render.
The check compares task status, plans, linked evidence, methods, Output links,
reviews, run headings, caveat lines and project sources. Map tasks with a
`Workflow ID: rna-qc` line in the task README or a README path in workflow
notes for downstream warnings. It checks local file inputs relative to `docs/`.
Uncited raw or large inputs and outputs use size and modification time.
Review dataset access terms, external sources, unlinked run folders, prose
and scientific validity manually. A changed source prompts review, never
automatic replacement.
If a check fails, treat older HTML as stale. During a requested update, fix
the relevant report source and retry.
