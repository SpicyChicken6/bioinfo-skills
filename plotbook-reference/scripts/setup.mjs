#!/usr/bin/env node
/** Install locked server dependencies and optionally register a local stdio client. */
import { execFileSync } from 'node:child_process';
import { mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { externalDirectory, sourceOptions } from '../mcp/paths.mjs';
import { createStore } from '../mcp/core/store.mjs';

const { values } = parseArgs({ options: {
  library: { type: 'string' }, 'import-dir': { type: 'string' },
  github: { type: 'boolean' }, 'cache-dir': { type: 'string' }, 'edits-dir': { type: 'string' },
  write: { type: 'boolean' }, register: { type: 'boolean' }, help: { type: 'boolean' },
} });
if (values.help) {
  console.log('node scripts/setup.mjs [--github [--cache-dir CACHE] [--edits-dir EDITS] | --library DIRECTORY] [--write [--import-dir INBOX]] [--register]');
  process.exit(0);
}
if (values['import-dir'] && !values.write) throw new Error('--import-dir requires --write.');
const source = sourceOptions({
  dataDir: values.library, github: values.github, cacheDir: values['cache-dir'], editsDir: values['edits-dir'],
});
const inbox = values['import-dir'] && externalDirectory(values['import-dir']);
if (source.github) {
  try { execFileSync('gh', ['--version'], { stdio: 'ignore' }); }
  catch { throw new Error('Install the GitHub CLI (gh) for GitHub sync, or select --library.'); }
  console.log('Use gh auth login or provide GH_TOKEN to the server with read access to private SpicyChicken6/plotbook.');
  console.log('Download cache', source.cacheDir);
  console.log('Local edits', source.editsDir);
} else {
  const catalog = await createStore(source).readCatalog();
  if (!Array.isArray(catalog.templates)) throw new Error('Invalid Plotbook catalog.');
  console.log('Plotbook library', source.dataDir, '(' + catalog.templates.length + ' records)');
  if (!catalog.templates.length) console.warn('Empty or missing library. Check the path before saving any new records.');
}
const mcp = new URL('../mcp/', import.meta.url);
execFileSync('npm', ['ci', '--omit=dev', '--ignore-scripts', '--no-audit', '--no-fund'], {
  cwd: fileURLToPath(mcp), stdio: 'inherit',
});
// Check the native image module and all imports before changing client configuration.
await import(new URL('server.mjs', mcp));
const args = ['mcp', 'add', 'plotbook', '--', process.execPath, fileURLToPath(new URL('server.mjs', mcp))];
if (source.github) args.push('--github', '--cache-dir', source.cacheDir, '--edits-dir', source.editsDir);
else args.push('--library', source.dataDir);
if (values.write) args.push('--write');
if (inbox) {
  mkdirSync(inbox, { recursive: true, mode: 0o700 });
  args.push('--import-dir', inbox);
}
if (values.register) execFileSync('codex', args, { stdio: 'inherit' });
else {
  const quote = value => "'" + value.replaceAll("'", "'\\''") + "'";
  console.log('codex mcp add plotbook -- ' + args.slice(4).map(quote).join(' '));
}
