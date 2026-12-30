# Optional API tokens

Prefer an existing login or a site-managed job secret. Use these Pixi tasks
for tokens in trusted macOS or Linux projects. SSH and rclone keep their
own logins.

## Enable in a project

1. Copy or update [biofolder_secrets.py](../assets/biofolder_secrets.py) in
   `scripts/`. With Python 3.9 or later, run `pixi add pyyaml "cryptography>=44"`.
   For macOS Keychain or Linux Secret Service, also run `pixi add "keyring>=25"`.
   Install the target CLI before saving its token.
2. Merge these tasks into `pixi.toml` or use `[tool.pixi.tasks]` in
   `pyproject.toml`. Refresh the lockfile with `pixi lock`.

```toml
[tasks]
set-secret = "python -I scripts/biofolder_secrets.py set"
with-secret = "python -I scripts/biofolder_secrets.py run"
```

3. Adapt [config/access.yaml](../assets/access.yaml). Give each service a
   trusted executable and a variable ending in `_TOKEN` or `_API_KEY`.
   Keep only shareable references here.

```yaml
cloudflare:
  command: wrangler
  token_env: CLOUDFLARE_API_TOKEN
```

## Save or replace a token

The user runs `pixi run --locked set-secret cloudflare` in a private terminal
for an unlocked [OS keyring](https://keyring.readthedocs.io/en/latest/).
For a server without a keyring, use the [HPC command](#hpc-without-a-keyring)
instead. Check the project, executable and variable before entering the token
at the hidden prompt. Cancel with Ctrl+C if anything is unexpected.

## HPC without a keyring

On a login node with an interactive terminal, run this to save or replace a token.

```bash
pixi run --locked set-secret cloudflare --backend passphrase
```

Enter the token, then choose and confirm a separate, strong passphrase of
at least 16 characters. The helper derives the encryption key with
[Argon2id](https://cryptography.io/en/latest/fernet/#using-passwords-with-fernet).
An interactive `with-secret` run prompts for the passphrase each time.

For a [batch job](https://slurm.schedmd.com/sbatch.html), arrange for the
site's secret service to provide the passphrase as one line in a temporary
file. Set `BIOFOLDER_PASSPHRASE_FILE` to its absolute path for the command.
Replace the example path with the one supplied by your site.

```bash
BIOFOLDER_PASSPHRASE_FILE=/site/job-secrets/cloudflare-passphrase \
  pixi run --locked with-secret cloudflare -- wrangler whoami
```

Keep the file outside both the project and the token store. It must be a
regular file owned by you with mode `0400` or `0600`. The helper rejects
symlinks and hard links. The compute node needs the same encrypted record,
project path and executable paths as the login node. Without a terminal or
a valid file the helper stops before launching the tool. Keep secret values
out of job scripts, arguments, chat, project files and logs.

## Run an authorized command

Verify the configured tool and arguments. Both storage options use the same command.

```bash
pixi run --locked with-secret cloudflare -- wrangler whoami
```

The helper supplies `CLOUDFLARE_API_TOKEN` to the child process and returns
its exit status. It removes the passphrase file variable. The tool, its
plugins and descendants can still disclose the token. Avoid shells,
environment dumps and verbose logging. Access to a token does not authorize
deployment or upload.

## Storage

Each project path and service gets a private [Fernet](https://cryptography.io/en/latest/fernet/)
file under `~/.config/biofolder/secrets/`. The helper never falls back to
plaintext. Use the same storage option when replacing a token or a new
service name to switch options. After moving a project or changing the
variable or executable path, review the change and run `set-secret` again.
Revoke old tokens through the provider.
