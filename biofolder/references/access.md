# Optional API tokens

Prefer an existing tool login or a managed job secret. This helper is for a
trusted local project on macOS or Linux. It needs an unlocked macOS Keychain
or Linux Secret Service. On a headless server without a keyring, use the
site's secret injection instead. SSH and rclone keep their own logins.

## Enable in a project

1. Copy [biofolder_secrets.py](../assets/biofolder_secrets.py) to
   `scripts/biofolder_secrets.py`. Use Python 3.9 or later and run
   `pixi add pyyaml cryptography "keyring>=25"`. Install the target CLI
   separately so the helper can verify its path when you save the token.
2. Merge these tasks into `pixi.toml` or use `[tool.pixi.tasks]` in
   `pyproject.toml`. Refresh the lockfile with `pixi lock`.

```toml
[tasks]
set-secret = "python -I scripts/biofolder_secrets.py set"
with-secret = "python -I scripts/biofolder_secrets.py run"
```

3. Adapt [config/access.yaml](../assets/access.yaml). Give each token a
   service name, the executable's name and the variable the tool expects.
   Use a variable ending in `_TOKEN` or `_API_KEY`. Store only references.

```yaml
cloudflare:
  command: wrangler
  token_env: CLOUDFLARE_API_TOKEN
```

## Save or replace a token

The user runs this from the project root in a private terminal.

```bash
pixi run --locked set-secret cloudflare
```

Check the project, executable and variable in the prompt, then enter the
token with echo off. Cancel with Ctrl+C if anything is unexpected. Never
put the token in a command, chat, notebook or project file.

## Run an authorized command

Read the service entry, verify the tool and arguments, then run it directly.

```bash
pixi run --locked with-secret cloudflare -- wrangler whoami
```

The helper supplies `CLOUDFLARE_API_TOKEN` to the child process and passes
through its exit status. There is no command to print a token. The tool,
its plugins and descendants can still read or disclose it. Use trusted tools
and projects only. Avoid shell commands, environment dumps and verbose
logging. Access to a token does not authorize deployment or upload.

## Storage

Each project path and service gets a private [Fernet](https://cryptography.io/en/latest/fernet/)
file under `~/.config/biofolder/secrets/`. The random encryption key stays
in the [OS keyring](https://keyring.readthedocs.io/en/latest/). There is no
plaintext fallback. Moving a project or changing the variable or executable
path requires a new `set-secret` after review. If the keyring is unavailable, ask
the user to unlock it privately. To revoke a token, use the provider's
controls. Replacing a local copy does not revoke the previous token.
