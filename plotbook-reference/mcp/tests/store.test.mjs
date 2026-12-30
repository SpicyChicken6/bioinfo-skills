import { test } from 'node:test';
import assert from 'node:assert/strict';
import { promises as fs } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createStore, validatePatch, validateTemplate, safeFile } from '../core/store.mjs';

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
});

test('linked library directories cannot redirect reads, edits or new uploads', async t => {
  const { store, root, dataDir } = await fixture(t);
  const { id, updatedAt } = await store.createTemplate(figure);
  const outside = path.join(root, 'elsewhere');
  await fs.mkdir(outside);
  for (const directory of ['assets', 'templates']) {
    const folder = path.join(dataDir, directory);
    const original = path.join(root, directory);
    await fs.rename(folder, original);
    await fs.symlink(outside, folder, 'dir');
    await assert.rejects(store.createTemplate(figure), /without links/);
    await assert.rejects(store.patchTemplate(id, { code: '# Edited' }, updatedAt), /without links/);
    if (directory === 'templates') await assert.rejects(store.readDetail(id), /without links/);
    assert.deepEqual(await fs.readdir(outside), []);
    await fs.unlink(folder);
    await fs.rename(original, folder);
  }
  const linked = path.join(dataDir, 'assets', id, 'other.R');
  await fs.symlink(path.join(dataDir, 'catalog.json'), linked);
  await assert.rejects(safeFile(dataDir, 'assets/' + id + '/other.R'), { status: 404 });
  assert.equal((await store.readDetail(id)).updatedAt, updatedAt);
});
