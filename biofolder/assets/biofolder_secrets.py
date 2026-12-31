#!/usr/bin/env python3
"""Local token storage for trusted Biofolder projects on macOS and Linux."""

import base64
from contextlib import contextmanager
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit
import warnings


PASSPHRASE_FILE = "BIOFOLDER_PASSPHRASE_FILE"
PASSPHRASE_V1 = b"biofolder-passphrase-v1\n"
SALT_BYTES = 16
MAX_PHRASE = 4096
MAX_RECORD = 1024 * 1024
MAX_JSON = 8 * 1024 * 1024
USAGE = {
    "set": "set-secret SERVICE [--backend passphrase]",
    "allow": "allow-secret SERVICE [--remove]",
    "request": "api-request SERVICE METHOD /path [--json-stdin]",
    "run": "with-secret SERVICE -- COMMAND [ARGS...]",
}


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


def check_path(path):
    # Keep the request on the configured origin and under its base path.
    decoded = unquote(path)
    if (not path.startswith("/") or "//" in path or path.count("/") != decoded.count("/")
            or re.search(r"[%\\\x00-\x1f\x7f]", decoded)
            or any(segment in (".", "..") for segment in decoded.split("/"))):
        raise AccessError("Use a service-relative path without traversal or encoded separators.")


def check_base(base):
    if (not isinstance(base, str)
            or not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]+)?(?:/[A-Za-z0-9._~/-]*)?", base)):
        raise AccessError("Set api_base to an HTTPS origin with an optional base path.")
    parts = urlsplit(base)
    if parts.port == 0 or any(not label for label in parts.hostname.split(".")):
        raise AccessError("Invalid API host or port.")
    check_path(parts.path or "/")
    return base.rstrip("/")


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
    scope = entry.get("scope", "project")
    if scope not in ("project", "user"):
        raise AccessError("Set scope to project or user.")
    if "command" in entry and "commands" in entry:
        raise AccessError("Use either command or commands.")
    commands = [entry["command"]] if "command" in entry else entry.get("commands", [])
    base = check_base(entry["api_base"]) if "api_base" in entry else None
    if not isinstance(commands, list) or not (commands or base):
        raise AccessError("Configure a list of trusted commands or an HTTPS api_base.")
    name = entry.get("token_env")
    if (commands or name is not None) and (
            not isinstance(name, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*_(TOKEN|API_KEY)", name)):
        raise AccessError("Set token_env to a variable name ending in _TOKEN or _API_KEY.")
    programs = {}
    for command in commands:
        if (not isinstance(command, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", command)
                or command in programs):
            raise AccessError("Use unique executable names in config/access.yaml.")
        program = shutil.which(command)
        if not program:
            raise AccessError("Install the configured command in the active environment first.")
        programs[command] = [os.path.abspath(program), os.path.realpath(program)]
    return scope, {"token_env": name, "commands": programs, "api_base": base}


def location(root, service, create, scope="project"):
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
    namespace = "user" if scope == "user" else hashlib.sha256(os.fsencode(root)).hexdigest()
    return folder / f"{namespace}-{service}.fernet", "biofolder:" + namespace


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


@contextmanager
def writer_lock(path):
    # A writable lock works on network filesystems. Atomic replacement keeps reads lock-free.
    import fcntl
    fd = os.open(path.parent.parent / ".secrets.lock",
                 os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def save_payload(path, cipher, header, binding, value):
    payload = json.dumps([binding, value]).encode()
    write_record(path, header + cipher.encrypt(payload))


def store_secret(path, account, service, binding, value, use_phrase):
    header = b""
    if use_phrase:
        phrase = prompt("Choose a strong, unique passphrase", "Passphrase")
        if phrase == value or len(phrase.strip()) < 16 or len(phrase.encode()) > MAX_PHRASE:
            raise AccessError("Use a separate passphrase of at least 16 characters, up to 4096 bytes.")
        if prompt("Repeat the passphrase", "Confirm passphrase") != phrase:
            raise AccessError("Passphrases differ. Nothing saved.")
        salt = os.urandom(SALT_BYTES)
        cipher = passphrase_cipher(phrase.encode(), salt)
        header = PASSPHRASE_V1 + salt

    with writer_lock(path):
        record = read_record(path)
        if record is not None and record.startswith(PASSPHRASE_V1) != use_phrase:
            raise AccessError("Different storage backend. Keep the existing record and use a new service name.")
        if not use_phrase:
            cipher = keyring_cipher(account, service, create=record is None)
        save_payload(path, cipher, header, binding, value)


def load_secret(root, path, account, service):
    from cryptography.fernet import InvalidToken

    record = read_record(path)
    if record is None:
        raise AccessError("No saved secret in this scope. Ask the user to run set-secret privately.")
    header = b""
    if record.startswith(PASSPHRASE_V1):
        start = len(PASSPHRASE_V1)
        if len(record) <= start + SALT_BYTES:
            raise AccessError("Incomplete passphrase record.")
        header = record[:start + SALT_BYTES]
        phrase = unlock_phrase(root, path.parent)
        cipher = passphrase_cipher(phrase, header[start:])
    else:
        if not record.startswith(b"gA"):
            raise AccessError("Unrecognized secret record.")
        cipher = keyring_cipher(account, service, create=False)
    try:
        binding, value = json.loads(cipher.decrypt(record[len(header):]))
    except (InvalidToken, ValueError):
        raise AccessError("Cannot authenticate the saved record. No command started.") from None

    def save_grants():
        # Check the snapshot again after the user has reviewed the change.
        with writer_lock(path):
            if read_record(path) != record:
                raise AccessError("Credential changed during approval. Review and retry.")
            save_payload(path, cipher, header, binding, value)

    return binding, value, save_grants


def project_binding(root, service, targets):
    # Keep the original on-disk format for single-command projects.
    programs = targets["commands"]
    if len(programs) == 1 and not targets["api_base"]:
        return [str(root), service, targets["token_env"], *next(iter(programs.values()))]
    return [str(root), service, targets]


def change_grant(root, binding, targets):
    grants = binding["grants"]
    remove = targets is None
    action = "remove" if remove else "allow"
    if remove and str(root) not in grants:
        raise AccessError("No grant for this project.")
    print(f"Shared credential {binding['service']} in {str(root)!r}")
    print(json.dumps(grants[str(root)] if remove else targets, indent=2))
    if input(f"Type {action} to confirm: ") != action:
        raise AccessError("Cancelled. Nothing changed.")
    if remove:
        del grants[str(root)]
    else:
        grants[str(root)] = targets


def api_request(base, args, value):
    if not base or len(args) < 2 or args[0] not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
        raise AccessError("Use api-request SERVICE METHOD /path [--json-stdin] with an HTTPS api_base.")
    method, target, *options = args
    if not re.fullmatch(r"[!-~]+", target) or "#" in target or "\\" in target:
        raise AccessError("Use an encoded relative API path without fragments.")
    check_path(target.partition("?")[0])
    body = None
    headers = {"Authorization": "Bearer " + value, "Accept": "application/json"}
    if options:
        if options != ["--json-stdin"] or method == "GET" or sys.stdin.isatty():
            raise AccessError("Pipe a JSON body to --json-stdin for a write request.")
        body = sys.stdin.buffer.read(MAX_JSON + 1)
        if len(body) > MAX_JSON:
            raise AccessError("JSON body exceeds the size limit.")
        try:
            json.loads(body.decode("utf-8"))
        except ValueError:
            raise AccessError("Expected a UTF-8 JSON request body.") from None
        headers["Content-Type"] = "application/json"
    parts = urlsplit(base)
    connection = http.client.HTTPSConnection(parts.hostname, port=parts.port, timeout=30)
    try:
        connection.request(method, parts.path + target, body=body, headers=headers)
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise AccessError(f"API returned HTTP {response.status}. No redirect followed.")
        data = response.read(MAX_JSON + 1)
    except (OSError, http.client.HTTPException):
        raise AccessError("HTTPS request failed. Check the service before retrying.") from None
    finally:
        connection.close()
    if data:
        if len(data) > MAX_JSON:
            raise AccessError("API response too large to display.")
        try:
            output = json.dumps(json.loads(data), ensure_ascii=False)
        except ValueError:
            raise AccessError("Non-JSON API response withheld.") from None
        if value in output or value.encode() in data:
            raise AccessError("API response contained the credential and was withheld.")
        print(output)
    return 0


def run(root, args):
    if len(args) == 2 and args[0] in USAGE and args[1] in ("-h", "--help"):
        print("Usage: pixi run --locked " + USAGE[args[0]])
        return 0
    if (len(args) < 2 or args[0] not in USAGE
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", args[1])):
        raise AccessError("Use set-secret, allow-secret, with-secret or api-request followed by SERVICE.")
    action, service, *cmd = args
    if action == "set" and (cmd not in ([], ["--backend", "passphrase"]) or not sys.stdin.isatty()):
        raise AccessError("Run set-secret SERVICE [--backend passphrase] privately in a terminal.")
    if action == "allow" and (cmd not in ([], ["--remove"]) or not sys.stdin.isatty()):
        raise AccessError("Run allow-secret SERVICE [--remove] privately in a terminal.")

    # Removal must work even if the project config or an executable is gone.
    removing = action == "allow" and cmd == ["--remove"]
    scope, targets = ("user", None) if removing else settings(root, service)
    shared = scope == "user"
    if action == "allow" and not shared:
        raise AccessError("allow-secret requires scope: user.")
    if action == "run":
        if cmd[:1] == ["--"]:
            cmd = cmd[1:]
        if not cmd or cmd[0] not in targets["commands"]:
            raise AccessError("Supply a trusted command configured in config/access.yaml after --.")
    if action == "request" and not targets["api_base"]:
        raise AccessError("Configure an HTTPS api_base for direct requests.")

    path, account = location(root, service, action == "set", scope)
    if action == "set":
        binding = project_binding(root, service, targets)
        if shared:
            binding = {"scope": "user", "service": service, "grants": {str(root): targets}}
            print("Shared token. Saving replaces it for this user and resets other project approvals.")
        value = prompt(f"Set or replace {scope} credential {service} in {str(root)!r}\n{json.dumps(targets)}")
        store_secret(path, account, service, binding, value, bool(cmd))
        print(f"Saved encrypted secret for {service} at {path}")
        return 0

    binding, value, save_grants = load_secret(root, path, account, service)
    if shared:
        if (not isinstance(binding, dict) or binding.get("scope") != "user"
                or binding.get("service") != service):
            raise AccessError("Shared credential mismatch.")
        if action == "allow":
            change_grant(root, binding, targets)
            save_grants()
            print("Project access removed." if removing else "Project access approved.")
            return 0
        if binding["grants"].get(str(root)) != targets:
            raise AccessError("Ask the user to review this project and run allow-secret privately.")
    elif binding != project_binding(root, service, targets):
        raise AccessError("The credential target changed. Review it and run set-secret again.")

    if action == "request":
        return api_request(targets["api_base"], cmd, value)
    env = os.environ.copy()
    env.pop(PASSPHRASE_FILE, None)
    env[targets["token_env"]] = value
    program = targets["commands"][cmd[0]][0]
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
