/** File-backed Plotbook records shared by the editor and the MCP server.
 * The host chooses the library directory. No web server or checkout is required.
 */
import path from 'node:path';
import { promises as fs } from 'node:fs';
import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { normalizeAnalysisCategories } from './analysis-categories.mjs';

export const MAX_UPLOAD = 50 * 1024 * 1024;
export const MAX_BODY = Math.ceil(MAX_UPLOAD * 4 / 3) + 4 * 1024 * 1024;
const ID = /^[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}$/;
const LANGUAGES = new Set(['R', 'Python', 'Mixed', 'Other']);
const COLLECTION_KINDS = { figures: 'template', workflows: 'series' };
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/plain; charset=utf-8', '.r': 'text/plain; charset=utf-8',
  '.py': 'text/plain; charset=utf-8', '.csv': 'text/csv; charset=utf-8',
  '.tsv': 'text/tab-separated-values; charset=utf-8', '.pdf': 'application/pdf',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml',
  '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf', '.ico': 'image/x-icon',
};
export const IMAGE_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp', 'image/gif']);
const INSPIRATION_KINDS = ['logo', 'cover', 'website', 'poster', 'color', 'typography', 'illustration', 'product', 'other'];

function attachmentType(name) {
  const ext = path.extname(name).toLowerCase();
  if (['.r', '.py', '.rmd', '.qmd', '.ipynb', '.jl', '.m', '.rnw', '.sql', '.sh', '.js', '.ts'].includes(ext)) return 'code';
  if (['.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg', '.tif', '.tiff'].includes(ext)) return 'image';
  if (['.md', '.pdf', '.doc', '.docx', '.rtf', '.html'].includes(ext)) return 'document';
  return 'data';
}

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

const isInside = (root, target) => target === root || target.startsWith(root + path.sep);
export const mimeFor = name => MIME[path.extname(name).toLowerCase()] || 'application/octet-stream';

export function safeId(id) {
  if (!ID.test(id)) throw new ApiError(400, 'Invalid template identifier.');
  return id;
}

function stringField(value, name, max = 1000, fallback = '') {
  if (value === undefined) return fallback;
  if (typeof value !== 'string' || value.length > max) throw new ApiError(400, `${name} must be text of at most ${max.toLocaleString()} characters.`);
  return value;
}

function filename(value) {
  if (typeof value !== 'string' || !value || value.length > 180 || /[\x00-\x1f\x7f/\\]/.test(value) || value === '.' || value === '..' || value.startsWith('.')) {
    throw new ApiError(400, 'Files need a plain filename without folders or control characters.');
  }
  return value.normalize('NFC');
}

function tagsField(value) {
  if (value === undefined) return [];
  if (!Array.isArray(value) || value.length > 30) throw new ApiError(400, 'Provide at most 30 tags.');
  return [...new Set(value.map(t => stringField(t, 'Each tag', 80).trim()).filter(Boolean))];
}

function urlField(value) {
  const url = stringField(value, 'Source URL', 2000).trim();
  if (url) {
    try {
      const parsed = new URL(url);
      if (!['http:', 'https:'].includes(parsed.protocol) || parsed.username || parsed.password) throw new Error();
    } catch { throw new ApiError(400, 'Source URL must be an HTTP or HTTPS address without credentials.'); }
  }
  return url;
}

function sourceField(value) {
  if (value === undefined) return { name: 'Personal collection', url: '', license: '' };
  if (!value || Array.isArray(value) || typeof value !== 'object') throw new ApiError(400, 'Source must be an object.');
  const url = urlField(value.url);
  return { name: stringField(value.name, 'Source name', 200, 'Personal collection'), url, license: stringField(value.license, 'Source license', 2000) };
}

/** Inspiration references: an image plus a title, kind, optional link, tags and notes. */
function inspirationFields(body, partial = false) {
  if (!body || Array.isArray(body) || typeof body !== 'object') throw new ApiError(400, 'The request must be a JSON object.');
  const fields = {};
  if (!partial || Object.hasOwn(body, 'title')) {
    fields.title = stringField(body.title, 'title', 300).trim();
    if (!fields.title) throw new ApiError(400, 'A title is required.');
  }
  if (!partial || Object.hasOwn(body, 'kind')) {
    fields.kind = body.kind || 'other';
    if (!INSPIRATION_KINDS.includes(fields.kind)) throw new ApiError(400, `Kind must be one of: ${INSPIRATION_KINDS.join(', ')}.`);
  }
  if (!partial || Object.hasOwn(body, 'tags')) fields.tags = tagsField(body.tags);
  if (!partial || Object.hasOwn(body, 'notes')) fields.notes = stringField(body.notes, 'notes', 20000);
  if (!partial || Object.hasOwn(body, 'sourceUrl')) fields.sourceUrl = urlField(body.sourceUrl);
  return fields;
}

