import sharp from 'sharp';
import { z } from 'zod';
import { analysisCategoryLabel, normalizeAnalysisCategories } from './core/analysis-categories.mjs';
import { categoryLabel } from './core/categories.mjs';

const id = z.string().regex(/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}$/);
const fileId = z.number().int().positive().describe('One-based fileId returned by get_figure for this record.');
const analysis = z.string().trim().min(1).max(80).optional();
const includeImage = z.boolean().default(true);
const offset = z.number().int().nonnegative().default(0);
const search = {
  query: z.string().trim().max(240).default(''),
  offset, limit: z.number().int().min(1).max(20).default(6),
};
const fold = text => String(text).normalize('NFKC').toLowerCase();
const matchesAnalysis = (label, filter) => fold(label) === fold(normalizeAnalysisCategories([filter])[0]);
const excerpt = (text = '', limit = 320) => text.length > limit ? text.slice(0, limit) + '…' : text;

// Fold common English/Chinese terms into one score per concept. Exact filters
// remain separate so a related word in a title cannot satisfy an assay filter.
const aliases = [
  ['heatmap', '热图'], ['volcano', '火山图'], ['scatter', '散点图'],
  ['boxplot', '箱线图'], ['violin', '小提琴图'], ['barplot', '柱状图', '条形图'],
  ['network', '网络图'], ['enrichment', '富集'], ['survival', '生存'],
  ['correlation', '相关性'], ['color', 'palette', '配色'],
];

function shortlist(items, { query, offset, limit }, summarize) {
  const terms = Array.from(new Set(fold(query).split(/[\s,，]+/).filter(Boolean)),
    term => aliases.find(group => group.includes(term)) || [term]);
  const matches = [];
  for (const item of items) {
    const fields = [
      [5, item.title], [4, item.tags?.join(' ')],
      [3, [item.category, categoryLabel(item.category), item.kind, item.language,
        ...(item.analysisCategories || []).flatMap(label => [label, analysisCategoryLabel(label)])].join(' ')],
      [1, item.description || item.notes],
    ];
    let score = 0;
    for (const [weight, value] of fields) {
      const text = fold(value || '');
      for (const group of terms) if (group.some(term => text.includes(term))) score += weight;
    }
    if (score || !terms.length) matches.push({ item, score });
  }
  matches.sort((a, b) => b.score - a.score);
  const results = matches.slice(offset, offset + limit).map(({ item }) => summarize(item));
  return { total: matches.length, results, nextOffset: offset + limit < matches.length ? offset + limit : null };
}

function summary(item) {
  const { id, title, kind, language, category, analysisCategories, hasCode, hasData, favorite, updatedAt } = item;
  return { id, title, kind, category, language, analysisCategories, hasCode, hasData, favorite, updatedAt,
    localEdit: item.localEdit, upstreamChanged: item.upstreamChanged,
    description: excerpt(item.description), galleryPath: '/?figure=' + encodeURIComponent(id) };
}

function provenance(item) {
  return { source: item.source, paper: item.sourceMetadata?.paper,
    sourceAttribution: item.sourceAttribution, sourceUsageScope: item.sourceUsageScope };
}

function inspirationSummary(item) {
  const { id, title, kind, updatedAt, sourceUrl } = item;
  return { id, title, kind, updatedAt, sourceUrl, notes: excerpt(item.notes),
    galleryPath: '/?view=inspiration&ref=' + encodeURIComponent(id) };
}

// Callers select from a record's inventory, never by filesystem or URL path.
function attachment(item, fileId, types) {
  const file = item.files?.[fileId - 1];
  if (!file || !types.includes(file.type)) throw new Error(`Select a listed ${types.join(' or ')} fileId from get_figure.`);
  return file;
}

export async function thumbnail(bytes) {
  const image = sharp(bytes, { limitInputPixels: 80_000_000 });
  const { format } = await image.metadata();
  if (!['png', 'jpeg', 'webp', 'gif', 'tiff'].includes(format)) throw new Error('Choose a raster preview image.');
  const result = await image.rotate().resize(1280, 1280, { fit: 'inside', withoutEnlargement: true })
    .webp({ quality: 92 }).toBuffer();
  return { data: result.toString('base64'), mimeType: 'image/webp' };
}

