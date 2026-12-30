import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { createCache } from '../cache.mjs';

async function fixture(t) {
  const root = await mkdtemp(join(tmpdir(), 'plotbook-cache-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const blobs = new Map();
  function file(path, text) {
    const bytes = Buffer.from(text);
    const sha = createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
    blobs.set(sha, bytes);
    return { path, sha, size: bytes.length, mode: '100644', type: 'blob' };
  }
  const catalog = file('library/catalog.json', JSON.stringify({ version: 1, templates: [{ id: 'sample' }] }));
  const metadata = file('library/metadata/sample.json', '{"id":"sample"}');
  const script = file('library/assets/sample/plot.R', '# example');
  const calls = { heads: 0, trees: 0, downloads: [] };
  const api = {
    revision: '1'.repeat(40), entries: [catalog, metadata, script],
    async head() { calls.heads++; return this.revision; },
    async tree() { calls.trees++; return this.entries; },
    async blob(sha) { calls.downloads.push(sha); return blobs.get(sha); },
  };
  const cacheDir = join(root, 'cache');
  return { root, cacheDir, api, calls, blobs, catalog, metadata, script, file, cache: createCache(cacheDir, api) };
}

test('each session checks once and reuses verified downloads across sessions', async t => {
  const { cache, cacheDir, api, calls, catalog, script } = await fixture(t);
  const [first] = await Promise.all([cache.snapshot(), cache.snapshot()]);
  assert.deepEqual(calls, { heads: 1, trees: 1, downloads: [catalog.sha] });
  api.revision = '2'.repeat(40);
  const other = createCache(cacheDir, api);
  const next = await other.snapshot();
  assert.equal(next.sync.revision, api.revision);
  assert.equal((await cache.snapshot()).sync.revision, first.sync.revision);
  assert.deepEqual(calls, { heads: 2, trees: 2, downloads: [catalog.sha] });
  assert.equal((await cache.snapshot(true)).sync.revision, api.revision);
  assert.deepEqual(calls, { heads: 3, trees: 2, downloads: [catalog.sha] });
  const entry = next.files.get(script.path);
  await Promise.all([cache.read(entry, 32), cache.read(entry, 32)]);
  await other.read(entry, 32);
  assert.deepEqual(calls.downloads, [catalog.sha, script.sha]);
});

test('changing only an attachment updates its record version and keeps both snapshots readable', async t => {
  const { cache, api, file, script, catalog, metadata } = await fixture(t);
  const first = await cache.snapshot();
  api.revision = '2'.repeat(40);
  api.entries = [catalog, metadata, file(script.path, '# revised')];
  const next = await cache.snapshot(true);
  assert.notEqual(next.versions.get('sample'), first.versions.get('sample'));
  assert.equal(String(await cache.read(first.files.get(script.path), 32)), '# example');
  assert.equal(String(await cache.read(next.files.get(script.path), 32)), '# revised');
});

test('bad downloads are discarded and corrupt local objects are fetched again', async t => {
  const { cache, cacheDir, blobs, script, calls } = await fixture(t);
  await cache.snapshot();
  const objects = join(cacheDir, 'objects');
  const original = blobs.get(script.sha);
  const corrupt = Buffer.alloc(script.size);
  blobs.set(script.sha, corrupt);
  await assert.rejects(cache.read(script, 32), /integrity/);
  assert.ok(!(await readdir(objects)).includes(script.sha));
  blobs.set(script.sha, original);
  await cache.read(script, 32);
  await writeFile(join(objects, script.sha), corrupt);
  assert.deepEqual(await cache.read(script, 32), original);
  assert.equal(calls.downloads.filter(sha => sha === script.sha).length, 3);
});

test('offline restarts use verified cached files and report stale results and misses', async t => {
  t.mock.timers.enable({ apis: ['Date'], now: Date.now() });
  const { cache, cacheDir, script, metadata, api } = await fixture(t);
  const first = await cache.snapshot();
  const bytes = await cache.read(script, 32);
  const offline = async () => { throw new Error('offline'); };
  const connection = { head: offline, blob: offline };
  const restarted = createCache(cacheDir, connection);
  assert.deepEqual((await restarted.snapshot()).sync, { ...first.sync, stale: true });
  assert.deepEqual(await restarted.read(script, 32), bytes);
  await assert.rejects(restarted.read(metadata, 32), /not cached/);
  Object.assign(connection, api);
  t.mock.timers.tick(24 * 60 * 60 * 1000);
  assert.equal((await restarted.snapshot()).sync.stale, true);
  assert.equal((await restarted.snapshot(true)).sync.stale, false);
});

test('a damaged index is rebuilt even on an unchanged revision', async t => {
  const { cache, cacheDir, api, calls } = await fixture(t);
  await cache.snapshot();
  const index = join(cacheDir, 'index.json');
  const saved = JSON.parse(await readFile(index));
  await writeFile(index, JSON.stringify({ ...saved, files: [] }));
  assert.equal((await createCache(cacheDir, api).snapshot()).sync.stale, false);
  assert.equal(calls.trees, 2);
});

test('incomplete upstream metadata cannot replace a working snapshot', async t => {
  const { cache, cacheDir, api, catalog } = await fixture(t);
  const first = await cache.snapshot();
  api.revision = '2'.repeat(40);
  api.entries = [catalog];
  assert.equal((await cache.snapshot(true)).sync.stale, true);
  assert.equal(JSON.parse(await readFile(join(cacheDir, 'index.json'))).revision, first.sync.revision);
});

test('size limits and symlinks block reads before fetching an object', async t => {
  const { cache, cacheDir, root, calls, catalog, script } = await fixture(t);
  await cache.snapshot();
  await assert.rejects(cache.read(script, script.size - 1), /size limit/);
  const target = join(root, 'private');
  await writeFile(target, 'unchanged');
  await symlink(target, join(cacheDir, 'objects', script.sha));
  await assert.rejects(cache.read(script, 32), /without links/);
  assert.equal(await readFile(target, 'utf8'), 'unchanged');
  assert.deepEqual(calls.downloads, [catalog.sha]);
});
