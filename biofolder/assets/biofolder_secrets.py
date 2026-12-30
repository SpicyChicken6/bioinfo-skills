#!/usr/bin/env python3
"""Optional local token storage for trusted Biofolder projects on macOS and Linux."""

import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import warnings


class AccessError(Exception):
    """Only these messages are safe to show. Never echo arguments or parser errors."""


def native_keyring():
    # Do not autodiscover third-party or plaintext fallback backends.
    if sys.platform == "darwin":
        from keyring.backends.macOS import Keyring
    elif sys.platform.startswith("linux"):
        from keyring.backends.SecretService import Keyring
    else:
        raise AccessError("Use macOS Keychain or Linux Secret Service.")
    return Keyring()


def settings(root, service):
    import yaml

    class UniqueKeys(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            mapping = super().construct_mapping(node, deep)
            if len(mapping) != len(node.value):
                raise AccessError("Remove duplicate keys from config/access.yaml.")
            return mapping

    config = root / "config/access.yaml"
    if config.parent.is_symlink() or config.is_symlink() or not config.is_file():
        raise AccessError("Provide a project-local config/access.yaml.")
    try:
        entries = yaml.load(config.read_text(encoding="utf-8"), Loader=UniqueKeys)
    except (yaml.YAMLError, UnicodeError, TypeError):
        raise AccessError("Invalid config/access.yaml.") from None
    entry = entries.get(service) if isinstance(entries, dict) else None
    if not isinstance(entry, dict):
        raise AccessError("Add this service to config/access.yaml.")
    name, command = entry.get("token_env"), entry.get("command")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*_(TOKEN|API_KEY)", name):
        raise AccessError("Set token_env to a variable name ending in _TOKEN or _API_KEY.")
    if not isinstance(command, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", command):
        raise AccessError("Set command to the trusted executable name in config/access.yaml.")
    program = shutil.which(command)
    if not program:
        raise AccessError("Install the configured command in the active environment first.")
    return name, command, os.path.abspath(program)


def location(root, service, create):
    folder = Path.home() / ".config/biofolder/secrets"
    if folder.resolve().is_relative_to(root):
        raise AccessError("Secret storage must be outside the project.")
    for parent in (folder.parent, folder):
        if create:
            parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if parent.is_symlink() or not parent.is_dir():
            raise AccessError("No private store available. Run set-secret in a terminal first.")
        info = parent.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise AccessError("Biofolder's private directories must be user-owned and mode 0700.")
    project = hashlib.sha256(os.fsencode(root)).hexdigest()
    return folder / f"{project}-{service}.fernet", "biofolder:" + project


def read_record(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise AccessError("Expected a private, user-owned regular file with mode 0600.")
    return path.read_bytes()


def write_record(path, ciphertext):
    # The temporary file is also encrypted and private. Keep the old record on failure.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(ciphertext)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def prompt(label):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass(f"{label}\nSecret (hidden): ")
    if not value.strip() or "\x00" in value:
        raise AccessError("No usable secret entered. Nothing saved.")
    return value


def run(root, args):
    if (len(args) < 2 or args[0] not in ("set", "run")
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", args[1])):
        raise AccessError("Use set-secret SERVICE or with-secret SERVICE -- COMMAND [ARGS...].")
    action, service, *cmd = args
    saving = action == "set"
    if saving and (cmd or not sys.stdin.isatty()):
        raise AccessError("Run set-secret SERVICE manually. Never pass a secret as an argument or pipe.")
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    name, command, program = settings(root, service)
    if not saving and cmd[:1] != [command]:
        raise AccessError("Supply the exact command named in config/access.yaml after --.")

    import fcntl
    from cryptography.fernet import Fernet, InvalidToken

    path, account = location(root, service, saving)
    binding = [str(root), service, name, program, os.path.realpath(program)]
    if saving:
        value = prompt(f"Set or replace {service} for {program} via {name} in {root}")
    # Serialize first enrollment and rotation so two setters cannot overwrite a key.
    lock = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX if saving else fcntl.LOCK_SH)
        record = read_record(path)
        if record is None and not saving:
            raise AccessError("No saved secret. Ask the user to run set-secret privately.")
        try:
            store = native_keyring()
            key = store.get_password(account, service)
            if key is None:
                if record is not None:
                    raise AccessError("Key unavailable. Unlock the original keyring. Nothing changed.")
                key = Fernet.generate_key().decode("ascii")
                store.set_password(account, service, key)
        except (AccessError, ImportError):
            raise
        except Exception:
            raise AccessError("Unlock macOS Keychain or Linux Secret Service, or use native login.") from None
        cipher = Fernet(key.encode("ascii"))
        if saving:
            write_record(path, cipher.encrypt(json.dumps([binding, value]).encode()))
            print(f"Saved encrypted secret for {service} at {path}")
            return 0
        try:
            saved_binding, value = json.loads(cipher.decrypt(record))
        except (InvalidToken, ValueError):
            raise AccessError("Cannot authenticate the saved record. No command started.") from None
        if saved_binding != binding:
            raise AccessError("The credential target changed. Review it and run set-secret again.")
    finally:
        os.close(lock)

    # No shell, expansion, temporary plaintext, or mutation of the parent environment.
    child = subprocess.run([program, *cmd[1:]], env={**os.environ, name: value}, check=False)
    return child.returncode if child.returncode >= 0 else 128 - child.returncode


def main():
    try:
        script = Path(__file__).resolve()
        if script.parent.name != "scripts":
            raise AccessError("Install this helper under the project's scripts/ directory.")
        return run(script.parents[1], sys.argv[1:])
    except AccessError as error:
        message = str(error)
    except ImportError:
        message = "Install PyYAML, cryptography and keyring in the project environment."
    except (KeyboardInterrupt, EOFError, getpass.GetPassWarning):
        message = "Cancelled or hidden terminal input unavailable."
    except Exception:
        message = "Unable to use the private store or launch the command. Check access and setup."
    print(f"biofolder: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
