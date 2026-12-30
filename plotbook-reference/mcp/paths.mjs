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
