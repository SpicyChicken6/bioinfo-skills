---
name: project-wiki
description: Create, update, render or check the freshness of a research project's Quarto wiki or results report. Use for requests to turn existing findings into an offline report, update the wiki or check whether the report is current.
---

# Project wiki

Organize a dated synthesis of existing results by research question. Keep the
project plan, methods, reviews and original evidence authoritative. A wiki
update permits a local render only. Never rerun analyses, change the plan,
edit generated HTML or publish as a side effect.

## Inspect the project

Read project instructions, the root README, `docs/workflow.yaml` if present,
and relevant task READMEs, methods and human reviews. For an existing report,
read its README, Quarto config, extensions, hooks and deployment instructions.
Preserve its source tree, paths and conventions. Use its own commands in place
of the bundled commands below. If a render would publish, use a documented
local-only switch, isolate a nonpublishing build or report the blocker.

- **New wiki** — Follow the [setup guide](references/toolkit.md#enable-the-bundled-wiki)
  for the bundled offline report in `docs/report/`. Leave existing reports intact.
  For a full report, continue with the update steps below.
- **Freshness check** — Run the project's read-only check (`pixi run wiki-check`
  for the bundled wiki). If unavailable or missing a baseline, compare the
  report with source records manually and state any limits. Report new runs,
  changed inputs, status changes, stale evidence and affected downstream
  sections. For a check alone, stop here without installing, editing or rendering.
- **Render only** — Run the local verification in step 5 without rewriting sources.
- **Publishing** — Only for an explicit deployment request, follow the project's
  deployment instructions and [publishing checks](references/toolkit.md#optional-publishing).

## Scientific writing and reporting

When drafting or revising wiki content, use the relevant installed skills
or consult their linked instructions. Ground summaries in the project's
methods, accepted results and human reviews. Flag missing details.

- Use [nature-writing](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-writing/SKILL.md)
  to organize methods and findings by research question and
  [nature-polishing](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-polishing/SKILL.md)
  to clarify the prose without strengthening claims.
- Use [nature-statistics](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-statistics/SKILL.md)
  to check sample sizes, comparisons, effect estimates and uncertainty
  across methods, results, tables and figure legends.
- Use [nature-figure](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-figure/SKILL.md)
  to review existing figures for legibility, labels, units and captions.
  Flag discrepancies and preserve the source figures.
- Use [nature-data](https://github.com/Yuan1z0825/nature-skills/blob/main/skills/nature-data/SKILL.md)
  to trace findings to dataset versions and summarize availability. Check
  the relevant project or module `data/README.md` when present. Cite approved
  dataset records or access routes and omit restricted paths and data.

## Update and verify

1. Check freshness first. Use task README **Output** links and methods to identify
   accepted artifacts. Task completion, workspace ownership and run numbers
   cannot establish acceptance. Keep accepted evidence when a later run fails.
   Preserve human reviews and flag conflicting findings or changed cohorts.
2. Put the relevant plots and tables beside each claim. Link exact artifacts
   in place and cite the task, workspace, run ID, data version and methods entry.
   Include the cohort, denominator, comparison, effect size and uncertainty
   where known. Distinguish exploratory results and retain unresolved caveats.
   Exclude private identifiers, secrets and unapproved embedded data.
3. Map task-backed sections to workflow IDs in the contents panel. Follow the
   report README for dates, sources and review notes. Keep editorial labels
   independent of task status. Update the overview, synthesis, limitations and
   next steps as warranted. Record substantive changes and superseded findings
   in the dated changelog. Preserve history and leave unchanged section dates intact.
4. In bundled reports, preserve the automatic workflow block. For an overview
   of related questions or findings, use the optional linked mind map in the
   [authoring guide](assets/report/template/README.md#flowcharts-and-mind-maps).
   For a separately authored workflow figure, use the
   [`research-diagrams` skill](https://github.com/SpicyChicken6/bioinfo-skills/blob/main/research-diagrams/SKILL.md).
   Place the offline SVG with a caption and alt text near the relevant findings
   or methods. Avoid duplicating the automatic task map.
5. Render locally (`pixi run wiki-render` for the bundled wiki). Review logs and
   inspect the offline page. Check table values against sources, figure detail,
   captions, links, contents panel statuses and narrow-screen navigation.
   Confirm the check reports no pending changes. Link the verified HTML
   (`docs/report/report.html` by default) and note limitations. On failure,
   report the problem and identify the previous render as stale.
