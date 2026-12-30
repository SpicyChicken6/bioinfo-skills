# Methods: <task name>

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