function dimension(value) {
  if (value === undefined || value === null) return undefined;
  if (!Number.isInteger(value) || value < 1 || value > 50000) throw new ApiError(400, 'Image width and height must be whole pixel counts.');
  return value;
}

function decodeUpload(value, preview = false) {
  if (!value || Array.isArray(value) || typeof value !== 'object') throw new ApiError(400, 'Each upload must include name, mime, and base64.');
  const name = filename(value.name);
  if (typeof value.base64 !== 'string' || value.base64.length > MAX_BODY || value.base64.length % 4 !== 0 || /[^A-Za-z0-9+/=]/.test(value.base64)) {
    throw new ApiError(400, `Invalid base64 content in ${name}.`);
  }
  const bytes = Buffer.from(value.base64, 'base64');
  if (bytes.toString('base64') !== value.base64) throw new ApiError(400, `Invalid base64 content in ${name}.`);
  if (!bytes.length) throw new ApiError(400, `${name} is empty.`);
  const mime = (stringField(value.mime, 'File type', 150) || mimeFor(name)).split(';')[0].toLowerCase();
  if (preview) {
    let detected = '';
    if (bytes.length >= 8 && bytes.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) detected = 'image/png';
    else if (bytes.length >= 3 && bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255) detected = 'image/jpeg';
    else if (bytes.subarray(0, 6).toString() === 'GIF87a' || bytes.subarray(0, 6).toString() === 'GIF89a') detected = 'image/gif';
    else if (bytes.length >= 12 && bytes.subarray(0, 4).toString() === 'RIFF' && bytes.subarray(8, 12).toString() === 'WEBP') detected = 'image/webp';
    if (!IMAGE_TYPES.has(mime) || detected !== mime) throw new ApiError(400, 'Preview must be a PNG, JPEG, WebP, or GIF image.');
    return { name, bytes, mime, ext: { 'image/png': '.png', 'image/jpeg': '.jpg', 'image/webp': '.webp', 'image/gif': '.gif' }[mime] };
  }
  return { name, bytes, mime };
}

function metadata(body, partial = false) {
  if (!body || Array.isArray(body) || typeof body !== 'object') throw new ApiError(400, 'The request must be a JSON object.');
  const fields = {};
  if (!partial || Object.hasOwn(body, 'collection')) {
    const collection = body.collection === undefined ? 'figures' : body.collection;
    if (typeof collection !== 'string' || !Object.hasOwn(COLLECTION_KINDS, collection)) throw new ApiError(400, 'Collection must be figures or workflows.');
    fields.kind = COLLECTION_KINDS[collection];
  }
  for (const [key, limit] of Object.entries({ title: 300, category: 100, description: 10000, intro: 200000, notes: 200000, code: 2_000_000 })) {
    if (!partial || Object.hasOwn(body, key)) fields[key] = stringField(body[key], key, limit);
  }
  if ('title' in fields) {
    fields.title = fields.title.trim();
    if (!fields.title) throw new ApiError(400, 'A title is required.');
  }
  if ('category' in fields) fields.category = fields.category.trim() || (!partial && fields.kind === 'series' ? 'Analysis workflows' : 'Uncategorized');
  if (!partial || Object.hasOwn(body, 'tags')) fields.tags = tagsField(body.tags);
  if (!partial || Object.hasOwn(body, 'analysisCategories')) {
    try { fields.analysisCategories = normalizeAnalysisCategories(body.analysisCategories); }
    catch (error) { throw new ApiError(400, error.message); }
  }
  if (!partial || Object.hasOwn(body, 'language')) {
    fields.language = body.language || 'Other';
    if (!LANGUAGES.has(fields.language)) throw new ApiError(400, 'Language must be R, Python, Mixed, or Other.');
  }
  if (Object.hasOwn(body, 'favorite')) {
    if (typeof body.favorite !== 'boolean') throw new ApiError(400, 'favorite must be true or false.');
    fields.favorite = body.favorite;
  }
  return fields;
}

