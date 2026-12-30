import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { rejectLinks, safeId } from './core/store.mjs';
import { githubApi } from './github.mjs';

const shaPattern = /^[0-9a-f]{40}$/;
const catalogName = 'library/catalog.json';
const allowed = /^(?:library\/(?:catalog\.json|inspiration\.json|(?:metadata|assets|inspiration)\/.+)|docs\/analysis-reuse-review-\d{4}-\d{2}-\d{2}\.json)$/;
const validEntry = entry => typeof entry?.sha === 'string' && shaPattern.test(entry.sha)
  && Number.isSafeInteger(entry.size) && entry.size >= 0;

const checksum = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');

function fileIndex(tree) {
  const files = new Map();
  for (const entry of tree) {
    if (!allowed.test(entry.path) || entry.type !== 'blob' || !/^100(644|755)$/.test(entry.mode)) continue;
    if (!validEntry(entry) || files.has(entry.path)) throw new Error('Invalid GitHub file index.');
    files.set(entry.path, { sha: entry.sha, size: entry.size });
  }
  return files;
}

// Use the same object identity as Git. A partial or damaged download is never a cache hit.
function objectId(bytes) {
  return createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
}
function matches(bytes, { sha, size }) {
  return bytes?.length === size && objectId(bytes) === sha;
}

async function atomicWrite(file, bytes) {
  const temp = file + '.' + randomUUID() + '.tmp';
  try {
    await writeFile(temp, bytes, { mode: 0o600, flag: 'wx' });
    await rename(temp, file);
  } finally { await rm(temp, { force: true }); }
}

async function optionalFile(file) {
  await rejectLinks(file);
  try { return await readFile(file); }
  catch (error) { if (error.code !== 'ENOENT') throw error; }
}

export function createCache(cacheDir, api = githubApi()) {
  const objects = path.join(cacheDir, 'objects');
  const index = path.join(cacheDir, 'index.json');
  const pending = new Map();
  let active, refreshing;

  async function download(entry) {
    const file = path.join(objects, entry.sha);
    await rejectLinks(cacheDir, objects);
    const cached = await optionalFile(file);
    if (matches(cached, entry)) return cached;
    let bytes;
    try { bytes = await api.blob(entry.sha, entry.size); }
    catch { throw new Error('This Plotbook file is not cached. Check GitHub access and retry.'); }
    if (!matches(bytes, entry)) throw new Error('GitHub file integrity check failed.');
    await atomicWrite(file, bytes);
    return bytes;
  }

  async function read(entry, maxBytes) {
    if (!validEntry(entry)) throw new Error('File missing from the Plotbook index.');
    if (entry.size > maxBytes) throw new Error('File exceeds the tool size limit.');
    if (!pending.has(entry.sha)) {
      pending.set(entry.sha, download(entry).finally(() => pending.delete(entry.sha)));
    }
    return pending.get(entry.sha);
  }

  async function load(revision, files, checkedAt) {
    const catalog = JSON.parse(await read(files.get(catalogName), 16 * 1024 * 1024));
    const ids = new Set();
    if (catalog.version !== 1 || !Array.isArray(catalog.templates)) throw new Error('Invalid Plotbook catalog.');
    for (const { id } of catalog.templates) {
      if (typeof id !== 'string' || ids.has(id) || !files.has('library/metadata/' + safeId(id) + '.json')) {
        throw new Error('Incomplete Plotbook metadata. Check the private library index.');
      }
      ids.add(id);
    }
    // Track changes to any of a record's files, even when metadata is identical.
    const parts = new Map();
    for (const [name, entry] of files) {
      const id = /^library\/assets\/([^/]+)\//.exec(name)?.[1];
      if (!id) continue;
      if (!parts.has(id)) parts.set(id, []);
      parts.get(id).push([name, entry.sha]);
    }
    const versions = new Map(catalog.templates.map(({ id }) =>
      [id, checksum([files.get('library/metadata/' + id + '.json').sha, parts.get(id)])]));
    return { files, catalog, versions, sync: { revision, checkedAt, stale: false } };
  }

  // The manifest changes only after the new catalog passes validation. Previous
  // requests can continue using their own immutable map of paths to blob IDs.
  async function refresh() {
    await rejectLinks(cacheDir, objects, index);
    await mkdir(objects, { recursive: true, mode: 0o700 });
    let previous;
    const bytes = await optionalFile(index);
    if (bytes) {
      try {
        const saved = JSON.parse(bytes);
        if (shaPattern.test(saved.revision) && Array.isArray(saved.files) &&
            saved.digest === checksum([saved.revision, saved.files])) previous = saved;
      } catch { /* Rebuild a malformed manifest from GitHub. */ }
    }
    try {
      const revision = await api.head();
      const files = previous?.revision === revision ? new Map(previous.files) : fileIndex(await api.tree(revision));
      const checkedAt = new Date().toISOString();
      const next = await load(revision, files, checkedAt);
      const entries = [...files];
      await atomicWrite(index, JSON.stringify({ revision, checkedAt, files: entries, digest: checksum([revision, entries]) }));
      return next;
    } catch (error) {
      let fallback = active;
      if (previous && (!fallback || previous.checkedAt > fallback.sync.checkedAt)) {
        try { fallback = await load(previous.revision, new Map(previous.files), previous.checkedAt); }
        catch { /* Retain the last known valid snapshot, if any. */ }
      }
      if (!fallback) throw error;
      return { ...fallback, sync: { ...fallback.sync, stale: true } };
    }
  }

  async function snapshot(force = false) {
    // Each MCP server owns a session. Only manual sync and pre-save checks
    // refresh its catalog after the initial load, even on an offline fallback.
    if (!force && active) return active;
    refreshing ??= refresh().then(next => {
      active = next;
      return next;
    }).finally(() => { refreshing = undefined; });
    return refreshing;
  }

  async function filePath(entry, maxBytes) {
    await read(entry, maxBytes);
    return path.join(objects, entry.sha);
  }

  // Give callers a disposable copy of a locally edited asset as well. Never
  // expose the path to the user's writable original.
  async function copyLocal(bytes) {
    const sha = objectId(bytes);
    const file = path.join(objects, sha);
    await rejectLinks(cacheDir, objects);
    if (!matches(await optionalFile(file), { sha, size: bytes.length })) await atomicWrite(file, bytes);
    return file;
  }

  return { snapshot, read, filePath, copyLocal };
}
