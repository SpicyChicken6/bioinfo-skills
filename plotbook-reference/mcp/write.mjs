import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { z } from 'zod';
import { safeFile, validatePatch, validateTemplate } from './core/store.mjs';
import { thumbnail, mainCode } from './read.mjs';

const editable = {
  title: z.string().max(300),
  category: z.string().max(100).optional(),
  analysisCategories: z.array(z.string().max(80)).max(12).optional(),
  tags: z.array(z.string().max(80)).max(30).optional(),
  language: z.enum(['R', 'Python', 'Mixed', 'Other']).optional(),
  description: z.string().max(10000).optional(),
  notes: z.string().max(200000).optional(),
  intro: z.string().max(200000).optional().describe('Markdown introduction or workflow guide.'),
  code: z.string().max(2000000).optional().describe('Source text to store, never executed. An edit preserves the original file.'),
};
const upload = z.strictObject({
  name: z.string().min(1).max(180), base64: z.string().min(1).max(8000000),
});
const inboxFile = z.strictObject({
  filename: z.string().min(1).max(180).regex(/^[^.\\/\0][^\\/\0]*$/).describe('Plain filename in the configured import directory.'),
});
const source = z.strictObject({
  name: z.string().optional(), url: z.string().optional(), license: z.string().optional(),
});

function summarize(fields) {
  return Object.fromEntries(Object.entries(fields).map(([key, value]) => [
    key, typeof value === 'string' && value.length > 1000
      ? { characters: value.length, excerpt: value.slice(0, 1000) } : value,
  ]));
}

export function registerWriteTools(register, library, store, importDir) {
  const pending = new Map();
  function prepare(operation, summary, save, image) {
    // Keep reviewed bytes in this process. Never re-read an import file at apply time.
    const previewId = randomUUID();
    const expires = Date.now() + 10 * 60 * 1000;
    if (pending.size >= 3) pending.delete(pending.keys().next().value);
    pending.set(previewId, { save, expires });
    return { data: { operation, saved: false, previewId, expiresAt: new Date(expires).toISOString(), ...summary }, image };
  }

  const file = importDir ? z.union([upload, inboxFile]) : upload;
  register('add_figure', 'Preview a new figure or workflow without saving. Supply a PNG, JPEG, WebP or GIF preview and only approved files. Use apply_change to save.', {
    ...editable, collection: z.enum(['figures', 'workflows']).default('figures'),
    source: source.optional(), preview: file, files: z.array(file).max(100).optional(),
  }, async input => {
    let remaining = 50 * 1024 * 1024;
    async function resolveUpload(value) {
      if (value.filename !== undefined) {
        const { real, stat } = await safeFile(path.resolve(importDir), value.filename);
        if (stat.size > remaining) throw new Error('Uploads may total at most 50 MB.');
        value = { name: value.filename, base64: (await readFile(real)).toString('base64') };
      }
      remaining -= Buffer.byteLength(value.base64, 'base64');
      if (remaining < 0) throw new Error('Uploads may total at most 50 MB.');
      return value;
    }
    const body = { ...input, preview: await resolveUpload(input.preview), files: [] };
    for (const item of input.files || []) body.files.push(await resolveUpload(item));
    const checked = validateTemplate(body);
    const image = await thumbnail(Buffer.from(body.preview.base64, 'base64'));
    return prepare('add', { proposed: summarize(checked) }, () => store.createTemplate(body), image);
  });

  register('update_figure', 'Preview edits to one figure or workflow. Supply only changed fields. Arrays and text replace their full previous values. Use apply_change to save.', {
    id: z.string().regex(/^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$/),
    expectedUpdatedAt: z.string().min(1).max(64).describe('Exact updatedAt from get_figure.'),
    changes: z.strictObject({ ...editable, title: editable.title.optional(), favorite: z.boolean().optional() }),
  }, async ({ id, expectedUpdatedAt, changes }) => {
    const item = await library.detail(id);
    if (item.updatedAt !== expectedUpdatedAt) throw new Error('This record changed. Read it again before updating.');
    const after = validatePatch(changes);
    const before = Object.fromEntries(Object.keys(after).map(key => [key, item[key] ?? null]));
    if ('code' in after) before.code = await mainCode(library, item);
    return prepare('update', { id, title: item.title, expectedUpdatedAt, before: summarize(before), after: summarize(after) },
      library.preparePatch?.(item, changes) ?? (() => store.patchTemplate(id, changes, expectedUpdatedAt)));
  });

  register('apply_change', 'Save one reviewed, user-requested preview to this local Plotbook library. No Git commit or publication. Single use, valid for ten minutes in this session.', {
    previewId: z.string().uuid(),
  }, async ({ previewId }) => {
    const proposal = pending.get(previewId);
    pending.delete(previewId);
    if (!proposal || Date.now() >= proposal.expires) throw new Error('Preview missing, used or expired. Review the record before preparing a new change.');
    const { id, title, kind, updatedAt } = await proposal.save();
    return { data: { saved: true, id, title, kind, updatedAt, published: false } };
  });
}