/** Every check a new figure or workflow must pass, with nothing written. Shared by create and validate. */
function prepareTemplate(body) {
  const fields = metadata(body);
  if (!body.preview) throw new ApiError(400, 'Add a preview image for the gallery.');
  const preview = decodeUpload(body.preview, true);
  if (body.files !== undefined && (!Array.isArray(body.files) || body.files.length > 100)) throw new ApiError(400, 'Attach at most 100 files.');
  const files = (body.files || []).map(f => decodeUpload(f));
  const names = files.map(f => f.name.toLocaleLowerCase('en'));
  if (new Set(names).size !== names.length) throw new ApiError(400, 'Attachment filenames must be unique.');
  if (preview.bytes.length + files.reduce((total, f) => total + f.bytes.length, 0) + Buffer.byteLength(fields.code) + Buffer.byteLength(fields.intro) > MAX_UPLOAD) throw new ApiError(413, 'Uploads may total at most 50 MB.');
  return { fields, preview, files, source: sourceField(body.source) };
}

/** Every check a new inspiration reference must pass, with nothing written. */
function prepareInspiration(body) {
  const fields = inspirationFields(body);
  if (!body.image) throw new ApiError(400, 'Add an image for this reference.');
  const image = decodeUpload(body.image, true);
  if (image.bytes.length > MAX_UPLOAD) throw new ApiError(413, 'Images may be at most 50 MB.');
  return { fields, image, width: dimension(body.width), height: dimension(body.height) };
}

const uploadSummary = file => ({ name: file.name, mime: file.mime, size: file.bytes.length });
// Dry runs: the same validation as creating, returning what would be stored. Nothing is written.
export function validateTemplate(body) {
  const { fields, preview, files, source } = prepareTemplate(body);
  return { valid: true, ...fields, code: fields.code ? `${Buffer.byteLength(fields.code)} bytes` : '', source, preview: uploadSummary(preview), files: files.map(file => ({ ...uploadSummary(file), type: attachmentType(file.name) })) };
}
export function validatePatch(body) {
  const fields = metadata(body, true);
  if (!Object.keys(fields).length) throw new ApiError(400, 'No editable fields were provided.');
  return fields;
}
export function validateInspiration(body) {
  const { fields, image, width, height } = prepareInspiration(body);
  return { valid: true, ...fields, image: uploadSummary(image), ...(width && height ? { width, height } : {}) };
}

function pick(record, keys) {
  return Object.fromEntries(keys.filter(k => record[k] !== undefined).map(k => [k, record[k]]));
}

function summary(detail) {
  return pick(detail, ['id', 'title', 'category', 'analysisCategories', 'tags', 'language', 'kind', 'description', 'preview', 'source', 'createdAt', 'updatedAt', 'fileCount', 'hasCode', 'hasData', 'favorite']);
}

/** A figure's inventory and attribution can be read independently of its script. */
export function figureMetadata(detail) {
  const item = { ...summary(detail), ...pick(detail, [
    'codeFilename', 'intro', 'notes', 'interpretation', 'environment', 'sourceAttribution', 'sourceUsageScope',
  ]) };
  if (detail.sourceMetadata?.paper != null) item.sourceMetadata = { paper: detail.sourceMetadata.paper };
  item.files = (detail.files || []).map(file => pick(file, ['name', 'type', 'path', 'size']));
  return item;
}

const jsonText = value => JSON.stringify(value, null, 2) + '\n';
const atomicJson = (file, value) => atomicBytes(file, jsonText(value));

async function atomicBytes(file, bytes) {
  await fs.mkdir(path.dirname(file), { recursive: true });
  const temp = `${file}.${randomUUID()}.tmp`;
  try { await fs.writeFile(temp, bytes); await fs.rename(temp, file); }
  catch (error) { await fs.rm(temp, { force: true }); throw error; }
}

