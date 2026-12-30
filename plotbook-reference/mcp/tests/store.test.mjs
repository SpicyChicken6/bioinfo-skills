import { test } from 'node:test';
import assert from 'node:assert/strict';
import { promises as fs } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createStore, figureMetadata, validatePatch, validateTemplate, safeFile } from '../core/store.mjs';

const figure = {
  title: 'Reference', language: 'R', code: '# Original',
  source: { name: 'Lab', license: 'Private' },
  preview: { name: 'figure.png', mime: 'image/png', base64: 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/Zt8AAAAASUVORK5CYII=' },
};

async function fixture(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'plotbook-store-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const dataDir = path.join(root, 'library');
  return { root, dataDir, store: createStore({ dataDir }) };
}

test('validation and initial reads leave a new library untouched', async t => {
  const { store, root } = await fixture(t);
  assert.equal(validateTemplate(figure).valid, true);
  assert.deepEqual(validatePatch({ analysisCategories: ['RNA-seq'] }), { analysisCategories: ['rna-seq'] });
  assert.throws(() => validatePatch({ source: {} }), /No editable fields/);
  assert.deepEqual((await store.readCatalog()).templates, []);
  assert.deepEqual((await store.readInspiration()).items, []);
  await assert.rejects(store.readDetail('unknown'), { status: 404 });
  assert.deepEqual(await fs.readdir(root), []);
});

test('independent writers retain all additions and only the first update to one revision succeeds', async t => {
  const { store, dataDir } = await fixture(t);
  const other = createStore({ dataDir });
  const created = await Promise.all([store, other, store, other].map(writer => writer.createTemplate(figure)));
  const ids = (await store.readCatalog()).templates.map(item => item.id);
  assert.deepEqual(ids.sort(), created.map(item => item.id).sort());

  const { id, updatedAt } = created[0];
  const results = await Promise.allSettled([store, other].map((writer, i) =>
    writer.patchTemplate(id, { title: 'Version ' + i, code: '# Change ' + i }, updatedAt)));
  const accepted = results.findIndex(r => r.status === 'fulfilled');
  assert.ok(accepted >= 0);
  assert.equal(results[1 - accepted].reason.status, 409);
  const detail = await store.readDetail(id);
  assert.ok(detail.updatedAt > updatedAt);
  assert.equal(detail.title, 'Version ' + accepted);
  assert.equal((await other.readCatalog()).templates.find(item => item.id === id).title, detail.title);
  assert.deepEqual(detail.source, created[0].source);
  const folder = path.join(dataDir, 'assets', id);
  assert.equal(await fs.readFile(path.join(folder, 'plot.R'), 'utf8'), figure.code);
  assert.equal(await fs.readFile(path.join(folder, detail.codeFilename), 'utf8'), '# Change ' + accepted);
  await store.patchTemplate(id, { favorite: true }, detail.updatedAt);
  assert.ok(!(await fs.readdir(dataDir)).includes('.tmp-write-lock'));
  assert.ok(!(await fs.readdir(dataDir)).includes('metadata'));
});

test('metadata keeps attribution and file IDs in order while excluding scripts and internal fields', () => {
  const info = {
    id: 'one', title: 'First', hasCode: true, codeFilename: 'plot.R', intro: 'Introduction',
    notes: 'Notes', interpretation: 'Results', environment: 'R', sourceAttribution: 'Lab',
    sourceUsageScope: 'Private', sourceMetadata: { paper: { doi: 'example' } },
    files: [
      { name: 'plot.R', type: 'code', path: '/library/assets/one/plot.R', size: 42 },
      { name: 'data.csv', type: 'data', path: '/library/assets/one/data.csv', size: 99 },
    ],
  };
  const detail = {
    ...info, code: '# Original', sourceApiCode: '# Source', remoteBase: { sha: 'a'.repeat(40) },
    sourceMetadata: { ...info.sourceMetadata, raw: 'excluded' },
    files: info.files.map(file => ({ ...file, content: 'excluded', sha256: 'hash' })),
  };
  assert.deepEqual(figureMetadata(detail), info);
  assert.deepEqual(figureMetadata({ id: 'two', sourceMetadata: {} }), { id: 'two', files: [] });
  assert.equal(detail.files[0].content, 'excluded');
});

test('an existing metadata directory tracks each creation and update', async t => {
  const { store, dataDir } = await fixture(t);
  const dir = path.join(dataDir, 'metadata');
  await fs.mkdir(dir, { recursive: true });
  const created = await store.createTemplate(figure);
  const read = async () => JSON.parse(await fs.readFile(path.join(dir, created.id + '.json'), 'utf8'));
  assert.deepEqual(await read(), figureMetadata(created));
  const changed = await store.patchTemplate(created.id, { code: '# Revised', notes: 'Updated' }, created.updatedAt);
  assert.deepEqual(await read(), figureMetadata(changed));
  assert.equal((await read()).files[0].name, 'edited-plot.R');
  assert.deepEqual(await fs.readdir(dir), [created.id + '.json']);
});

test('rebuilding metadata checks the catalog before opting in and skips current files', async t => {
  const { store, dataDir } = await fixture(t);
  const dir = path.join(dataDir, 'metadata');
  const catalog = path.join(dataDir, 'catalog.json');
  await assert.rejects(store.rebuildMetadata(), { status: 404 });
  const created = await store.createTemplate(figure);
  const first = await store.readCatalog();
  for (const invalid of [{ id: created.id }, { id: '../outside' }, { id: 1 }, { id: 'missing' }]) {
    await fs.writeFile(catalog, JSON.stringify({ ...first, templates: [...first.templates, invalid] }));
    await assert.rejects(store.rebuildMetadata());
    await assert.rejects(fs.stat(dir), { code: 'ENOENT' });
  }
  await fs.writeFile(catalog, JSON.stringify(first));
  assert.deepEqual(await store.rebuildMetadata(), { total: 1, changed: 1 });
  const file = path.join(dir, created.id + '.json');
  assert.deepEqual(JSON.parse(await fs.readFile(file, 'utf8')), figureMetadata(created));
  assert.deepEqual(await store.rebuildMetadata(), { total: 1, changed: 0 });
  await fs.writeFile(file, '{}');
  assert.deepEqual(await store.rebuildMetadata(), { total: 1, changed: 1 });
  assert.deepEqual(await store.readDetail(created.id), created);
  assert.deepEqual(await store.readCatalog(), first);
});

test('the first edit of a remote record keeps the base and permits only one writer', async t => {
  const { store, dataDir } = await fixture(t);
  const other = createStore({ dataDir });
  const id = 'remote-1';
  const updatedAt = '2025-01-01T00:00:00.000Z';
  const remoteBase = { sha: 'a'.repeat(40), assets: { 'cover.png': { sha: 'b'.repeat(40) } } };
  const base = { id, updatedAt, remoteBase, title: 'Upstream', language: 'R', code: '# Upstream', files: [] };
  const results = await Promise.allSettled([store, other].map((writer, i) =>
    writer.patchTemplate(id, { code: '# Local ' + i }, updatedAt, base)));
  const accepted = results.findIndex(r => r.status === 'fulfilled');
  assert.ok(accepted >= 0);
  assert.equal(results[1 - accepted].reason.status, 409);
  const detail = await store.readDetail(id);
  assert.ok(detail.updatedAt > updatedAt);
  assert.equal(detail.code, '# Local ' + accepted);
  assert.equal(await fs.readFile(path.join(dataDir, 'assets', id, 'edited-plot.R'), 'utf8'), detail.code);
  assert.equal(base.code, '# Upstream');
  assert.deepEqual(detail.remoteBase, remoteBase);

  // Even a matching timestamp cannot be used to replace the local record with a new base.
  await assert.rejects(store.patchTemplate(id, { title: 'Lost edit' }, detail.updatedAt, detail), { status: 409 });
  await other.patchTemplate(id, { favorite: true }, detail.updatedAt);
  const { templates } = await store.readCatalog();
  assert.equal(templates.length, 1);
  assert.equal(templates[0].title, base.title);
  assert.equal(templates[0].favorite, true);
  assert.equal(templates[0].remoteSha, remoteBase.sha);
  assert.ok(!('remoteBase' in templates[0]));
  assert.deepEqual((await store.readDetail(id)).remoteBase, remoteBase);
});

test('a first edit requires a safe matching ID, current timestamp and valid changes', async t => {
  const { store, dataDir } = await fixture(t);
  const base = { id: 'remote-2', updatedAt: '2025-01-01T00:00:00.000Z' };
  const changes = { title: 'Local' };
  await assert.rejects(store.patchTemplate('../escape', changes, base.updatedAt, base), { status: 400 });
  await assert.rejects(store.patchTemplate('other', changes, base.updatedAt, base), { status: 409 });
  await assert.rejects(store.patchTemplate(base.id, changes, undefined, base), { status: 409 });
  await assert.rejects(store.patchTemplate(base.id, changes, 'stale', base), { status: 409 });
  await assert.rejects(store.patchTemplate(base.id, { title: '' }, base.updatedAt, base), { status: 400 });
  await assert.rejects(store.patchTemplate(base.id, changes, base.updatedAt), { status: 404 });
  assert.deepEqual(await fs.readdir(dataDir), []);
});

test('linked library directories cannot redirect reads, edits or new uploads', async t => {
  const { store, root, dataDir } = await fixture(t);
  const { id, updatedAt } = await store.createTemplate(figure);
  const outside = path.join(root, 'elsewhere');
  await fs.mkdir(outside);
  const metadata = path.join(dataDir, 'metadata');
  await fs.mkdir(metadata);
  for (const directory of ['assets', 'templates', 'metadata']) {
    const folder = path.join(dataDir, directory);
    const original = path.join(root, directory);
    await fs.rename(folder, original);
    await fs.symlink(outside, folder, 'dir');
    await assert.rejects(store.createTemplate(figure), /without links/);
    await assert.rejects(store.patchTemplate(id, { code: '# Edited' }, updatedAt), /without links/);
    if (directory !== 'assets') await assert.rejects(store.rebuildMetadata(), /without links/);
    if (directory === 'templates') await assert.rejects(store.readDetail(id), /without links/);
    assert.deepEqual(await fs.readdir(outside), []);
    await fs.unlink(folder);
    await fs.rename(original, folder);
  }
  const target = path.join(outside, 'private.json');
  await fs.writeFile(target, 'unchanged');
  await fs.symlink(target, path.join(metadata, id + '.json'));
  await assert.rejects(store.rebuildMetadata(), /without links/);
  await assert.rejects(store.patchTemplate(id, { code: '# Edited' }, updatedAt), /without links/);
  assert.equal(await fs.readFile(target, 'utf8'), 'unchanged');
  assert.ok(!(await fs.readdir(path.join(dataDir, 'assets', id))).includes('edited-plot.R'));
  const linked = path.join(dataDir, 'assets', id, 'other.R');
  await fs.symlink(path.join(dataDir, 'catalog.json'), linked);
  await assert.rejects(safeFile(dataDir, 'assets/' + id + '/other.R'), { status: 404 });
  assert.equal((await store.readDetail(id)).updatedAt, updatedAt);
});
