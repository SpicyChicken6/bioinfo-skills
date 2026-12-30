#!/usr/bin/env python3
"""Optional local token storage for trusted Biofolder projects on macOS and Linux."""

import base64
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


PASSPHRASE_FILE = "BIOFOLDER_PASSPHRASE_FILE"
PASSPHRASE_V1 = b"biofolder-passphrase-v1\n"
SALT_BYTES = 16
MAX_PHRASE = 4096
MAX_RECORD = 1024 * 1024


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


def private_bytes(path, limit):
    """Check the actual descriptor before reading. Never wait on a FIFO."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) not in (0o400, 0o600) or info.st_nlink != 1):
            raise AccessError("Expected a private, user-owned regular file (0400 or 0600).")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise AccessError("Private file exceeds the size limit.")
        return data


def read_record(path):
    try:
        return private_bytes(path, MAX_RECORD)
    except FileNotFoundError:
        return None


def write_record(path, ciphertext):
    if len(ciphertext) > MAX_RECORD:
        raise AccessError("Encrypted record exceeds the size limit.")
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


def prompt(label, field="Secret"):
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass(f"{label}\n{field} (hidden): ")
    if not value.strip() or any(c in value for c in "\x00\r\n"):
        raise AccessError("Expected a nonempty, single-line value.")
    return value


def unlock_phrase(root, store):
    """Only a terminal or a site-provided file can supply the passphrase."""
    if PASSPHRASE_FILE not in os.environ:
        if not sys.stdin.isatty():
            raise AccessError(f"No terminal. Arrange a private {PASSPHRASE_FILE} for this job.")
        return prompt("Unlock this run's credential", "Passphrase").encode()
    path = Path(os.environ[PASSPHRASE_FILE])
    resolved = path.resolve()
    if (not path.is_absolute() or resolved.is_relative_to(root)
            or resolved.is_relative_to(store.resolve())):
        raise AccessError("Use an absolute passphrase file outside the project and secret store.")
    try:
        phrase = private_bytes(path, MAX_PHRASE + 2)  # Allow a trailing CRLF.
    except OSError:
        raise AccessError("Cannot open the private job passphrase file.") from None
    if phrase.endswith(b"\n"):
        phrase = phrase[:-1].removesuffix(b"\r")
    if len(phrase) > MAX_PHRASE or not phrase.strip() or any(c in phrase for c in (b"\0", b"\r", b"\n")):
        raise AccessError("Expected a single nonempty passphrase line.")
    return phrase


def passphrase_cipher(phrase, salt):
    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.fernet import Fernet
    try:
        from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
        # Fixed RFC 9106 low-memory profile. Never take cost parameters from the file.
        kdf = Argon2id(salt=salt, length=32, iterations=3, lanes=4, memory_cost=65536)
        return Fernet(base64.urlsafe_b64encode(kdf.derive(phrase)))
    except (ImportError, UnsupportedAlgorithm):
        raise AccessError("HPC mode needs cryptography>=44 with Argon2id support.") from None


def keyring_cipher(account, service, create):
    from cryptography.fernet import Fernet
    try:
        store = native_keyring()
        key = store.get_password(account, service)
        if key is None:
            if not create:
                raise AccessError("Key unavailable. Unlock the original keyring. Nothing changed.")
            key = Fernet.generate_key().decode("ascii")
            store.set_password(account, service, key)
        return Fernet(key.encode("ascii"))
    except AccessError:
        raise
    except ImportError:
        raise AccessError("Install keyring for desktop credentials or enroll with --backend passphrase.") from None
    except Exception:
        raise AccessError("Unlock macOS Keychain or Linux Secret Service, or use native login.") from None


def store_secret(path, account, service, binding, value, use_phrase):
    import fcntl

    payload = json.dumps([binding, value]).encode()
    if use_phrase:
        phrase = prompt("Choose a strong, unique passphrase", "Passphrase")
        if phrase == value or len(phrase.strip()) < 16 or len(phrase.encode()) > MAX_PHRASE:
            raise AccessError("Use a separate passphrase of at least 16 characters, up to 4096 bytes.")
        if prompt("Repeat the passphrase", "Confirm passphrase") != phrase:
            raise AccessError("Passphrases differ. Nothing saved.")
        salt = os.urandom(SALT_BYTES)
        cipher = passphrase_cipher(phrase.encode(), salt)
        encrypted = PASSPHRASE_V1 + salt + cipher.encrypt(payload)

    # Serialize writers with a writable lock file for network filesystems.
    # Readers see a complete record via atomic rename and need no write access.
    lock = os.open(path.parent.parent / ".secrets.lock",
                   os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        record = read_record(path)
        if record is not None and record.startswith(PASSPHRASE_V1) != use_phrase:
            raise AccessError("Different storage backend. Keep the existing record and use a new service name.")
        if not use_phrase:
            cipher = keyring_cipher(account, service, create=record is None)
            encrypted = cipher.encrypt(payload)
        write_record(path, encrypted)
    finally:
        os.close(lock)


def load_secret(root, path, account, service, binding):
    from cryptography.fernet import InvalidToken

    record = read_record(path)
    if record is None:
        raise AccessError("No saved secret. Ask the user to run set-secret privately.")
    if record.startswith(PASSPHRASE_V1):
        start = len(PASSPHRASE_V1)
        if len(record) <= start + SALT_BYTES:
            raise AccessError("Incomplete passphrase record.")
        salt = record[start:start + SALT_BYTES]
        record = record[start + SALT_BYTES:]
        cipher = passphrase_cipher(unlock_phrase(root, path.parent), salt)
    else:
        if not record.startswith(b"gA"):
            raise AccessError("Unrecognized secret record.")
        cipher = keyring_cipher(account, service, create=False)
    try:
        saved_binding, value = json.loads(cipher.decrypt(record))
    except (InvalidToken, ValueError):
        raise AccessError("Cannot authenticate the saved record. No command started.") from None
    if saved_binding != binding:
        raise AccessError("The credential target changed. Review it and run set-secret again.")
    return value


def run(root, args):
    if (len(args) < 2 or args[0] not in ("set", "run")
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", args[1])):
        raise AccessError("Use set-secret SERVICE or with-secret SERVICE -- COMMAND [ARGS...].")
    action, service, *cmd = args
    saving = action == "set"
    use_phrase = saving and cmd == ["--backend", "passphrase"]
    if saving and ((cmd and not use_phrase) or not sys.stdin.isatty()):
        raise AccessError("Run set-secret SERVICE [--backend passphrase] privately in a terminal.")
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    name, command, program = settings(root, service)
    if not saving and cmd[:1] != [command]:
        raise AccessError("Supply the exact command named in config/access.yaml after --.")

    path, account = location(root, service, saving)
    binding = [str(root), service, name, program, os.path.realpath(program)]
    if saving:
        value = prompt(f"Set or replace {service} for {program} via {name} in {root}")
        store_secret(path, account, service, binding, value, use_phrase)
        print(f"Saved encrypted secret for {service} at {path}")
        return 0

    value = load_secret(root, path, account, service, binding)
    env = os.environ.copy()
    env.pop(PASSPHRASE_FILE, None)
    env[name] = value
    child = subprocess.run([program, *cmd[1:]], env=env, check=False)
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
        message = "Install PyYAML and cryptography in the project environment."
    except (KeyboardInterrupt, EOFError, getpass.GetPassWarning):
        message = "Cancelled or hidden terminal input unavailable."
    except Exception:
        message = "Unable to use the private store or launch the command. Check access and setup."
    print(f"biofolder: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
