# Project wiki design

Keep the reading experience close to a standard Quarto HTML document. Use a
white page, dark gray sans-serif text, blue links, the native heading scale and
a numbered, sticky contents panel on the left. Embed Source Sans Pro for offline
reading. Keep the title and overview plain. Preserve project figure palettes,
proportions and labels.

Use three levels of numbered headings at 34, 28 and 23 px on desktop. Keep the
numbers gray, the headings semibold, and a thin rule under the second level.
Use 17 px body text at 1.5 line height and short bold lead-ins in lists.
Under a heading, show a muted 15 px line with the date, source and review note
in that order, separated by middle dots. Omit empty fields and empty lines.
Use a bare YYYY-MM-DD date. Keep status badges in the contents and workflow.
Keep short entries together at phone widths.

The four unchanged Source Sans Pro WOFF faces and their [SIL Open Font
License](fonts/LICENSE) come from Quarto 1.6.33's bundled reveal.js theme
(`share/formats/revealjs/reveal/dist/theme/fonts/source-sans-pro/`). Include
the license in every standalone HTML. Use system fallbacks for missing glyphs.

On narrow screens replace the sidebar with one expandable Contents list above
the text. Include the same short, readable status labels in both. Reserve muted
background colors for these labels and light gray for table headers. The words
carry the meaning. Do not color whole sections by status.

Place evidence next to its finding. Keep controls small, familiar and keyboard
accessible. Align numeric columns to the right. Wide tables scroll within their
own region. Stack figure panels on phones. Use the evidence index for navigation
and native disclosures for secondary details. Keep key limitations in view.

End with **Software and environments**. Keep tool versions and reference
releases searchable in two plain tables with module, task and run context.
Preserve version strings as text. On phones, place module and task under
the name and version, with the run link alongside both lines. Group long
runtime identifiers and checksums in a native disclosure between the tables.
Wrap long identifiers and expand the disclosure for print.

Open Workflow with one project diagram. Include its heading in the SVG.
Use Avenir Next Demi Bold for the title with Source Sans Pro Semibold as
fallback. Place dark semibold and lighter regular context labels on one line
with space between them. Start the detailed task map collapsed when the
overview is present. Keep the task table visible.

Use arrowheads for task dependencies and plain curves for related ideas.
Keep task names and statuses legible at body size. Draw the workflow from left
to right where it fits and top to bottom on narrow screens. Keep the complete
table below it. Center the question in a mind map, put short linked topics on
either side, and use a vertical branch on phones. Keep diagram text selectable,
links keyboard accessible, and the underlying table and outline readable offline.
