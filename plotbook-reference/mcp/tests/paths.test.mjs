import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readdir, realpath, rm, symlink, writeFile } from 'node:fs/promises';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { sourceOptions } from '../paths.mjs';

async function fixture(t) {
  const root = await mkdtemp(join(await realpath(tmpdir()), 'plotbook-paths-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  return root;
}

test('default GitHub sources honor XDG paths and explicit selections override inherited library settings', async t => {
  const root = await fixture(t);
  const env = { XDG_CACHE_HOME: join(root, 'cache'), XDG_DATA_HOME: join(root, 'share') };
  const remote = {
    github: true, cacheDir: join(root, 'cache', 'plotbook-reference'),
    editsDir: join(root, 'share', 'plotbook-reference', 'edits'),
  };
  assert.deepEqual(sourceOptions({}, {}), {
    github: true, cacheDir: join(homedir(), '.cache', 'plotbook-reference'),
    editsDir: join(homedir(), '.local', 'share', 'plotbook-reference', 'edits'),
  });
  assert.deepEqual(sourceOptions({}, env), remote);
  env.PLOTBOOK_ROOT = join(root, 'legacy');
  assert.deepEqual(sourceOptions({}, env), { dataDir: join(env.PLOTBOOK_ROOT, 'library') });
  env.DATA_DIR = join(root, 'library');
  assert.deepEqual(sourceOptions({}, env), { dataDir: env.DATA_DIR });
  assert.deepEqual(sourceOptions({ dataDir: root }, env), { dataDir: root });
  assert.deepEqual(sourceOptions({ github: true }, env), remote);
  for (const key of ['cacheDir', 'editsDir']) {
    const custom = { [key]: join(root, 'custom') };
    assert.deepEqual(sourceOptions(custom, env), { ...remote, ...custom });
    assert.throws(() => sourceOptions({ dataDir: root, ...custom }, env), /--library/);
  }
  assert.throws(() => sourceOptions({ github: true, dataDir: root }, env), /--library/);
  assert.throws(() => sourceOptions({ dataDir: '' }, env), /nonempty/);
  assert.deepEqual(await readdir(root), []);
});

test('cache and edits stay separate and outside the skill even through aliased parents', async t => {
  const root = await fixture(t);
  const alias = join(root, 'alias');
  await symlink(root, alias, 'dir');
  const cacheDir = join(root, 'cache');
  for (const editsDir of [cacheDir, join(alias, 'cache'), join(alias, 'cache', 'edits'), alias]) {
    assert.throws(() => sourceOptions({ cacheDir, editsDir }), /non-overlapping/);
  }
  const inside = fileURLToPath(new URL('../../private', import.meta.url));
  assert.throws(() => sourceOptions({ cacheDir: inside }), /outside/);
  assert.throws(() => sourceOptions({ editsDir: inside }), /outside/);
});

test('setup registers resolved source and write flags without contacting GitHub', { skip: process.platform === 'win32' }, async t => {
  const root = await fixture(t);
  const setup = fileURLToPath(new URL('../../scripts/setup.mjs', import.meta.url));
  const env = { PATH: root, HOME: root, DATA_DIR: join(root, 'legacy') };
  const run = args => execFileSync(process.execPath, [setup, '--register', ...args],
    { cwd: root, env, encoding: 'utf8', stdio: 'pipe' });
  // Only the synthetic commands in PATH can be launched during setup.
  const stub = (name, script) => writeFile(join(root, name), '#!/bin/sh\n' + script + '\n', { mode: 0o700 });
  await stub('npm', 'test "$1" = ci');
  await stub('codex', 'printf "%s\\n" "$@"');
  assert.throws(() => run(['--github']), /Install the GitHub CLI/);
  assert.ok(run(['--library', 'local']).endsWith('--library\n' + join(root, 'local') + '\n'));
  await stub('gh', 'test "$1" = --version');
  const output = run(['--github', '--cache-dir', 'download cache', '--edits-dir', 'saved', '--write', '--import-dir', 'inbox']);
  assert.match(output, /gh auth login/);
  assert.deepEqual(output.trim().split('\n').slice(-8), ['--github', '--cache-dir', join(root, 'download cache'),
    '--edits-dir', join(root, 'saved'), '--write', '--import-dir', join(root, 'inbox')]);
});
