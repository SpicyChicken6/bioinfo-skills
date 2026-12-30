import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, readFile, writeFile, rm, mkdir, readdir, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { createStore } from '../core/store.mjs';
import { libraryDirectory } from '../paths.mjs';

const script = fileURLToPath(new URL('../server.mjs', import.meta.url));
const bytes = await sharp({ create: { width: 8, height: 8, channels: 3, background: 'green' } }).png().toBuffer();
const example = {
  title: 'Paired observations', language: 'R', code: '# Reference script',
  preview: { name: 'demo.png', base64: bytes.toString('base64') },
  files: [{ name: 'sample data.csv', base64: Buffer.from('name,value\na,1').toString('base64') }],
  source: { name: 'Test lab', license: 'Private' }, analysisCategories: ['RNA-seq'],
};

async function fixture(t, ...options) {
  const cwd = await mkdtemp(join(tmpdir(), 'plotbook-mcp-'));
  const dataDir = join(cwd, 'library');
  const client = new Client({ name: 'plotbook-integration', version: '1.0.0' });
  t.after(async () => {
    await client.close();
    await rm(cwd, { recursive: true, force: true });
  });
  await client.connect(new StdioClientTransport({
    command: process.execPath, args: [script, ...options], cwd, env: { DATA_DIR: dataDir },
  }));
  const call = async (name, args, error) => {
    const result = await client.callTool({ name, arguments: args });
    if (error) {
      assert.ok(result.isError);
      assert.match(result.content[0].text, error);
      return;
    }
    assert.ok(!result.isError, result.content[0].text);
    assert.deepEqual(result.structuredContent, JSON.parse(result.content[0].text));
    return result.structuredContent;
  };
  const { tools } = await client.listTools();
  return { tools, call, client, dataDir, cwd, store: createStore({ dataDir }) };
}

test('default MCP transport lists only reads and never initializes an empty folder', async t => {
  const { tools, call, cwd } = await fixture(t);
  assert.equal(tools.length, 7);
  assert.ok(tools.every(tool => tool.annotations.readOnlyHint));
  assert.equal((await call('search_figures', {})).total, 0);
  await call('get_figure', { id: '../unknown' }, /Invalid/);
  await call('apply_change', {}, /not found|Unknown|not registered/i);
  assert.deepEqual(await readdir(cwd), []);
});

test('preview, apply, inspect, adapt and verify a workflow across real MCP messages', async t => {
  const { tools, call, client, cwd, dataDir } = await fixture(t, '--write');
  assert.equal(tools.find(tool => tool.name === 'apply_change').annotations.readOnlyHint, false);
  const draft = await call('add_figure', { ...example, collection: 'workflows', intro: 'Overview' });
  assert.equal(draft.saved, false);
  assert.equal(draft.proposed.kind, 'series');
  assert.deepEqual(await readdir(cwd), []);
  const saved = await call('apply_change', { previewId: draft.previewId });
  assert.ok(saved.saved && !saved.published);
  await call('apply_change', { previewId: draft.previewId }, /expired/);
  const { id, updatedAt } = saved;
  const results = await call('search_figures', { analysis: 'rna-seq', collection: 'workflows' });
  assert.deepEqual(results.results.map(row => row.id), [id]);
  const result = await client.callTool({ name: 'get_figure', arguments: { id } });
  assert.ok(result.content.some(c => c.type === 'image' && c.mimeType === 'image/webp'));
  const csv = result.structuredContent.files.find(f => f.type === 'data');
  assert.deepEqual((await call('get_example_data', { id, fileId: csv.fileId })).lines, ['name,value', 'a,1']);
  assert.equal((await call('get_code', { id, section: 'intro' })).text, 'Overview');
  const changes = { notes: 'Check units', code: '# Revised', favorite: true, tags: ['paired'] };
  const edit = await call('update_figure', { id, expectedUpdatedAt: updatedAt, changes });
  assert.equal(edit.after.notes, changes.notes);
  assert.equal((await call('get_code', { id })).text, example.code);
  const updated = await call('apply_change', { previewId: edit.previewId });
  assert.notEqual(updated.updatedAt, updatedAt);
  const check = await call('get_figure', { id, includeImage: false });
  assert.equal(check.favorite, true);
  assert.equal(check.notes, changes.notes);
  assert.equal(check.source.name, example.source.name);
  assert.equal((await call('get_code', { id })).text, changes.code);
  assert.equal(await readFile(join(dataDir, 'assets', id, 'plot.R'), 'utf8'), example.code);
  assert.equal((await call('get_reuse_guide', { id })).reviewed, false);
});

