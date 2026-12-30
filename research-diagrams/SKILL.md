---
name: research-diagrams
description: Draw or revise research workflow diagrams, project dependency graphs, analysis flowcharts and data flow maps for methods, reports, papers or slides. Use for custom figures from plans or documented procedures. Automatic Research Flow previews and built-in wiki charts stay with their generators.
---

# Research diagrams

Start from the user's source and intended audience. A diagram request alone
does not authorize editing the plan, running analyses or updating a report.

## Choose the view

- **Project overview.** Trace the main inputs, analysis branches, points
  of integration and outputs from the project plan, methods and results.
  Group related tasks into stages. Distinguish planned, active, blocked and
  completed work with text. During wiki updates, revise changed stages and
  connections while keeping the layout stable. Leave task details to the
  linked dependency map.
- **Project dependencies.** Use the supplied plan or the project's
  `docs/workflow.yaml`. For Research Flow YAML, use the installed
  [research-flow](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-flow/SKILL.md)
  skill when available to interpret the plan. Check for duplicate IDs, missing
  prerequisites and cycles. If B lists A in `depends_on`, draw A → B.
  Use `parent_id` only for grouping. Show stable task IDs, short titles and
  recorded status in text. Label partial views and show dependencies that
  cross the boundary.
- **Analysis methods.** Use the supplied procedure or the task's
  `agent/docs/methods.md` and accepted outputs. A process diagram shows
  ordered steps. A flowchart shows decisions with labeled exits. A data flow
  map traces inputs, transformations and outputs. Distinguish planned steps
  from work supported by run records. Flag gaps instead of inventing steps.

## Draw and verify

Use [diagram-design](https://github.com/cathrynlavery/diagram-design/tree/main/skills/diagram-design)
by default for visual design. Load its installed `SKILL.md` and the relevant
type guide. If unavailable, consult the [upstream templates](https://github.com/cathrynlavery/diagram-design/tree/main/skills/diagram-design/assets)
when accessible. Offline, use a current Research Flow figure if it covers
the request, or draw a standalone SVG from the source. Disclose the fallback.

- Include the [heading](assets/title.svg) inside the diagram, above the
  drawing. Adapt its text and accessible name to the subject. Use this
  heading in place of the upstream header unless the project specifies
  a style. Set the sentence-case title in Avenir Next Demi Bold (600),
  falling back to Source Sans Pro Semibold or the system sans serif.
- Above the title, keep short context labels on one line in Source Sans Pro.
  Use dark semibold for the category and lighter regular text for the detail,
  separated by space only. Omit unnecessary labels. Preserve exact run IDs.
- Honor the requested format and project style. Default to a self-contained
  SVG for a report or static figure. For a dense interactive map, adapt
  Diagram Design's `assets/template-explore.html` when available. Embed
  assets, use local fonts and provide keyboard controls and a reset action.
- Use audience-appropriate identifiers. Preserve existing custom work and
  choose a distinct path such as `docs/workflow-chart.svg`. Leave generated
  Research Flow previews and the wiki's linked workflow block intact.
- Verify task IDs, status, arrow direction, branch labels and steps against
  the source. Inspect the rendered figure at its intended width for clipping,
  overlapping labels and ambiguous connectors. Test interactive controls offline.
  Link the chart and its source, and flag any checks you could not complete.
  Refresh affected figures when their underlying sources change within scope.
