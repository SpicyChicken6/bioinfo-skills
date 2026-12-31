"""Exercise the token helper with a private HOME and an in-memory keyring."""

import getpass
import http.client
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import warnings


HELPER = Path(__file__).resolve().parents[1] / "assets/biofolder_secrets.py"
DEPENDENCIES = ("yaml", "cryptography")
TOKEN = "synthetic-token-for-tests"
PHRASE = "synthetic passphrase for testing only"
JOB_FILE = "BIOFOLDER_PASSPHRASE_FILE"
CONFIG = "example:\n  token_env: EXAMPLE_TOKEN\n  command: client\n"
API_BASE = "https://api.example.org/v1"
API_CONFIG = f"example:\n  token_env: EXAMPLE_TOKEN\n  api_base: {API_BASE}\n"


class MemoryKeyring(dict):
    def get_password(self, account, service):
        return self.get((account, service))

    def set_password(self, account, service, key):
        self[account, service] = key


@unittest.skipUnless(os.name == "posix" and all(importlib.util.find_spec(p) for p in DEPENDENCIES),
                     "requires POSIX and the Biofolder secret dependencies")
class SecretTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="biofolder secrets ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "project"
        self.config = self.root / "config/access.yaml"
        self.config.parent.mkdir(parents=True)
        self.config.write_text(CONFIG)
        self.home = self.base / "home"
        self.home.mkdir()
        self.called = self.base / "called"
        self.client = self.base / "client"
        self.client.write_text(
            '#!/bin/sh\nprintf "%s\\n" "$@" > "$CALL_LOG"\n'
            '[ -z "${BIOFOLDER_PASSPHRASE_FILE+x}" ] || exit 92\n'
            f'[ "$EXAMPLE_TOKEN" = "{TOKEN}" ] || exit 91\nexit 17\n')
        self.client.chmod(0o700)
        # Keep even accidentally misdirected requests off the network.
        https = patch.object(http.client, "HTTPSConnection")
        self.https = https.start()
        self.addCleanup(https.stop)
        spec = importlib.util.spec_from_file_location("biofolder_secrets", HELPER)
        self.helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.helper)
        self.keys = MemoryKeyring()
        self.helper.native_keyring = Mock(return_value=self.keys)
        env = patch.dict(os.environ, HOME=str(self.home), PATH=str(self.base),
                         CALL_LOG=str(self.called), clear=True)
        env.start()
        self.addCleanup(env.stop)

    def invoke(self, *args, code=2, tty=True, root=None, prompt=None):
        self.helper.__file__ = str((root or self.root) / "scripts" / HELPER.name)
        output = io.StringIO()
        with patch.object(sys, "argv", [self.helper.__file__, *args]), \
                patch.object(sys.stdin, "isatty", return_value=tty), \
                patch.object(getpass, "getpass", return_value=TOKEN, side_effect=prompt) as ask, \
                patch.object(sys, "stdout", output), patch.object(sys, "stderr", output):
            result = self.helper.main()
        if not tty:
            ask.assert_not_called()
        self.assertNotIn(TOKEN, output.getvalue())
        self.assertNotIn(PHRASE, output.getvalue())
        for key in self.keys.values():
            self.assertNotIn(key, output.getvalue())
        self.assertEqual(result, code, output.getvalue())
        if code == 2:
            self.assertFalse(self.called.exists())
        return output.getvalue()

    def enroll(self):
        self.invoke("set", "example", code=0)
        record, = self.home.rglob("*.fernet")
        return record

    def enroll_hpc(self):
        self.invoke("set", "example", "--backend", "passphrase", code=0,
                    prompt=[TOKEN, PHRASE, PHRASE])
        record, = self.home.rglob("*.fernet")
        self.assertNotIn(TOKEN.encode(), record.read_bytes())
        self.assertNotIn(PHRASE.encode(), record.read_bytes())
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.addCleanup(self.helper.native_keyring.assert_not_called)
        return record

    def mock_api(self, status, body):
        connection = self.https.return_value
        connection.__enter__.return_value = connection
        response = connection.getresponse.return_value
        response.__enter__.return_value = response
        response.status = status
        response.read.side_effect = io.BytesIO(body.encode()).read
        response.getheader.return_value = "https://other.example.org/" if status == 302 else None
        return connection

    def test_starter_config_requires_approval_for_each_additional_project(self):
        other = self.shared_projects()
        starter = HELPER.with_name("access.yaml").read_text()
        for root in (self.root, other):
            (root / "config/access.yaml").write_text(starter)
        (self.base / "python").symlink_to(sys.executable)
        args = ("request", "cloudflare", "GET", "/user/tokens/verify")
        self.invoke(*args, tty=False)
        self.helper.native_keyring.assert_not_called()
        self.invoke("set", "cloudflare", code=0)
        self.invoke(*args, root=other, tty=False)
        self.https.assert_not_called()
        with patch("builtins.input", return_value="allow"):
            self.invoke("allow", "cloudflare", root=other, code=0)
        connection = self.mock_api(200, '{"success":true}')
        self.invoke(*args, root=other, tty=False, code=0)
        self.assertEqual(self.https.call_args.args[0], "api.cloudflare.com")
        self.assertEqual(connection.request.call_args.args[:2], ("GET", "/client/v4/user/tokens/verify"))
        self.assertEqual(len(list(self.home.rglob("*.fernet"))), 1)

    def test_api_only_request_uses_bearer_header_and_configured_base(self):
        self.config.write_text(API_CONFIG)
        self.enroll()
        self.invoke("run", "example", "--", "client")
        connection = self.mock_api(200, '{"ok":true}')
        output = self.invoke("request", "example", "GET", "/status?limit=1", tty=False, code=0)
        self.assertEqual(json.loads(output), {"ok": True})
        self.https.assert_called_once()
        self.assertEqual(self.https.call_args.args[0], "api.example.org")
        self.assertGreater(self.https.call_args.kwargs["timeout"], 0)
        connection.request.assert_called_once()
        request = connection.request.call_args
        self.assertEqual(request.args[:2], ("GET", "/v1/status?limit=1"))
        self.assertEqual(request.kwargs["headers"]["Authorization"], f"Bearer {TOKEN}")
        self.assertNotIn("EXAMPLE_TOKEN", os.environ)
        self.assertFalse(self.called.exists())

    def test_api_refuses_invalid_bases_before_enrollment(self):
        for base in ("http://api.example.org", "https://user@api.example.org",
                     "https://", API_BASE + "?query=1", API_BASE + "#fragment"):
            with self.subTest(base=base):
                self.config.write_text(API_CONFIG.replace(API_BASE, base))
                self.invoke("set", "example")
        self.assertFalse(self.keys)
        self.https.assert_not_called()

    def test_api_refuses_unsafe_paths_and_changed_destinations(self):
        self.config.write_text(API_CONFIG)
        self.enroll()
        for path in ("https://other.example.org", "//other.example.org", "/../other",
                     "/%2e%2e/other", "/%252e%252e/other", "/%2fother", "/%5cother",
                     "/status\r\nX-Test: test", "/status#fragment"):
            with self.subTest(path=path):
                self.invoke("request", "example", "GET", path)
        for base in ("https://other.example.org/v1", "https://api.example.org/v2"):
            with self.subTest(base=base):
                self.config.write_text(API_CONFIG.replace(API_BASE, base))
                self.invoke("request", "example", "GET", "/status")
        self.https.assert_not_called()

    def test_api_does_not_follow_redirects_or_print_error_bodies(self):
        self.config.write_text(API_CONFIG)
        self.enroll()
        for status in (302, 403, 500):
            with self.subTest(status=status):
                self.https.reset_mock()
                connection = self.mock_api(status, json.dumps({"detail": TOKEN}))
                self.invoke("request", "example", "GET", "/status", tty=False)
                self.https.assert_called_once()
                connection.request.assert_called_once()

    def test_api_withholds_token_echo_and_non_json_responses(self):
        self.config.write_text(API_CONFIG)
        self.enroll()
        for body in (json.dumps({"echo": TOKEN}), "<html>unexpected</html>"):
            self.mock_api(200, body)
            self.invoke("request", "example", "GET", "/status", tty=False)

    def test_api_writes_accept_json_from_stdin_only(self):
        self.config.write_text(f"example:\n  api_base: {API_BASE}\n")
        self.enroll()
        args = ("request", "example", "POST", "/items")
        self.invoke(*args, '{"name": "demo"}', tty=False)
        with patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"bad input"))):
            self.invoke(*args, "--json-stdin", tty=False)
        self.https.assert_not_called()
        connection = self.mock_api(204, "")
        body = b'{"name": "demo"}'
        with patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(body))):
            self.invoke(*args, "--json-stdin", tty=False, code=0)
        call = connection.request.call_args
        self.assertEqual(call.args, ("POST", "/v1/items"))
        self.assertEqual(call.kwargs["body"], body)
        self.assertEqual(call.kwargs["headers"]["Content-Type"], "application/json")

    def test_hpc_requires_manual_entry_and_matching_passphrases(self):
        args = ("set", "example", "--backend", "passphrase")
        self.invoke(*args, tty=False)
        for phrase, repeat in (("short", "short"), (TOKEN, TOKEN), (PHRASE, PHRASE + " mismatch")):
            self.invoke(*args, prompt=[TOKEN, phrase, repeat])
        self.assertFalse(list(self.home.rglob("*.fernet")))
        self.helper.native_keyring.assert_not_called()

    def test_hpc_interactive_unlock_checks_passphrase_target_and_integrity(self):
        record = self.enroll_hpc()
        original = record.read_bytes()
        args = ("run", "example", "--", "client")
        self.invoke(*args, prompt=[PHRASE + " wrong"])
        self.config.write_text(CONFIG.replace("EXAMPLE_TOKEN", "OTHER_TOKEN"))
        self.invoke(*args, prompt=[PHRASE])
        self.config.write_text(CONFIG)
        self.assertEqual(record.read_bytes(), original)
        record.write_bytes(original[:-12])
        self.invoke(*args, prompt=[PHRASE])
        record.write_bytes(original)
        self.invoke(*args, prompt=[PHRASE], code=17)

    def test_hpc_batch_uses_private_file_without_prompt_or_forwarding_its_path(self):
        self.enroll_hpc()
        path = self.base / "job-passphrase"
        for mode, ending in ((0o400, "\n"), (0o600, ""), (0o600, "\r\n")):
            with self.subTest(mode=mode), patch.dict(os.environ, {JOB_FILE: str(path)}):
                path.write_text(PHRASE + ending)
                path.chmod(mode)
                self.invoke("run", "example", "--", "client", tty=False, code=17)
                self.assertEqual(path.read_bytes(), (PHRASE + ending).encode())
                path.unlink()

    def test_hpc_batch_rejects_missing_unsafe_or_invalid_files(self):
        record = self.enroll_hpc()
        args = ("run", "example", "--", "client")
        self.invoke(*args, tty=False)
        private = self.base / "private"
        private.write_text(PHRASE)
        private.chmod(0o600)
        link = self.base / "link"
        link.symlink_to(private)
        for path in (self.base / "missing", self.base, link, os.path.relpath(private)):
            with self.subTest(path=path), patch.dict(os.environ, {JOB_FILE: str(path)}):
                self.invoke(*args, tty=False)
        for path, mode, contents in (
            (self.root / "job", 0o600, PHRASE),
            (record.parent / "job", 0o600, PHRASE),
            (private, 0o640, PHRASE),
            (private, 0o700, PHRASE),
            (private, 0o600, ""),
            (private, 0o600, PHRASE + "\nsecond line"),
            (private, 0o600, PHRASE + " wrong"),
        ):
            with self.subTest(path=path, mode=mode), patch.dict(os.environ, {JOB_FILE: str(path)}):
                path.write_text(contents)
                path.chmod(mode)
                self.invoke(*args, tty=False)

    def test_cannot_switch_existing_keyring_record_to_passphrase(self):
        record = self.enroll()
        original = record.read_bytes()
        self.invoke("set", "example", "--backend", "passphrase", prompt=[TOKEN, PHRASE, PHRASE])
        self.assertEqual(record.read_bytes(), original)

    def test_cannot_switch_existing_passphrase_record_to_keyring(self):
        record = self.enroll_hpc()
        original = record.read_bytes()
        self.invoke("set", "example")
        self.assertEqual(record.read_bytes(), original)

    def test_private_file_and_child_only_injection_with_literal_arguments(self):
        record = self.enroll()
        self.assertNotIn(TOKEN.encode(), record.read_bytes())
        self.assertEqual(record.stat().st_mode & 0o777, 0o600)
        self.assertEqual(record.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.config.read_text(), CONFIG)
        args = ["--flag", "two words", "--", "$EXAMPLE_TOKEN"]
        for separator in (["--"], []):
            self.invoke("run", "example", *separator, "client", *args, code=17, tty=False)
            self.assertEqual(self.called.read_text().splitlines(), args)
            self.assertNotIn("EXAMPLE_TOKEN", os.environ)

    def test_no_argv_pipe_or_echoing_prompt(self):
        def insecure_prompt(_):
            warnings.warn("fallback", getpass.GetPassWarning)
            return TOKEN

        self.invoke("set", "example", TOKEN)
        self.invoke("set", "example", tty=False)
        self.invoke("set", "example", prompt=insecure_prompt)
        self.assertFalse(self.keys)
        self.assertFalse(list(self.home.rglob("*.fernet")))

    def test_missing_key_and_damaged_file_fail_closed(self):
        record = self.enroll()
        original = record.read_bytes()
        record.write_bytes(original[:-10])
        self.invoke("run", "example", "--", "client")
        record.write_bytes(original)
        self.keys.clear()
        self.invoke("run", "example", "--", "client")
        self.invoke("set", "example")
        self.assertFalse(self.keys)
        self.assertEqual(record.read_bytes(), original)

    def test_unavailable_keyring_does_not_leak_or_overwrite(self):
        record = self.enroll()
        original = record.read_bytes()
        with patch.object(self.helper, "native_keyring", side_effect=RuntimeError(TOKEN)):
            self.assertIn("Unlock", self.invoke("run", "example", "--", "client"))
            self.assertIn("Unlock", self.invoke("set", "example"))
        self.assertEqual(record.read_bytes(), original)

    def test_replacement_preserves_previous_record_on_write_failure(self):
        record = self.enroll()
        original = record.read_bytes()
        with patch.object(os, "replace", side_effect=OSError(TOKEN)):
            self.invoke("set", "example")
        self.assertEqual(record.read_bytes(), original)
        self.assertEqual(list(record.parent.iterdir()), [record])
        self.invoke("set", "example", code=0, prompt=lambda _: "replacement-for-test")
        self.assertNotIn(b"replacement-for-test", record.read_bytes())
        self.assertEqual(len(self.keys), 1)
        self.invoke("run", "example", "--", "client", code=91)

    def test_refuses_private_directory_inside_project(self):
        with patch.dict(os.environ, HOME=str(self.root)):
            self.invoke("set", "example")
        self.assertFalse((self.root / ".config").exists())
        self.assertFalse(self.keys)

    def test_invalid_names_and_ambiguous_yaml(self):
        self.invoke("set", "../example")
        for config in (CONFIG.replace("EXAMPLE_TOKEN", "PATH"),
                       CONFIG.replace("client", "../client"),
                       CONFIG + "  command: client\n", CONFIG + CONFIG,
                       "example: [" + TOKEN):
            with self.subTest(config=config):
                self.config.write_text(config)
                self.invoke("set", "example")
        self.assertFalse(self.keys)

    def test_exact_command_and_enrolled_target_are_required(self):
        self.enroll()
        self.invoke("run", "example", "--", "other")
        self.config.write_text(CONFIG.replace("EXAMPLE_TOKEN", "EXAMPLE_API_KEY"))
        self.invoke("run", "example", "--", "client")
        self.config.write_text(CONFIG)
        moved = self.client.rename(self.base / "another-client")
        self.client.symlink_to(moved)
        self.invoke("run", "example", "--", "client")

    def test_symlinks_and_broad_permissions_are_rejected(self):
        record = self.enroll()
        record.chmod(0o644)
        self.invoke("run", "example", "--", "client")
        record.chmod(0o600)
        for file in (record, self.config):
            with self.subTest(file=file.name):
                target = file.rename(self.base / file.name)
                file.symlink_to(target)
                self.invoke("run", "example", "--", "client")
                file.unlink()
                target.rename(file)

    def test_explicit_commands_allow_python_and_client_only(self):
        self.config.write_text(CONFIG.replace("command: client", "commands: [client, python]"))
        (self.base / "python").symlink_to(sys.executable)
        (self.base / "other").symlink_to(self.client)
        script = self.root / "check.py"
        script.write_text(f'import os\nassert os.environ["EXAMPLE_TOKEN"] == {TOKEN!r}\n')
        self.enroll()
        self.invoke("run", "example", "--", "python", "-I", "-B", str(script), code=0)
        self.assertNotIn("EXAMPLE_TOKEN", os.environ)
        self.invoke("run", "example", "--", "other")
        self.invoke("run", "example", "--", "client", code=17)

    def test_ambiguous_scope_and_commands_fail_before_storage(self):
        for config in (CONFIG + "  scope: users\n", CONFIG + "  commands: [client]\n",
                       CONFIG.replace("command: client", "commands: client"),
                       CONFIG.replace("command: client", "commands: [client, client]")):
            with self.subTest(config=config):
                self.config.write_text(config)
                self.invoke("set", "example")
        self.helper.native_keyring.assert_not_called()
        self.assertFalse(list(self.home.rglob("*.fernet")))

    def test_project_and_user_records_never_substitute_for_each_other(self):
        shared = CONFIG + "  scope: user\n"
        project_record = self.enroll()
        original = project_record.read_bytes()
        self.config.write_text(shared)
        self.invoke("run", "example", "--", "client")
        self.invoke("set", "example", code=0, prompt=lambda _: "different-synthetic-token")
        self.assertEqual(project_record.read_bytes(), original)
        self.assertEqual(len(self.keys), 2)
        self.invoke("run", "example", "--", "client", code=91)
        self.called.unlink()
        self.config.write_text(CONFIG)
        self.invoke("run", "example", "--", "client", code=17)

    def shared_projects(self):
        other = self.base / "elsewhere/project"
        (other / "config").mkdir(parents=True)
        for root in (self.root, other):
            (root / "config/access.yaml").write_text(CONFIG + "  scope: user\n")
        return other

    def test_user_secret_requires_private_project_approval_and_supports_removal(self):
        other = self.shared_projects()
        record = self.enroll()
        original = record.read_bytes()
        self.invoke("run", "example", "--", "client", root=other)
        with patch("builtins.input") as confirm:
            self.invoke("allow", "example", root=other, tty=False)
            confirm.assert_not_called()
            confirm.return_value = "no"
            self.invoke("allow", "example", root=other)
            self.assertEqual(record.read_bytes(), original)
            confirm.return_value = "allow"
            self.invoke("allow", "example", root=other, code=0)
            self.invoke("run", "example", "--", "client", root=other, code=17)
            self.called.unlink()
            confirm.return_value = "remove"
            self.invoke("allow", "example", "--remove", root=other, code=0)
        self.invoke("run", "example", "--", "client", root=other)
        self.invoke("run", "example", "--", "client", code=17)
        self.assertNotIn(TOKEN.encode(), record.read_bytes())
        self.assertEqual(list(self.home.rglob("*.fernet")), [record])

    def test_user_grants_bind_each_executable_path_and_reset_on_rotation(self):
        other = self.shared_projects()
        self.enroll()
        (other / "client").symlink_to(self.client)
        with patch.dict(os.environ, PATH=str(other)), patch("builtins.input", return_value="allow"):
            self.invoke("allow", "example", root=other, code=0)
            self.invoke("run", "example", "--", "client", root=other, code=17)
            self.called.unlink()
        self.invoke("run", "example", "--", "client", root=other)
        self.invoke("set", "example", code=0, prompt=lambda _: "replacement-synthetic-token")
        with patch.dict(os.environ, PATH=str(other)):
            self.invoke("run", "example", "--", "client", root=other)
        self.invoke("run", "example", "--", "client", code=91)

    def test_user_access_can_be_removed_even_after_config_is_deleted(self):
        self.shared_projects()
        self.enroll()
        self.config.unlink()
        with patch("builtins.input", return_value="remove"):
            self.invoke("allow", "example", "--remove", code=0)
        self.config.write_text(CONFIG + "  scope: user\n")
        self.invoke("run", "example", "--", "client")

    def test_approval_does_not_overwrite_concurrent_rotation(self):
        other = self.shared_projects()
        self.enroll()

        def rotate_while_reviewing(_):
            self.invoke("set", "example", code=0, prompt=lambda _: "replacement-for-test")
            return "allow"

        with patch("builtins.input", side_effect=rotate_while_reviewing):
            self.invoke("allow", "example", root=other)
        self.invoke("run", "example", "--", "client", root=other)
        self.invoke("run", "example", "--", "client", code=91)

    def test_user_api_grant_is_bound_to_project_and_destination(self):
        other = self.shared_projects()
        self.enroll()
        config = other / "config/access.yaml"
        config.write_text(API_CONFIG + "  scope: user\n")
        args = ("request", "example", "GET", "/status")
        self.invoke(*args, root=other)
        with patch("builtins.input", return_value="allow"):
            self.invoke("allow", "example", root=other, code=0)
        config.write_text(config.read_text().replace(API_BASE, "https://other.example.org"))
        self.invoke(*args, root=other)
        self.https.assert_not_called()
        config.write_text(API_CONFIG + "  scope: user\n")
        self.mock_api(200, '{"active":true}')
        self.invoke(*args, root=other, tty=False, code=0)
        self.https.assert_called_once()

    def test_shared_passphrase_grant_survives_batch_unlock(self):
        other = self.shared_projects()
        self.enroll_hpc()
        with patch("builtins.input", return_value="allow"):
            self.invoke("allow", "example", root=other, code=0, prompt=lambda _: PHRASE)
        path = self.base / "unlock"
        path.write_text(PHRASE)
        path.chmod(0o400)
        with patch.dict(os.environ, {JOB_FILE: str(path)}):
            self.invoke("run", "example", "--", "client", root=other, tty=False, code=17)

    def test_legacy_project_record_works_without_reentering_token(self):
        import hashlib
        from cryptography.fernet import Fernet

        project = hashlib.sha256(os.fsencode(self.root)).hexdigest()
        key = Fernet.generate_key()
        self.keys["biofolder:" + project, "example"] = key.decode("ascii")
        store = self.home / ".config/biofolder"
        store.mkdir(mode=0o700, parents=True)
        (store / "secrets").mkdir(mode=0o700)
        path = store / "secrets" / f"{project}-example.fernet"
        binding = [str(self.root), "example", "EXAMPLE_TOKEN", str(self.client), str(self.client)]
        original = Fernet(key).encrypt(json.dumps([binding, TOKEN]).encode())
        path.write_bytes(original)
        path.chmod(0o600)
        self.invoke("run", "example", "--", "client", tty=False, code=17)
        self.assertEqual(path.read_bytes(), original)

    def test_projects_with_same_name_and_service_are_isolated(self):
        self.enroll()
        other = self.base / "elsewhere/project"
        (other / "config").mkdir(parents=True)
        (other / "config/access.yaml").write_text(CONFIG)
        self.invoke("run", "example", "--", "client", root=other)
        self.invoke("set", "example", root=other, code=0)
        self.assertEqual(len(self.keys), 2)
        self.assertEqual(len(list(self.home.rglob("*.fernet"))), 2)
