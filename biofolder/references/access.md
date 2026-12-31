# Optional API tokens

Use these commands in trusted macOS or Linux projects that need bearer tokens
or API keys. Prefer existing logins and site-managed job secrets where available.
SSH and rclone keep their own logins.

## Enable in a project

1. Copy or update [biofolder_secrets.py](../assets/biofolder_secrets.py) in
   `scripts/`. With Python 3.9 or later, run `pixi add pyyaml "cryptography>=44"`.
   For macOS Keychain or Linux Secret Service, also run `pixi add "keyring>=25"`.
2. Merge these tasks into `pixi.toml` or use `[tool.pixi.tasks]` in
   `pyproject.toml`. Run `pixi lock`.

```toml
[tasks]
set-secret = "python -I scripts/biofolder_secrets.py set"
allow-secret = "python -I scripts/biofolder_secrets.py allow"
api-request = "python -I scripts/biofolder_secrets.py request"
with-secret = "python -I scripts/biofolder_secrets.py run"
```

3. Adapt [config/access.yaml](../assets/access.yaml). Pick a service name per
   token. This example shares a Cloudflare token across approved projects.

```yaml
cloudflare:
  scope: user
  api_base: https://api.cloudflare.com/client/v4
  commands: [python]
  token_env: CLOUDFLARE_API_TOKEN
```

Omit `scope` or use `project` for a project-only token. For direct requests
alone, omit `commands` and `token_env`. For scripts alone, omit `api_base`.
List only installed, trusted executables. Existing `command: name` entries
still work. Variable names must end in `_TOKEN` or `_API_KEY`.

## Save or share a token

The user runs these commands privately from the project root. Check the
scope, project, executable paths and API address before confirming. Never
paste a secret into chat, YAML, a command or a notebook.

- **First project** — Run `pixi run --locked set-secret cloudflare`. On
  [HPC without a keyring](#hpc-without-a-keyring), add `--backend passphrase`.
  Enter the token at the hidden prompt. This also approves the current project.
- **Another trusted project** — Install the helper and use the same service
  name with `scope: user`. Run `pixi run --locked allow-secret cloudflare`,
  review the targets and type `allow`. No token re-entry is needed.
- **Remove this project's access** — Run
  `pixi run --locked allow-secret cloudflare --remove` and type `remove`.
  Other approved projects keep access.

Running `set-secret` again replaces the token in the selected scope. For
shared tokens this resets approvals to the current project. Use `allow-secret`
to approve changed targets or a moved project. Revoke old tokens at the
provider. A local change cannot invalidate copies already in use.

## Make a direct request

Verify the destination and authorization for the operation. This example
[checks a Cloudflare user token](https://developers.cloudflare.com/fundamentals/api/get-started/create-token/)
without a vendor CLI.

```bash
pixi run --locked api-request cloudflare GET /user/tokens/verify
```

The helper appends the path to `api_base`, sends the bearer header over
HTTPS and refuses redirects. Use GET, POST, PUT, PATCH or DELETE. For writes,
append `--json-stdin < payload.json` to supply JSON. In passphrase mode,
redirected input also requires the private passphrase file. The helper prints
successful JSON responses. Requests and responses are limited to 8 MiB each.
Avoid endpoints that return secrets and keep sensitive output out of logs.
Access to a token alone does not authorize writes or publication.

## Run a trusted script

```bash
pixi run --locked with-secret cloudflare -- python scripts/check.py
```

In Python, read `os.environ["CLOUDFLARE_API_TOKEN"]`. The helper passes the
token to the configured process and returns its exit status. Scripts, plugins
and child processes can read it and contact any host. Review the exact code
and arguments first. Prefer direct requests when a script is unnecessary.

## HPC without a keyring

On a login node, save the token with a separate strong passphrase of at least
16 characters. Interactive use prompts for that passphrase each time.

```bash
pixi run --locked set-secret cloudflare --backend passphrase
```

For a [batch job](https://slurm.schedmd.com/sbatch.html), have the site supply
the passphrase in a temporary, single-line file. Use its absolute path.

```bash
BIOFOLDER_PASSPHRASE_FILE=/site/job-secrets/cloudflare-passphrase \
  pixi run --locked api-request cloudflare GET /user/tokens/verify
```

The file must be outside the project and token store, owned by you, mode
`0400` or `0600`, with no symlinks or hard links. Compute nodes need the
same encrypted record, project path and executable paths as the login node.
Without a terminal or a valid file the helper stops before using the token.

## Storage

Each service has an encrypted [Fernet](https://cryptography.io/en/latest/fernet/)
record in `~/.config/biofolder/secrets/`. Project records use a project path
hash. Shared records use `user-<service>.fernet` and include approved projects
and targets. The scopes never fall back to each other. The key lives in the
[OS keyring](https://keyring.readthedocs.io/en/latest/) or is derived from
the passphrase with [Argon2id](https://cryptography.io/en/latest/fernet/#using-passwords-with-fernet).

Only run trusted projects and helpers under your login. Project approvals
protect against accidental reuse. They cannot isolate malicious code running
as the same OS user.
