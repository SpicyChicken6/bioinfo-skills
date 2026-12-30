import test from 'node:test';
import assert from 'node:assert/strict';
import sharp from 'sharp';
import { z } from 'zod';
import { registerReadTools, thumbnail } from '../read.mjs';

function fixture() {
  const figure = {
    id: 'fig-1', kind: 'template', title: '热图', language: 'R', category: 'heatmap',
    updatedAt: 'time', analysisCategories: ['cut-and-run'], hasCode: true, hasData: true,
    sourceMetadata: { paper: { doi: 'source' }, original: 'excluded' }, source: { license: 'private' },
    code: '🚀test', sourceApiCode: 'excluded', intro: 'Guide', preview: 'cover',
    files: [
      { type: 'code', name: 'chapter.R', path: 'chapter' },
      { type: 'document', name: 'guide.md', path: 'guide' },
      { type: 'image', name: 'other.png', path: 'other' },
      { type: 'data', name: 'sample.csv', path: 'sample' },
      { type: 'data', name: 'archive.zip', path: 'archive' },
      { type: 'data', name: 'wide.tsv', path: 'wide' },
    ],
  };
  const tutorial = { id: 'steps', kind: 'series', title: 'heatmap tutorial' };
  const board = { items: [{ id: 'palette', title: 'Palette', image: 'other', kind: 'color', notes: 'Soft pink' }] };
  const review = {
    reviewDate: 'then', scope: 'Figures only',
    records: [{ id: figure.id, analysisCategories: ['cut-and-run'],
      additions: [{ label: 'cut-and-run', inputAdaptation: 'Replace values.', confidence: 'high' }] }],
  };
  const tools = {};
  const assets = [];
  registerReadTools((name, description, schema, handler) => {
    tools[name] = async (args = {}) => handler(z.strictObject(schema).parse(args));
  }, {
    catalog: async () => ({ templates: [tutorial, figure] }),
    detail: async id => id === 'fig-1' ? figure : tutorial,
    board: async () => board,
    review: async () => review,
    async asset(path, limit) {
      assets.push(path);
      assert.ok(limit > 0);
      if (['cover', 'other'].includes(path)) {
        return sharp({ create: { width: path === 'cover' ? 1600 : 10, height: 4, channels: 3, background: 'white' } }).png().toBuffer();
      }
      if (path === 'sample') return Buffer.from('\ufeffa,b\r\n1,2\r\n3,4\r\n', 'utf16le');
      if (path === 'wide') return Buffer.from('x'.repeat(9000));
      return Buffer.from(path);
    },
  });
  return { tools, assets };
}

test('search separates tutorials from figures, applies exact filters and never loads assets', async () => {
  const { tools, assets } = fixture();
  const args = { query: 'heatmap', category: 'Heatmaps', language: 'R', hasCode: true, hasData: true, analysis: 'CUT&RUN' };
  const { data } = await tools.search_figures(args);
  assert.deepEqual(data.results.map(row => row.id), ['fig-1']);
  assert.equal(data.results[0].code, undefined);
  assert.equal((await tools.search_figures({ ...args, language: 'Python' })).data.total, 0);
  assert.equal((await tools.search_figures({ collection: 'workflows' })).data.results[0].id, 'steps');
  const first = (await tools.search_figures({ collection: 'all', limit: 1 })).data;
  assert.equal(first.nextOffset, 1);
  assert.equal((await tools.search_figures({ collection: 'all', offset: first.nextOffset })).data.nextOffset, null);
  await assert.rejects(tools.search_figures({ limit: 21 }));
  assert.deepEqual(assets, []);
});

