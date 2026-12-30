import { AsyncLocalStorage } from 'node:async_hooks';
import { mkdir } from 'node:fs/promises';
import { createCache } from './cache.mjs';
import { rejectLinks, safeId } from './core/store.mjs';

const metadata = id => 'library/metadata/' + safeId(id) + '.json';
const maxJson = 16 * 1024 * 1024;

function assetPath(url, owner, inspiration = false) {
  const prefix = inspiration ? '/library/inspiration/' : '/library/assets/';
  const start = prefix + safeId(owner) + '/';
  if (typeof url !== 'string' || !url.startsWith(start)) throw new Error('Invalid asset reference.');
  const parts = url.slice(start.length).split('/').map(decodeURIComponent);
  if (parts.some(part => !part || part.startsWith('.') || /[/\\\0]/.test(part))) {
    throw new Error('Invalid asset path.');
  }
  return start.slice(1) + parts.join('/');
}

// Each call sees one commit, even if another client refreshes during a preview.
// Saved changes live in their own store; a cache reset never touches them.
export function githubLibrary({ cacheDir, editsDir, api }, local, store) {
  const cache = createCache(cacheDir, api);
  const scope = new AsyncLocalStorage();
  const current = () => scope.getStore();
  const readJson = async name => JSON.parse(await cache.read(current().files.get(name), maxJson));

  function remoteEntry(url, item, inspiration) {
    const { files, sync } = current();
    const name = assetPath(url, item.id, inspiration);
    if (!sync.localEdit) return files.get(name);
    const base = item.remoteBase;
    if (!base || (item.code !== undefined && url === '/library/assets/' + item.id + '/' + item.codeFilename)) {
      return null;
    }
    return base.assets[name];
  }

  function changed(item) {
    return item.remoteSha !== current().versions.get(item.id);
  }

  return {
    async run(name, handler) {
      const state = await cache.snapshot(name === 'sync_catalog' || name === 'apply_change');
      const sync = { ...state.sync };
      return scope.run({ ...state, sync }, async () => {
        const result = await handler();
        result.data.sync = sync;
        return result;
      });
    },
    async catalog() {
      const { catalog } = current();
      const saved = await local.catalog();
      if (!saved.templates.length) return catalog;
      const ids = new Set(saved.templates.map(item => item.id));
      return {
        updatedAt: [catalog.updatedAt, saved.updatedAt].sort().at(-1),
        templates: [
          ...saved.templates.map(item => ({ ...item, localEdit: true, upstreamChanged: changed(item) })),
          ...catalog.templates.filter(item => !ids.has(item.id)),
        ],
      };
    },
    async detail(id) {
      const { catalog, sync } = current();
      const saved = (await local.catalog()).templates.find(row => row.id === id);
      if (saved) {
        sync.localEdit = true;
        sync.upstreamChanged = changed(saved);
        return store.readDetail(id);
      }
      const row = catalog.templates.find(item => item.id === id);
      if (!row) throw new Error('Figure or workflow not found.');
      const item = await readJson(metadata(id));
      if (item.id !== id || item.updatedAt !== row.updatedAt || !Array.isArray(item.files)) {
        throw new Error('Figure metadata does not match the catalog.');
      }
      return item;
    },
    async asset(url, limit, item, inspiration = false) {
      const entry = remoteEntry(url, item, inspiration);
      return entry === null ? local.asset(url, limit) : cache.read(entry, limit);
    },
    async cacheFile(url, item) {
      const limit = 50 * 1024 * 1024;
      const entry = remoteEntry(url, item, false);
      return entry === null ? cache.copyLocal(await local.asset(url, limit)) : cache.filePath(entry, limit);
    },
    async board() {
      const name = 'library/inspiration.json';
      return current().files.has(name) ? readJson(name) : { items: [] };
    },
    async review() {
      const latest = [...current().files.keys()].filter(name => /^docs\/analysis-reuse-review-\d{4}-\d{2}-\d{2}\.json$/.test(name)).sort().at(-1);
      return latest ? readJson(latest) : null;
    },
    async createTemplate(body) {
      await rejectLinks(editsDir);
      await mkdir(editsDir, { recursive: true, mode: 0o700 });
      return store.createTemplate(body);
    },
    preparePatch(item, changes) {
      const { id, updatedAt } = item;
      const { files, sync } = current();
      if (sync.localEdit) return () => store.patchTemplate(id, changes, updatedAt);
      // Pin original file versions without downloading their contents. A later
      // upstream edit must never silently replace a local draft's attachments.
      const sha = current().versions.get(id);
      const assets = Object.create(null);
      for (const url of [item.preview, ...item.files.map(file => file.path)]) {
        const name = assetPath(url, id);
        if (!files.has(name)) throw new Error('Missing upstream asset. Check the collection before editing.');
        assets[name] = files.get(name);
      }
      return async () => {
        const state = current();
        if (state.sync.stale || sha !== state.versions.get(id)) {
          throw new Error('The upstream record changed or could not be verified. Refresh before editing.');
        }
        await rejectLinks(editsDir);
        await mkdir(editsDir, { recursive: true, mode: 0o700 });
        return store.patchTemplate(id, changes, updatedAt, { ...item, remoteBase: { sha, assets } });
      };
    },
  };
}
