"""Tests for the two scripts. All keys here are fake and are built while the test runs,
so no key-shaped text is ever saved in this repo."""
import contextlib
import io
import base64
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "ingenify-security-audit", "scripts"))

import compare_env  # noqa: E402
import find_secrets  # noqa: E402


def fake(prefix, length=40, fill="a1B2c3D4"):
    return prefix + (fill * 20)[:length]


def fake_jwt(role):
    def part(data):
        return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return ".".join([part({"alg": "HS256", "typ": "JWT"}), part({"role": role, "iss": "test"}), "x" * 43])


def run(module, args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = module.main(args)
    return code, out.getvalue()


def write(folder, name, text):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


class FindSecrets(unittest.TestCase):
    def test_finds_secrets_and_never_prints_them(self):
        planted = [
            fake("sk_" + "live_"),
            fake("sk-" + "ant-"),
            fake("sk-" + "proj-"),
            fake("sb_" + "secret_"),
            fake("AK" + "IA", 16, "ABCD1234"),
            fake("gh" + "p_", 36),
            fake_jwt("service_role"),
            "postgres://" + "admin:" + "hunter2hunter2" + "@db.example.com:5432/app",
        ]
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "app.js", "\n".join(f'const k{i} = "{v}";' for i, v in enumerate(planted)))
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 1)
        self.assertIn(f"SECRET, must not be here: {len(planted)}", out)
        for value in planted:
            self.assertNotIn(value, out)
            self.assertNotIn(value[-12:], out)
        self.assertNotIn("hunter2", out)

    def test_public_keys_are_checks_not_secrets(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "app.js", f'a="{fake("pk_" + "live_")}"\nb="{fake_jwt("anon")}"\n')
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 0)
        self.assertIn("SECRET, must not be here: 0", out)
        self.assertIn("CHECK these: 2", out)

    def test_ordinary_code_is_clean(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "app.js", 'const label = "API key"; const task = "sk-eleton"; const url = "https://example.com/a:b";\n')
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 0)
        self.assertIn("SECRET, must not be here: 0", out)

    def test_env_files_are_reported_but_not_opened(self):
        value = fake("sk_" + "live_")
        with tempfile.TemporaryDirectory() as folder:
            write(folder, ".env", "STRIPE=" + value)
            write(folder, "ok.js", "const a = 1;")
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 0)
        self.assertIn("env file, not opened", out)
        self.assertNotIn(value, out)

    def test_nothing_read_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 2)
        self.assertIn("means nothing", out)

    def test_missing_path_is_not_a_pass(self):
        code, _ = run(find_secrets, ["/no/such/folder/here"])
        self.assertEqual(code, 2)


class CompareEnv(unittest.TestCase):
    def test_reports_names_only(self):
        email = fake("re_" + "shared01_", 24)
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "local", f'EMAIL_API_KEY="{email}"\nNEXT_PUBLIC_SITE_KEY=public-value-123\nREGION=europe-west-1\nPORT=3000\nOTHER_KEY=only-local-value\n')
            b = write(folder, "live", f"export MAIL_KEY={email}\nNEXT_PUBLIC_SITE_KEY=public-value-123\nREGION=europe-west-1\nPORT=3000\nOTHER_KEY=only-live-value\n")
            code, out = run(compare_env, [a, b])
        self.assertEqual(code, 1)
        self.assertIn("EMAIL_API_KEY  is the same as  MAIL_KEY", out)
        self.assertIn("SHARED secrets (give each setup its own): 1", out)
        self.assertIn("Other shared values (check they are meant to match): 2", out)
        for value in (email, "public-value-123", "europe-west-1", "only-local-value", "only-live-value"):
            self.assertNotIn(value, out)

    def test_no_shared_secrets(self):
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "local", "API_KEY=aaaaaaaaaaaaaaaa\n")
            b = write(folder, "live", "API_KEY=bbbbbbbbbbbbbbbb\n")
            code, _ = run(compare_env, [a, b])
        self.assertEqual(code, 0)

    def test_empty_file_is_not_a_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            a = write(folder, "local", "# nothing\n")
            b = write(folder, "live", "API_KEY=bbbbbbbbbbbbbbbb\n")
            code, out = run(compare_env, [a, b])
        self.assertEqual(code, 2)
        self.assertIn("means nothing", out)


if __name__ == "__main__":
    unittest.main()
