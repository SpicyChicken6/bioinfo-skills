import path from 'node:path';
import { homedir } from 'node:os';
import { realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const skill = realpathSync(fileURLToPath(new URL('../', import.meta.url)));

// Resolve existing parents too, so an alias into the installed skill cannot
// place private files under source control when a new library is initialized.
function canonical(directory) {
  try { return realpathSync(directory); }
  catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return path.join(canonical(path.dirname(directory)), path.basename(directory));
  }
}

export function externalDirectory(directory) {
  const absolute = path.resolve(directory);
  const real = canonical(absolute);
  if (real === skill || real.startsWith(skill + path.sep)) {
    throw new Error('Keep the collection and import directory outside the Plotbook skill.');
  }
  return absolute;
}

export function libraryDirectory(explicit, env = process.env) {
  const dataHome = env.XDG_DATA_HOME || path.join(homedir(), '.local', 'share');
  const root = env.PLOTBOOK_ROOT || path.join(dataHome, 'plotbook');
  return externalDirectory(explicit || env.DATA_DIR || path.join(root, 'library'));
}

function contains(parent, child) {
  const relative = path.relative(parent, child);
  return !path.isAbsolute(relative) && relative !== '..' && !relative.startsWith('..' + path.sep);
}

export function sourceOptions({ dataDir, github, cacheDir, editsDir } = {}, env = process.env) {
  if ([dataDir, cacheDir, editsDir].some(value => value !== undefined && !value.trim())) {
    throw new Error('Specify a nonempty directory.');
  }
  const remote = github || cacheDir || editsDir;
  if (remote && dataDir) throw new Error('--library cannot be combined with GitHub options.');
  if (!remote && (dataDir || env.DATA_DIR || env.PLOTBOOK_ROOT)) {
    return { dataDir: libraryDirectory(dataDir, env) };
  }

  const cacheHome = env.XDG_CACHE_HOME || path.join(homedir(), '.cache');
  const dataHome = env.XDG_DATA_HOME || path.join(homedir(), '.local', 'share');
  cacheDir = externalDirectory(cacheDir || path.join(cacheHome, 'plotbook-reference'));
  editsDir = externalDirectory(editsDir || path.join(dataHome, 'plotbook-reference', 'edits'));
  // Clearing the download cache must never remove saved changes, even through a symlink.
  const cache = canonical(cacheDir);
  const edits = canonical(editsDir);
  if (contains(cache, edits) || contains(edits, cache)) {
    throw new Error('Choose separate, non-overlapping cache and edits directories.');
  }
  return { github: true, cacheDir, editsDir };
}