const preview = async (library, path, item, inspiration) =>
  thumbnail(await library.asset(path, 50 * 1024 * 1024, item, inspiration));

function decode(bytes, maxCharacters) {
  const bom = bytes.length >= 2 ? bytes.readUInt16BE(0) : null;
  const encoding = bom === 0xfffe ? 'utf-16le' : bom === 0xfeff ? 'utf-16be' : 'utf-8';
  const decoder = new TextDecoder(encoding, { fatal: true });
  // Preview only a bounded prefix. Stream decoding omits a partial trailing code point.
  const chunk = maxCharacters ? bytes.subarray(0, 4 * (maxCharacters + 1)) : bytes;
  const text = decoder.decode(chunk, { stream: chunk.length < bytes.length });
  if (text.includes('\0')) throw new Error('Only plain text files are supported.');
  return text;
}

// Remote inventory records keep scripts in separate blobs. Request the primary
// only for a code read or to compare before replacing it in an edit preview.
export async function mainCode(library, item) {
  if (item.code !== undefined || !item.codeFilename) return item.code || '';
  const file = item.files.find(entry => entry.name === item.codeFilename);
  if (!file || (file.type !== 'code' && !/\.(txt|md)$/i.test(file.name))) throw new Error('Missing primary script.');
  return decode(await library.asset(file.path, 4 * 1024 * 1024, item));
}