test('metadata omits archived code and paths, previews deliver bounded inline images', async () => {
  const { tools, assets } = fixture();
  const id = 'fig-1';
  const { data } = await tools.get_figure({ id, includeImage: false });
  assert.deepEqual(assets, []);
  assert.equal(data.updatedAt, 'time');
  assert.equal(data.paper.doi, 'source');
  assert.equal(data.source.license, 'private');
  assert.equal(data.files[2].fileId, 3);
  assert.ok(!('path' in data.files[2]));
  assert.ok(!('code' in data) && !('sourceApiCode' in data) && !('sourceMetadata' in data));
  for (const [fileId, width] of [[undefined, 1280], [3, 10]]) {
    const { image } = await tools.get_figure({ id, fileId });
    assert.equal(image.mimeType, 'image/webp');
    assert.equal((await sharp(Buffer.from(image.data, 'base64')).metadata()).width, width);
  }
  await assert.rejects(tools.get_figure({ id, fileId: 1 }), /image/);
  assert.deepEqual(assets, ['cover', 'other']);
});

test('get_code preserves Unicode across pages and reads only listed code or Markdown', async () => {
  const { tools, assets } = fixture();
  const id = 'fig-1';
  const page = (await tools.get_code({ id, limit: 1 })).data;
  assert.equal(page.text, '🚀');
  assert.equal((await tools.get_code({ id, offset: page.nextOffset })).data.text, 'test');
  assert.equal((await tools.get_code({ id, section: 'intro' })).data.text, 'Guide');
  assert.equal((await tools.get_code({ id, fileId: 1 })).data.text, 'chapter');
  assert.equal((await tools.get_code({ id, fileId: 2 })).data.text, 'guide');
  await assert.rejects(tools.get_code({ id, fileId: 4 }), /code or document/);
  await assert.rejects(tools.get_code({ id, fileId: 1, section: 'notes' }), /not both/);
  await assert.rejects(tools.get_code({ id, fileId: '../anything' }));
  assert.deepEqual(assets, ['chapter', 'guide']);
});

test('shared thumbnail generation accepts WebP and rejects corrupt image data', async () => {
  const bytes = await sharp({ create: { width: 2, height: 2, channels: 3, background: 'blue' } }).webp().toBuffer();
  assert.equal((await thumbnail(bytes)).mimeType, 'image/webp');
  await assert.rejects(thumbnail(Buffer.from('invalid image')));
});

test('data sampling handles Unicode tables and bounds lines and characters', async () => {
  const { tools, assets } = fixture();
  const id = 'fig-1';
  const { data } = await tools.get_example_data({ id, fileId: 4, lines: 2 });
  assert.deepEqual(data.lines, ['a,b', '1,2']);
  assert.equal(data.truncated, true);
  assert.equal((await tools.get_example_data({ id, fileId: 4, lines: 3 })).data.truncated, false);
  const wide = (await tools.get_example_data({ id, fileId: 6 })).data;
  assert.equal(wide.lines[0].length, 8192);
  assert.equal(wide.truncated, true);
  for (const fileId of [1, 5, 999]) await assert.rejects(tools.get_example_data({ id, fileId }));
  assert.deepEqual(assets, ['sample', 'sample', 'wide']);
});

test('dated reuse advice distinguishes out-of-scope entries from unmatched analyses', async () => {
  const { tools } = fixture();
  const { data } = await tools.get_reuse_guide({ id: 'fig-1', analysis: 'CUT&RUN' });
  assert.equal(data.reviewDate, 'then');
  assert.equal(data.additions[0].inputAdaptation, 'Replace values.');
  assert.equal(data.additions[0].confidence, 'high');
  const filtered = (await tools.get_reuse_guide({ id: 'fig-1', analysis: 'RNA-seq' })).data;
  assert.equal(filtered.reviewed, true);
  assert.deepEqual(filtered.additions, []);
  assert.equal((await tools.get_reuse_guide({ id: 'steps' })).data.reviewed, false);
});

test('inspiration searches by kind and note, and retrieves its own image', async () => {
  const { tools } = fixture();
  const { data } = await tools.search_inspiration({ kind: 'color', query: 'pink' });
  assert.equal(data.results[0].id, 'palette');
  assert.equal((await tools.get_inspiration({ id: 'palette' })).image.mimeType, 'image/webp');
  await assert.rejects(tools.get_inspiration({ id: 'fig-1' }), /not found/);
});