export async function safeFile(root, relative) {
  if (!relative || relative.includes('\0') || relative.includes('\\') || relative.split('/').some(s => s === '..' || s.startsWith('.'))) throw new ApiError(404, 'File not found.');
  const resolved = path.resolve(root, relative);
  if (!isInside(root, resolved)) throw new ApiError(404, 'File not found.');
  let real;
  try { real = await fs.realpath(resolved); }
  catch (error) { if (error.code === 'ENOENT' || error.code === 'ENOTDIR') throw new ApiError(404, 'File not found.'); throw error; }
  const rootReal = await fs.realpath(root);
  if (real !== path.resolve(rootReal, relative)) throw new ApiError(404, 'File not found.');
  const stat = await fs.stat(real);
  if (!stat.isFile() || stat.nlink > 1) throw new ApiError(404, 'File not found.');
  return { real, stat };
}

async function statIfPresent(file) {
  return fs.lstat(file).catch(error => {
    if (error.code !== 'ENOENT') throw error;
  });
}

// Check each library directory before descending into it, including paths that
// may not exist yet in a fresh editor. The configured parent is trusted.
export async function rejectLinks(...paths) {
  for (const file of paths) {
    const stat = await statIfPresent(file);
    if (stat && !stat.isDirectory() && (!stat.isFile() || stat.nlink > 1)) {
      throw new ApiError(400, 'Expected an ordinary library file or directory without links.');
    }
  }
}

// The editor, CLI and MCP may all be writing the same catalog from different processes.
async function withWriteLock(dataDir, operation) {
  await fs.mkdir(dataDir, { recursive: true });
  await rejectLinks(dataDir);
  const lock = path.join(dataDir, '.tmp-write-lock');
  for (let attempt = 0; ; attempt++) {
    try { await fs.mkdir(lock); break; }
    catch (error) {
      if (error.code !== 'EEXIST') throw error;
      if (attempt >= 100) throw new ApiError(409, 'Plotbook is busy. Retry later. Remove .tmp-write-lock only after confirming no writer is active.');
      await delay(25);
    }
  }
  try { return await operation(); }
  finally { await fs.rmdir(lock); }
}