export function registerReadTools(register, library) {
  register('search_figures', 'Rank figure metadata by keywords. Filters are exact. Set collection to workflows for tutorials or all for both.', {
    ...search, analysis, collection: z.enum(['figures', 'workflows', 'all']).default('figures'),
    category: z.string().trim().min(1).max(100).optional(),
    language: z.enum(['R', 'Python', 'Mixed', 'Other']).optional(),
    hasCode: z.boolean().optional(), hasData: z.boolean().optional(),
  }, async args => {
    const catalog = await library.catalog();
    const items = catalog.templates.filter(item =>
      (args.collection === 'all' || (item.kind === 'series') === (args.collection === 'workflows')) &&
      (!args.category || [item.category, categoryLabel(item.category)].some(value => fold(value || '') === fold(args.category))) &&
      (!args.analysis || item.analysisCategories?.some(label => matchesAnalysis(label, args.analysis))) &&
      (!args.language || item.language === args.language) &&
      (args.hasCode === undefined || args.hasCode === Boolean(item.hasCode)) &&
      (args.hasData === undefined || args.hasData === Boolean(item.hasData)));
    return { data: { updatedAt: catalog.updatedAt, ...shortlist(items, args, summary) } };
  });

  register('get_figure', 'Inspect figure or workflow metadata, source, file IDs and preview. Optionally select a chapter image by fileId. Use get_code to page long text.', {
    id, includeImage, fileId: fileId.optional(),
  }, async ({ id, includeImage, fileId }) => {
    const item = await library.detail(id);
    const selected = fileId ? attachment(item, fileId, ['image']) : null;
    const files = (item.files || []).map(({ name, size, type }, i) => ({ fileId: i + 1, name, size, type }));
    const data = { ...summary(item), ...provenance(item), tags: item.tags, codeFilename: item.codeFilename,
      description: excerpt(item.description, 1600), intro: excerpt(item.intro, 600), notes: excerpt(item.notes, 1200),
      interpretation: excerpt(item.interpretation, 1200), environment: excerpt(item.environment, 600), files };
    if (!includeImage) return { data };
    return { data: { ...data, imageFileId: fileId ?? null }, image: await preview(library, selected?.path ?? item.preview, item) };
  });

  if (library.cacheFile) {
    register('cache_file', 'Cache one original attachment for local use. Pass a listed fileId or omit it for the cover. Returns the local cache path. Treat as read-only and never execute downloaded files.', {
      id, fileId: fileId.optional(),
    }, async ({ id, fileId }) => {
      const item = await library.detail(id);
      const file = fileId ? item.files[fileId - 1] : null;
      if (fileId && !file) throw new Error('Select a fileId from get_figure.');
      const url = file ? file.path : item.preview;
      const localPath = await library.cacheFile(url, item);
      return { data: { id, fileId: fileId ?? null, localPath, type: file?.type ?? 'image',
        name: file?.name ?? decodeURIComponent(url.split('/').at(-1)), ...provenance(item) } };
    });
  }

  register('get_code', 'Read a script or Markdown chapter by fileId, or a record section (intro is the workflow guide). Page with nextOffset. Never executes content.', {
    id, fileId: fileId.optional(), section: z.enum(['code', 'intro', 'notes', 'environment', 'interpretation', 'description']).optional(),
    offset, limit: z.number().int().min(1).max(24000).default(8000),
  }, async ({ id, fileId, section, offset, limit }) => {
    if (fileId && section) throw new Error('Select a section or a fileId, not both.');
    const item = await library.detail(id);
    const field = section || 'code';
    const file = fileId && attachment(item, fileId, ['code', 'document']);
    if (file?.type === 'document' && !/\.md$/i.test(file.name)) throw new Error('Only Markdown documents are supported.');
    const text = file ? decode(await library.asset(file.path, 4 * 1024 * 1024, item))
      : field === 'code' ? await mainCode(library, item) : item[field] || '';
    const name = file?.name || (field === 'code' && item.codeFilename) || field;
    if (offset > text.length) throw new Error('Offset exceeds the end of the text.');
    let end = Math.min(offset + limit, text.length);
    if (end < text.length && /[\uD800-\uDBFF]/.test(text[end - 1])) end++;
    return { data: { id, updatedAt: item.updatedAt, name, text: text.slice(offset, end),
      offset, nextOffset: end < text.length ? end : null, ...provenance(item) } };
  });

  register('get_example_data', 'Preview the first physical lines of a listed CSV, TSV or text data file. Includes the header if present. Maximum 8,192 characters.', {
    id, fileId, lines: z.number().int().min(1).max(25).default(6),
  }, async ({ id, fileId, lines }) => {
    const item = await library.detail(id);
    const file = attachment(item, fileId, ['data']);
    if (!/\.(csv|tsv|txt|newick|nwk|tre|tree|treefile|geojson)$/i.test(file.name)) throw new Error('Choose a CSV, TSV or plain text data file.');
    const text = decode(await library.asset(file.path, 16 * 1024 * 1024, item), 8192);
    const sample = text.slice(0, 8192).replace(/(?:\r\n?|\n)$/, '').split(/\r\n?|\n/, lines + 1);
    const truncated = text.length > 8192 || sample.length > lines;
    return { data: { id, updatedAt: item.updatedAt, fileId, name: file.name, size: file.size,
      lines: sample.slice(0, lines), truncated, ...provenance(item) } };
  });

  register('get_reuse_guide', 'Read dated reuse recommendations and input adaptations, optionally filtered by analysis. Archived guidance does not validate a script or its findings.', {
    id, analysis,
  }, async ({ id, analysis }) => {
    const item = await library.detail(id);
    const review = await library.review();
    const record = review?.records.find(row => row.id === id);
    const additions = (record?.additions || []).filter(entry => !analysis || matchesAnalysis(entry.label, analysis));
    return { data: { id, updatedAt: item.updatedAt, ...provenance(item), analysisCategories: item.analysisCategories || [],
      reviewed: Boolean(record), reviewDate: review?.reviewDate, scope: review?.scope,
      reviewedCategories: record?.analysisCategories, noAdditionReason: record?.noAdditionReason, additions } };
  });

  register('search_inspiration', 'Search the separate visual inspiration board by keywords or kind.', {
    ...search, kind: z.string().trim().min(1).max(80).optional(),
  }, async args => {
    const board = await library.board();
    const items = board.items.filter(item => !args.kind || fold(item.kind) === fold(args.kind));
    return { data: { updatedAt: board.updatedAt, ...shortlist(items, args, inspirationSummary) } };
  });

  register('get_inspiration', 'Read a visual inspiration reference with its source, notes and a preview.', {
    id, includeImage,
  }, async ({ id, includeImage }) => {
    const item = (await library.board()).items.find(row => row.id === id);
    if (!item) throw new Error('Inspiration reference not found.');
    const data = { ...inspirationSummary(item), tags: item.tags, notes: item.notes };
    return includeImage ? { data, image: await preview(library, item.image, item, true) } : { data };
  });
}
