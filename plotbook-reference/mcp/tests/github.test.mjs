import test from 'node:test';
import assert from 'node:assert/strict';
import { githubApi } from '../github.mjs';

const revision = '1'.repeat(40);
const sha = 'a'.repeat(40);

test('GitHub requests pin the host, repository and revision and preserve raw bytes', async () => {
  const image = Buffer.from([0, 255, 254, 10]);
  const tree = [{ path: 'library/example.png', sha, size: image.length }];
  const requests = [
    ['/commits/main', '.sha', Buffer.from(revision + '\n')],
    ['/git/trees/' + revision + '?recursive=1', '+json', Buffer.from(JSON.stringify({ truncated: false, tree }))],
    ['/git/blobs/' + sha, '.raw+json', image],
  ];
  const api = githubApi(async (cmd, args, options) => {
    const [path, accept, stdout] = requests.shift();
    assert.equal(cmd, 'gh');
    assert.deepEqual(args, ['api', '--hostname', 'github.com', '-H',
      'Accept: application/vnd.github' + accept, 'repos/SpicyChicken6/plotbook' + path]);
    assert.equal(options.encoding, 'buffer');
    assert.ok(options.maxBuffer >= stdout.length && options.timeout > 0);
    assert.equal(options.env.GH_PROMPT_DISABLED, '1');
    return { stdout };
  });
  assert.equal(await api.head(), revision);
  assert.deepEqual(await api.tree(revision), tree);
  assert.deepEqual(await api.blob(sha, image.length), image);
  assert.equal(requests.length, 0);
});

test('GitHub transport blocks invalid requests before starting gh', async () => {
  let calls = 0;
  const api = githubApi(async () => { calls++; });
  await assert.rejects(api.tree('../main'), /revision/);
  await assert.rejects(api.blob('main', 10), /identifier/);
  for (const size of [-1, 1.5, 50 * 1024 * 1024 + 1]) await assert.rejects(api.blob(sha, size), /size/);
  assert.equal(calls, 0);
});

test('GitHub transport rejects incomplete responses and hides private diagnostics', async () => {
  const reply = text => githubApi(async () => ({ stdout: Buffer.from(text) }));
  await assert.rejects(reply('private response').head(), /Invalid GitHub revision/);
  await assert.rejects(reply('private response').tree(revision), /^Error: Invalid GitHub file index\.$/);
  await assert.rejects(reply('{"truncated":true,"tree":[]}').tree(revision), /Incomplete/);
  await assert.rejects(reply('example').blob(sha, 2), /size/);
  const offline = githubApi(async () => { throw new Error('private diagnostic'); });
  await assert.rejects(offline.head(), error => /GitHub/.test(error.message) && !error.message.includes('diagnostic'));
});