test('stale proposals fail on both preview and save, invalid updates cannot change attribution', async t => {
  const { call, store } = await fixture(t, '--write');
  const { id, updatedAt } = await store.createTemplate(example);
  const args = { id, expectedUpdatedAt: updatedAt, changes: { title: 'Stale' } };
  await call('update_figure', { ...args, changes: { source: { name: 'Other' } } }, /Invalid/);
  await call('update_figure', { ...args, changes: {} }, /No editable/);
  const { previewId } = await call('update_figure', args);
  await store.patchTemplate(id, { title: 'Human edit' });
  await call('apply_change', { previewId }, /changed/);
  await call('update_figure', args, /changed/);
  assert.equal((await store.readDetail(id)).title, 'Human edit');
});

test('imports are confined to the configured inbox and use exactly the previewed bytes', async t => {
  const { call, cwd, dataDir } = await fixture(t, '--write', '--import-dir', 'inbox');
  const inbox = join(cwd, 'inbox');
  await mkdir(inbox);
  await writeFile(join(cwd, 'private.png'), bytes);
  await symlink(join(cwd, 'private.png'), join(inbox, 'linked.png'));
  const fromFile = filename => ({ title: 'Preview', preview: { filename } });
  await call('add_figure', fromFile('../private.png'), /Invalid/);
  await call('add_figure', fromFile('linked.png'), /not found/);
  await call('add_figure', { ...example, preview: { name: 'bad.png', base64: 'eA==' } }, /Preview/);
  await writeFile(join(inbox, 'figure.png'), bytes);
  const { previewId } = await call('add_figure', fromFile('figure.png'));
  await writeFile(join(inbox, 'figure.png'), 'unrelated later file');
  const { id } = await call('apply_change', { previewId });
  assert.deepEqual(await readFile(join(dataDir, 'assets', id, 'cover.png')), bytes);
});

test('library selection honors the explicit folder and never creates a collection in the skill', async t => {
  const base = await mkdtemp(join(tmpdir(), 'plotbook-locations-'));
  t.after(() => rm(base, { recursive: true, force: true }));
  const env = { DATA_DIR: join(base, 'one'), PLOTBOOK_ROOT: join(base, 'two'), XDG_DATA_HOME: join(base, 'three') };
  assert.equal(libraryDirectory(base, env), base);
  assert.equal(libraryDirectory(undefined, env), env.DATA_DIR);
  delete env.DATA_DIR;
  assert.equal(libraryDirectory(undefined, env), join(env.PLOTBOOK_ROOT, 'library'));
  delete env.PLOTBOOK_ROOT;
  assert.equal(libraryDirectory(undefined, env), join(env.XDG_DATA_HOME, 'plotbook', 'library'));
  const skill = fileURLToPath(new URL('../../', import.meta.url));
  await symlink(skill, join(base, 'alias'), 'dir');
  for (const root of [skill, join(base, 'alias')]) {
    assert.throws(() => libraryDirectory(join(root, 'library')), /outside/);
  }
});

test('a standalone client uses only the chosen external catalog and its adjacent review', async t => {
  const base = await mkdtemp(join(tmpdir(), 'plotbook-source-'));
  t.after(() => rm(base, { recursive: true, force: true }));
  const dataDir = join(base, 'private files', 'library');
  const { id } = await createStore({ dataDir }).createTemplate(example);
  const { call, cwd } = await fixture(t, '--library', dataDir);
  assert.deepEqual((await call('search_figures', {})).results.map(item => item.id), [id]);
  assert.equal((await call('get_reuse_guide', { id })).reviewed, false);
  const docs = join(base, 'private files', 'docs');
  await mkdir(docs);
  for (const day of ['2000-01-02', '2000-01-01']) {
    await writeFile(join(docs, 'analysis-reuse-review-' + day + '.json'),
      JSON.stringify({ reviewDate: day, records: [{ id, additions: [{ label: 'rna-seq' }] }] }));
  }
  const guide = await call('get_reuse_guide', { id });
  assert.equal(guide.reviewDate, '2000-01-02');
  assert.deepEqual(guide.additions, [{ label: 'rna-seq' }]);
  assert.deepEqual(await readdir(cwd), []);
});
