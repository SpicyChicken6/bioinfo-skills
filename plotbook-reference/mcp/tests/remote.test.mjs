import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { InMemoryTransport } from '@modelcontextprotocol/sdk/inMemory.js';
import { createPlotbookMcp } from '../server.mjs';

const id = 'sample';
const updatedAt = '2025-01-01T00:00:00.000Z';
const preview = await sharp({ create: { width: 8, height: 8, channels: 3, background: 'red' } }).png().toBuffer();
const code = '# script';
const data = 'a,b\n1,2';
const row = { id, title: 'Sample', language: 'R', updatedAt, preview: '/library/assets/sample/cover.png' };
const metadata = { ...row, codeFilename: 'plot.R', files: [
  { type: 'code', name: 'plot.R', path: '/library/assets/sample/plot.R' },
  { type: 'data', name: 'a #%.csv', path: '/library/assets/sample/a%20%23%25.csv' },
] };

async function fixture(t) {
  const root = await mkdtemp(join(tmpdir(), 'plotbook-remote-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  const cacheDir = join(root, 'cache');
  const editsDir = join(root, 'edits');
  const all = new Map();
  const gets = [];
  let entries, revision = 0;
  function publish(changes = {}) {
    revision++;
    entries = Object.entries({
      'library/catalog.json': { version: 1, updatedAt, templates: [row] },
      'library/metadata/sample.json': metadata,
      'library/templates/sample.json': { ...metadata, code, sourceApiCode: 'unneeded' },
      'library/assets/sample/cover.png': preview,
      'library/assets/sample/plot.R': code,
      'library/assets/sample/a #%.csv': data,
      'library/inspiration.json': { items: [{ id: 'color', title: 'Blue', image: '/library/inspiration/color/p.png' }] },
      'library/inspiration/color/p.png': preview,
      'docs/analysis-reuse-review-2025-01-08.json': { reviewDate: 'then', records: [{ id }] },
      ...changes,
    }).map(([path, input]) => {
      const bytes = Buffer.isBuffer(input) ? input : Buffer.from(typeof input === 'string' ? input : JSON.stringify(input));
      const sha = createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
      if (!all.has(sha)) all.set(sha, { path, bytes });
      return { path, sha, size: bytes.length, mode: '100644', type: 'blob' };
    });
  }
  publish();
  const api = {
    head: t.mock.fn(async () => String(revision).padStart(40, '0')),
    tree: async () => entries,
    async blob(sha) { const entry = all.get(sha); gets.push(entry.path); return entry.bytes; },
  };
  const server = createPlotbookMcp({ github: true, cacheDir, editsDir, write: true, api });
  const [a, b] = InMemoryTransport.createLinkedPair();
  const client = new Client({ name: 'test', version: '1.0.0' });
  await server.connect(b);
  await client.connect(a);
  t.after(() => client.close());
  async function call(name, args = {}, failure) {
    const result = await client.callTool({ name, arguments: args });
    if (failure) {
      assert.ok(result.isError);
      assert.match(result.content[0].text, failure);
      return;
    }
    assert.ok(!result.isError, result.content[0].text);
    if (name === 'get_inspiration' || (name === 'get_figure' && args.includeImage !== false)) {
      assert.equal(result.content[1].type, 'image');
    }
    return result.structuredContent;
  }
  const edit = (changes, expectedUpdatedAt = updatedAt) => call('update_figure', { id, changes, expectedUpdatedAt });
  const save = ({ previewId }, failure) => call('apply_change', { previewId }, failure);
  return { call, gets, publish, root, cacheDir, edit, save, head: api.head };
}

test('MCP checks GitHub on first use, manual refresh and save even in a long session', async t => {
  t.mock.timers.enable({ apis: ['Date'], now: Date.now() });
  const { call, head, publish, edit, save } = await fixture(t);
  assert.equal(head.mock.callCount(), 0);
  const first = await call('search_figures');
  assert.equal(head.mock.callCount(), 1);
  publish({ 'library/assets/sample/plot.R': '# revised' });
  t.mock.timers.tick(86_400_000);
  assert.equal((await call('get_code', { id })).text, code);
  assert.equal(head.mock.callCount(), 1);
  const refreshed = await call('sync_catalog');
  assert.notEqual(refreshed.sync.revision, first.sync.revision);
  assert.equal(head.mock.callCount(), 2);
  assert.equal((await call('get_code', { id })).text, '# revised');
  const proposal = await edit({ title: 'Local' });
  assert.equal(head.mock.callCount(), 2);
  await save(proposal);
  assert.equal(head.mock.callCount(), 3);
});

test('MCP requests only selected content and reuses identical blobs across revisions and tools', async t => {
  const { call, gets, publish } = await fixture(t);
  assert.deepEqual(gets, []);
  assert.equal((await call('search_figures')).total, 1);
  await call('get_figure', { id: 'unknown' }, /not found/);
  assert.deepEqual(gets, ['library/catalog.json']);
  const info = await call('get_figure', { id, includeImage: false });
  assert.equal(info.files.length, 2);
  assert.equal(info.code, undefined);
  await call('get_figure', { id });
  assert.deepEqual(gets.slice(1), ['library/metadata/sample.json', 'library/assets/sample/cover.png']);
  assert.equal((await call('get_code', { id })).text, code);
  assert.equal((await call('get_code', { id, fileId: 1 })).text, code);
  assert.deepEqual((await call('get_example_data', { id, fileId: 2 })).lines, data.split('\n'));
  assert.deepEqual(gets.slice(3), ['library/assets/sample/plot.R', 'library/assets/sample/a #%.csv']);
  await call('search_inspiration');
  await call('get_inspiration', { id: 'color' });
  assert.equal((await call('get_reuse_guide', { id })).reviewDate, 'then');
  assert.deepEqual(gets.slice(5), ['library/inspiration.json', 'docs/analysis-reuse-review-2025-01-08.json']);
  publish({ 'library/assets/sample/plot.R': '# revised' });
  const refreshed = await call('sync_catalog');
  assert.notEqual(refreshed.sync.revision, info.sync.revision);
  assert.equal(gets.length, 7);
  assert.equal((await call('get_code', { id })).text, '# revised');
  assert.deepEqual(gets.slice(7), ['library/assets/sample/plot.R']);
});

test('remote drafts survive refresh and cache replacement, including pinned original files', async t => {
  const { call, edit, save, gets, publish, root, cacheDir } = await fixture(t);
  const proposal = await edit({ title: 'Local' });
  assert.deepEqual(await readdir(root), ['cache']);
  const saved = await save(proposal);
  assert.equal(saved.published, false);
  assert.deepEqual(gets, ['library/catalog.json', 'library/metadata/sample.json']);
  publish({ 'library/assets/sample/plot.R': '# changed' });
  await rm(cacheDir, { recursive: true });
  await call('sync_catalog');
  const results = await call('search_figures');
  assert.equal(results.total, 1);
  assert.equal(results.results[0].upstreamChanged, true);
  const figure = await call('get_figure', { id });
  assert.equal(figure.title, 'Local');
  assert.ok(figure.sync.localEdit && figure.sync.upstreamChanged);
  const change = await edit({ code: '# my script' }, saved.updatedAt);
  assert.equal(change.before.code, code);
  await save(change);
  assert.equal((await call('get_code', { id })).text, '# my script');
  assert.equal((await call('get_code', { id, fileId: 1 })).text, '# my script');
  assert.equal((await call('get_code', { id, fileId: 2 })).text, code);
  assert.deepEqual((await call('get_example_data', { id, fileId: 3 })).lines, data.split('\n'));
});

test('a changed upstream file invalidates a first edit and add requests stay local', async t => {
  const { call, edit, save, publish, root, gets } = await fixture(t);
  const pending = await edit({ code: 'replacement' });
  assert.equal(pending.before.code, code);
  publish({ 'library/assets/sample/plot.R': '# upstream' });
  await save(pending, /changed/);
  assert.deepEqual(await readdir(root), ['cache']);
  const add = await call('add_figure', { title: 'Test', preview: { name: 'new.png', base64: preview.toString('base64') } });
  const created = await save(add);
  assert.equal((await call('search_figures')).total, 2);
  assert.equal((await call('get_figure', { id: created.id })).title, 'Test');
  const cached = await call('cache_file', { id: created.id });
  assert.deepEqual(await readFile(cached.localPath), preview);
  assert.ok(cached.localPath.startsWith(join(root, 'cache', 'objects')));
  assert.equal(gets.length, 3);
});

test('a remote record cannot use an unlisted owner or encoded traversal', async t => {
  const { call, publish, gets } = await fixture(t);
  for (const preview of ['/library/assets/other/cover.png', '/library/assets/sample/%2e%2e/x', '/library/assets/sample/a%2fb']) {
    publish({ 'library/metadata/sample.json': { ...metadata, preview } });
    await call('sync_catalog');
    await call('get_figure', { id }, /Invalid asset/);
  }
  assert.ok(gets.every(name => !name.includes('assets/')));
});

test('cache_file returns an intact binary file by ID without reading unselected scripts or images', async t => {
  const { call, publish, gets, cacheDir } = await fixture(t);
  const sheet = Buffer.from([0, 1, 2, 255]);
  publish({
    'library/metadata/sample.json': { ...metadata, files: [...metadata.files,
      { type: 'data', name: 'sheet.xlsx', path: '/library/assets/sample/sheet.xlsx' }] },
    'library/assets/sample/sheet.xlsx': sheet,
  });
  await call('cache_file', { id, fileId: 4 }, /fileId/);
  await call('cache_file', { id, path: '../../elsewhere' }, /Invalid/);
  const file = await call('cache_file', { id, fileId: 3 });
  assert.equal(file.name, 'sheet.xlsx');
  assert.ok(file.localPath.startsWith(join(cacheDir, 'objects')));
  assert.deepEqual(await readFile(file.localPath), sheet);
  assert.equal((await call('cache_file', { id, fileId: 3 })).localPath, file.localPath);
  assert.deepEqual(gets, ['library/catalog.json', 'library/metadata/sample.json', 'library/assets/sample/sheet.xlsx']);
});
