import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const repository = 'repos/SpicyChicken6/plotbook';
const isSha = value => typeof value === 'string' && /^[0-9a-f]{40}$/.test(value);

// GitHub CLI owns authentication. Never pass credentials, client-supplied URLs
// or filenames on the command line, and never forward its diagnostics to MCP.
export function githubApi(run = promisify(execFile)) {
  async function get(endpoint, accept, maxBuffer) {
    try {
      const { stdout } = await run('gh', [
        'api', '--hostname', 'github.com', '-H', 'Accept: application/vnd.github' + accept,
        repository + endpoint,
      ], {
        encoding: 'buffer', timeout: 12_000, maxBuffer,
        env: { ...process.env, GH_PROMPT_DISABLED: '1', GH_NO_UPDATE_NOTIFIER: '1', GH_DEBUG: '' },
      });
      return stdout;
    } catch {
      throw new Error('Plotbook could not reach GitHub. Check the network, gh installation and private repository access.');
    }
  }

  return {
    async head() {
      const revision = (await get('/commits/main', '.sha', 4096)).toString().trim();
      if (!isSha(revision)) throw new Error('Invalid GitHub revision.');
      return revision;
    },
    async tree(revision) {
      if (!isSha(revision)) throw new Error('Invalid GitHub revision.');
      const bytes = await get('/git/trees/' + revision + '?recursive=1', '+json', 20 * 1024 * 1024);
      let result;
      try { result = JSON.parse(bytes); }
      catch { throw new Error('Invalid GitHub file index.'); }
      if (result?.truncated !== false || !Array.isArray(result.tree)) throw new Error('Incomplete GitHub file index.');
      return result.tree;
    },
    async blob(sha, size) {
      if (!isSha(sha) || !Number.isSafeInteger(size) || size < 0 || size > 50 * 1024 * 1024) {
        throw new Error('Invalid GitHub file identifier or size.');
      }
      const bytes = await get('/git/blobs/' + sha, '.raw+json', Math.max(size, 4096));
      if (bytes.length !== size) throw new Error('GitHub returned an unexpected file size.');
      return bytes;
    },
  };
}
