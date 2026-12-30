/** User-assigned analysis metadata; plot shape alone never determines an assay. */
export const ANALYSIS_CATEGORIES = [
  { id: 'scrna-seq', label: 'scRNA-seq' },
  { id: 'rna-seq', label: 'RNA-seq' },
  { id: 'cut-and-run', label: 'CUT&RUN' },
  { id: 'cut-and-tag', label: 'CUT&Tag' },
  { id: 'atac-seq', label: 'ATAC-seq' },
  { id: 'chip-seq', label: 'ChIP-seq' },
  { id: 'spatial-transcriptomics', label: 'Spatial transcriptomics' },
  { id: 'proteomics', label: 'Proteomics' },
  { id: 'metabolomics', label: 'Metabolomics' },
  { id: 'microbiome', label: 'Microbiome' },
];

export const MAX_ANALYSIS_CATEGORIES = 12;
const labels = new Map(ANALYSIS_CATEGORIES.map(({ id, label }) => [id, label]));
const aliasKey = value => value.toLowerCase().replace(/[\s_&-]/g, '');
const aliases = new Map(ANALYSIS_CATEGORIES.flatMap(({ id, label }) => [[aliasKey(id), id], [aliasKey(label), id]]));
aliases.set('scrna', 'scrna-seq');

export const analysisCategoryLabel = value => labels.get(value) || value;

/** Accept preset IDs/labels and custom names, returning canonical, unique values. */
export function normalizeAnalysisCategories(value) {
  if (value === undefined) return [];
  if (!Array.isArray(value) || value.length > MAX_ANALYSIS_CATEGORIES) {
    throw new Error(`Provide at most ${MAX_ANALYSIS_CATEGORIES} analysis categories.`);
  }
  const seen = new Set();
  const result = [];
  for (const item of value) {
    if (typeof item !== 'string' || item.length > 80 || /[\x00-\x1f\x7f]/.test(item) || !item.trim()) {
      throw new Error('Each analysis category must be nonempty text of at most 80 characters without control characters.');
    }
    const text = item.trim().normalize('NFC');
    const category = aliases.get(aliasKey(text)) || text;
    const key = category.toLowerCase();
    if (key === '__unassigned__') throw new Error('Choose another category name; __unassigned__ is reserved for the unassigned filter.');
    if (!seen.has(key)) { seen.add(key); result.push(category); }
  }
  return result;
}
