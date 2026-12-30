"""Exercise the optional token helper with a private HOME and an in-memory keyring."""

import getpass
import importlib.util
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import warnings


HELPER = Path(__file__).resolve().parents[1] / "assets/biofolder_secrets.py"
DEPENDENCIES = ("yaml", "cryptography", "keyring")
TOKEN = "synthetic-token-for-tests"
CONFIG = "example:\n  token_env: EXAMPLE_TOKEN\n  command: client\n"


class MemoryKeyring(dict):
    def get_password(self, account, service):
        return self.get((account, service))

    def set_password(self, account, service, key):
        self[account, service] = key


@unittest.skipUnless(os.name == "posix" and all(importlib.util.find_spec(p) for p in DEPENDENCIES),
                     "requires POSIX and the optional Biofolder secret dependencies")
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
            f'[ "$EXAMPLE_TOKEN" = "{TOKEN}" ] || exit 91\nexit 17\n')
        self.client.chmod(0o700)
        spec = importlib.util.spec_from_file_location("biofolder_secrets", HELPER)
        self.helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.helper)
        self.keys = MemoryKeyring()
        self.helper.native_keyring = lambda: self.keys
        env = patch.dict(os.environ, HOME=str(self.home), PATH=str(self.base),
                         CALL_LOG=str(self.called), clear=True)
        env.start()
        self.addCleanup(env.stop)

    def invoke(self, *args, code=2, tty=True, root=None, prompt=None):
        self.helper.__file__ = str((root or self.root) / "scripts" / HELPER.name)
        output = io.StringIO()
        with patch.object(sys, "argv", [self.helper.__file__, *args]), \
                patch.object(sys.stdin, "isatty", return_value=tty), \
                patch.object(getpass, "getpass", return_value=TOKEN, side_effect=prompt), \
                patch.object(sys, "stdout", output), patch.object(sys, "stderr", output):
            result = self.helper.main()
        self.assertNotIn(TOKEN, output.getvalue())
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

    def test_projects_with_same_name_and_service_are_isolated(self):
        self.enroll()
        other = self.base / "elsewhere/project"
        (other / "config").mkdir(parents=True)
        (other / "config/access.yaml").write_text(CONFIG)
        self.invoke("run", "example", "--", "client", root=other)
        self.invoke("set", "example", root=other, code=0)
        self.assertEqual(len(self.keys), 2)
        self.assertEqual(len(list(self.home.rglob("*.fernet"))), 2)