export function createStore({ dataDir } = {}) {
  if (typeof dataDir !== 'string' || !dataDir.trim()) throw new TypeError('A Plotbook library directory is required.');
  dataDir = path.resolve(dataDir);
  let queue = Promise.resolve();
  const writer = fn => (...args) => {
    const work = queue.then(() => withWriteLock(dataDir, () => fn(...args)));
    queue = work.catch(() => {});
    return work;
  };
  const templatesDir = path.join(dataDir, 'templates');
  const assetsDir = path.join(dataDir, 'assets');
  const metadataDir = path.join(dataDir, 'metadata');
  const catalogPath = path.join(dataDir, 'catalog.json');
  const detailPath = id => path.join(templatesDir, `${safeId(id)}.json`);
  const inspirationPath = path.join(dataDir, 'inspiration.json');
  const inspirationDir = path.join(dataDir, 'inspiration');

  async function readCatalog() {
    await rejectLinks(dataDir, catalogPath);
    try { return JSON.parse(await fs.readFile(catalogPath, 'utf8')); }
    catch (error) { if (error.code === 'ENOENT') return { version: 1, updatedAt: null, templates: [] }; throw error; }
  }

  async function readDetail(id) {
    await rejectLinks(dataDir, templatesDir, detailPath(id));
    try {
      const detail = JSON.parse(await fs.readFile(detailPath(id), 'utf8'));
      if (detail.id !== id) throw new ApiError(409, 'Template ID does not match its record.');
      return detail;
    } catch (error) { if (error.code === 'ENOENT') throw new ApiError(404, 'Figure not found.'); throw error; }
  }

  // Existing libraries opt in by creating metadata/. Check both paths before
  // writing any assets or details for this edit.
  async function metadataPath(id, optIn = false) {
    const stat = await statIfPresent(metadataDir);
    if (!stat && !optIn) return;
    if (stat && !stat.isDirectory()) throw new ApiError(400, 'Expected a metadata directory without links.');
    const file = path.join(metadataDir, `${safeId(id)}.json`);
    const existing = await statIfPresent(file);
    if (existing && (!existing.isFile() || existing.nlink > 1)) {
      throw new ApiError(400, 'Expected a metadata file without links.');
    }
    return file;
  }

  async function rebuildMetadata() {
    if (!await statIfPresent(catalogPath)) throw new ApiError(404, 'A catalog is required to index metadata.');
    const catalog = await readCatalog();
    if (catalog.version !== 1 || !Array.isArray(catalog.templates)) throw new ApiError(400, 'Unsupported catalog schema.');
    await rejectLinks(metadataDir);
    // Validate all inputs and output paths before opting in or replacing a file.
    const records = new Map();
    for (const { id } of catalog.templates) {
      if (typeof id !== 'string' || records.has(id)) throw new ApiError(400, 'Invalid or duplicate template ID.');
      const file = await metadataPath(id, true);
      records.set(id, { file, text: jsonText(figureMetadata(await readDetail(id))) });
    }
    await fs.mkdir(metadataDir, { recursive: true, mode: 0o700 });
    let changed = 0;
    for (const { file, text } of records.values()) {
      const current = await fs.readFile(file, 'utf8').catch(error => {
        if (error.code !== 'ENOENT') throw error;
      });
      if (current === text) continue;
      await atomicBytes(file, text);
      changed++;
    }
    return { total: records.size, changed };
  }

  async function updateCatalog(catalog, detail, metadata) {
    if (metadata) await atomicJson(metadata, figureMetadata(detail));
    const item = summary(detail);
    if (detail.remoteBase?.sha) item.remoteSha = detail.remoteBase.sha;
    const index = catalog.templates.findIndex(t => t.id === detail.id);
    if (index < 0) catalog.templates.unshift(item);
    else catalog.templates[index] = item;
    catalog.updatedAt = new Date().toISOString();
    await atomicJson(catalogPath, catalog);
  }

  async function createTemplate(body) {
    const { fields, preview, files, source } = prepareTemplate(body);
    const id = `${fields.kind === 'series' ? 'workflow' : 'fig'}-${randomUUID()}`;
    const now = new Date().toISOString();
    const stage = path.join(dataDir, `.staging-${id}`);
    const assets = path.join(assetsDir, id);
    await rejectLinks(templatesDir, assetsDir);
    const metadata = await metadataPath(id);
    const catalog = await readCatalog();
    const codeFilename = fields.language === 'Python' ? 'plot.py' : fields.language === 'R' ? 'plot.R' : 'plot.txt';
    const previewName = `cover${preview.ext}`;
    const detail = { ...fields, id, source, createdAt: now, updatedAt: now,
      preview: `/library/assets/${id}/${previewName}`, favorite: false, interpretation: '', environment: '',
      codeFilename: fields.code.trim() ? codeFilename : '',
      files: [], hasCode: Boolean(fields.code.trim()) || files.some(f => attachmentType(f.name) === 'code'), hasData: files.some(f => attachmentType(f.name) === 'data') };
    await fs.mkdir(stage, { recursive: true });
    let committed = false;
    try {
      await fs.writeFile(path.join(stage, previewName), preview.bytes);
      if (fields.code.trim()) {
        await fs.writeFile(path.join(stage, codeFilename), fields.code);
        detail.files.push({ name: codeFilename, path: `/library/assets/${id}/${codeFilename}`, size: Buffer.byteLength(fields.code), type: 'code' });
      }
      for (const file of files) {
        await fs.mkdir(path.join(stage, 'data'), { recursive: true });
        await fs.writeFile(path.join(stage, 'data', file.name), file.bytes);
        detail.files.push({ name: file.name, path: `/library/assets/${id}/data/${encodeURIComponent(file.name)}`, size: file.bytes.length, type: attachmentType(file.name) });
      }
      detail.fileCount = detail.files.length;
      await fs.mkdir(path.dirname(assets), { recursive: true });
      await fs.rename(stage, assets);
      await atomicJson(detailPath(id), detail);
      await updateCatalog(catalog, detail, metadata);
      committed = true;
      return detail;
    } finally {
      await fs.rm(stage, { recursive: true, force: true });
      if (!committed) {
        await fs.rm(assets, { recursive: true, force: true });
        await fs.rm(detailPath(id), { force: true });
        if (metadata) await fs.rm(metadata, { force: true });
      }
    }
  }

  async function patchTemplate(id, body, expectedUpdatedAt, base) {
    const fields = validatePatch(body);
    // A trusted remote detail can seed the first local edit only. Check for a
    // competing editor inside the same write lock as the catalog update.
    const local = await readDetail(id).catch(error => {
      if (base === undefined || error.status !== 404) throw error;
    });
    if (base !== undefined && (local || typeof id !== 'string' || base?.id !== id || !expectedUpdatedAt)) {
      throw new ApiError(409, 'This record changed. Read it again before updating.');
    }
    const original = local ?? base;
    if (expectedUpdatedAt !== undefined && original.updatedAt !== expectedUpdatedAt) {
      throw new ApiError(409, 'This record changed. Read it again before updating.');
    }
    const catalog = await readCatalog();
    if (base !== undefined && catalog.templates.some(item => item.id === id)) {
      throw new ApiError(409, 'The local record is missing. Check the library before updating.');
    }
    const metadata = await metadataPath(id);
    const next = Math.max(Date.now(), (Date.parse(original.updatedAt) || 0) + 1);
    const detail = { ...original, ...fields, updatedAt: new Date(next).toISOString() };
    if ('code' in fields) {
      // The editable copy is distinct from imported source files and provenance.
      const codeFilename = 'edited-' + (detail.language === 'Python' ? 'plot.py' : detail.language === 'R' ? 'plot.R' : 'plot.txt');
      const filePath = `/library/assets/${id}/${codeFilename}`;
      const target = path.join(assetsDir, id, codeFilename);
      await rejectLinks(assetsDir, path.dirname(target), target);
      await atomicBytes(target, fields.code);
      detail.codeFilename = codeFilename;
      detail.files = (detail.files || []).filter(f =>
        !(/^edited-plot\.(R|py|txt)$/.test(f.name) && f.path === `/library/assets/${id}/${f.name}`));
      detail.files.unshift({ name: codeFilename, path: filePath, size: Buffer.byteLength(fields.code), type: 'code' });
      detail.hasCode = Boolean(fields.code.trim()) || detail.files.some(f => f.type === 'code' && f.path !== filePath);
      detail.fileCount = detail.files.length;
    }
    await atomicJson(detailPath(id), detail);
    await updateCatalog(catalog, detail, metadata);
    return detail;
  }

  async function readInspiration() {
    await rejectLinks(dataDir, inspirationPath);
    try {
      const board = JSON.parse(await fs.readFile(inspirationPath, 'utf8'));
      if (!Array.isArray(board.items)) throw new Error('The inspiration board is not a list of items.');
      return board;
    } catch (error) { if (error.code === 'ENOENT') return { version: 1, updatedAt: null, items: [] }; throw error; }
  }

  async function writeInspiration(board) {
    board.updatedAt = new Date().toISOString();
    await atomicJson(inspirationPath, board);
  }

  async function createInspiration(body) {
    const { fields, image, width, height } = prepareInspiration(body);
    const id = `ins-${randomUUID()}`;
    const now = new Date().toISOString();
    const name = `image${image.ext}`;
    await rejectLinks(inspirationDir);
    const folder = path.join(inspirationDir, id);
    const item = { id, ...fields, image: `/library/inspiration/${id}/${name}`, ...(width && height ? { width, height } : {}), size: image.bytes.length, createdAt: now, updatedAt: now };
    let committed = false;
    try {
      await atomicBytes(path.join(folder, name), image.bytes);
      const board = await readInspiration();
      board.items.unshift(item);
      await writeInspiration(board);
      committed = true;
      return item;
    } finally {
      if (!committed) await fs.rm(folder, { recursive: true, force: true });
    }
  }

  async function patchInspiration(id, body) {
    const fields = inspirationFields(body, true);
    if (!Object.keys(fields).length) throw new ApiError(400, 'No editable fields were provided.');
    const board = await readInspiration();
    const index = board.items.findIndex(item => item.id === id);
    if (index < 0) throw new ApiError(404, 'Reference not found.');
    board.items[index] = { ...board.items[index], ...fields, updatedAt: new Date().toISOString() };
    await writeInspiration(board);
    return board.items[index];
  }

  async function deleteInspiration(id) {
    safeId(id);
    await rejectLinks(inspirationDir);
    const board = await readInspiration();
    const index = board.items.findIndex(item => item.id === id);
    if (index < 0) throw new ApiError(404, 'Reference not found.');
    board.items.splice(index, 1);
    await writeInspiration(board);
    await fs.rm(path.join(inspirationDir, id), { recursive: true, force: true });
  }

  return {
    readCatalog, readDetail, readInspiration,
    rebuildMetadata: writer(rebuildMetadata),
    createTemplate: writer(createTemplate), patchTemplate: writer(patchTemplate),
    createInspiration: writer(createInspiration), patchInspiration: writer(patchInspiration),
    deleteInspiration: writer(deleteInspiration),
  };
}
