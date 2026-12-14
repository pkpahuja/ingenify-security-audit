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


    def test_every_key_on_a_line_is_counted(self):
        one, two = fake("sk_" + "live_"), fake("sk_" + "live_", 40, "Z9y8X7w6")
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "app.js", f'a="{one}"; b="{two}";\n')
            _, out = run(find_secrets, [folder])
        self.assertIn("SECRET, must not be here: 2", out)

    def test_unreadable_binary_files_are_listed(self):
        with tempfile.TemporaryDirectory() as folder:
            write(folder, "ok.js", "const a = 1;")
            write(folder, "data.bin", "abc\x00def")
            write(folder, "logo.png", "\x00\x00")
            _, out = run(find_secrets, [folder])
        self.assertIn("data.bin  (not a text file)", out)
        self.assertIn("media not read: 1", out)

    def test_utf16_files_are_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "wide.txt")
            with open(path, "w", encoding="utf-16") as handle:
                handle.write("key " + fake("sk_" + "live_"))
            code, _ = run(find_secrets, [folder])
        self.assertEqual(code, 1)

    def test_show_hides_keys_and_keeps_the_code(self):
        body = "MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSj"
        hidden = [fake("sk_" + "live_"), fake_jwt("service_role"), "hunter2hunter2", "plain-words-only-secret",
                  "s3cretPassw0rd", body, fake("", 32, "q7W2e9R4")]
        text = "\n".join([
            f'const CHECKOUT = {{ server: "{hidden[0]}" }};',
            f"const t = '{hidden[1]}'",
            f'db = "postgres://admin:{hidden[2]}@db.example.com/app"',
            f'SESSION_SECRET = "{hidden[3]}"',
            f"password: {hidden[4]}",
            "-----BEGIN " + "PRIVATE KEY-----", hidden[5], "-----END " + "PRIVATE KEY-----",
            f'x = "{hidden[6]}"',
            "function handleCustomerRequest(me) { if (me.role !== 'owner') return 403; }",
        ])
        with tempfile.TemporaryDirectory() as folder:
            path = write(folder, "app.js", text)
            code, out = run(find_secrets, ["--show", path])
        self.assertEqual(code, 0)
        for value in hidden:
            self.assertNotIn(value, out)
        self.assertIn("function handleCustomerRequest(me) { if (me.role !== 'owner') return 403; }", out)
        self.assertIn("const CHECKOUT = { server:", out)
        self.assertEqual(len(out.splitlines()), len(text.splitlines()))

    def test_show_refuses_env_and_key_files(self):
        value = fake("", 24, "q7W2e9R4")
        with tempfile.TemporaryDirectory() as folder:
            for name in (".env", ".env.production", "prod.env", "server.pem"):
                path = write(folder, name, "SECRET=" + value)
                code, out = run(find_secrets, ["--show", path])
                self.assertEqual(code, 2)
                self.assertNotIn(value, out)


    def test_sample_env_files_are_shown_with_keys_hidden(self):
        value = fake("sk_" + "live_")
        with tempfile.TemporaryDirectory() as folder:
            for name in (".env.example", ".env.sample", "example.env", ".env.production.example"):
                path = write(folder, name, "# note for readers\nSTRIPE=" + value + "\nPORT=3000\n")
                code, out = run(find_secrets, ["--show", path])
                self.assertEqual(code, 0)
                self.assertIn("note for readers", out)
                self.assertIn("PORT=3000", out)
                self.assertNotIn(value, out)

    def test_sample_env_files_are_scanned_and_a_pasted_key_is_found(self):
        value = fake("sk_" + "live_")
        with tempfile.TemporaryDirectory() as folder:
            write(folder, ".env.example", "STRIPE=" + value + "\n")
            write(folder, ".env.local", "STRIPE=" + value + "\n")
            code, out = run(find_secrets, [folder])
        self.assertEqual(code, 1)
        self.assertNotIn(value, out)
        self.assertIn(".env.example:1", out)
        self.assertNotIn(".env.local:1", out)
        self.assertIn("env file, not opened", out)

    def test_real_env_files_with_an_example_looking_name_stay_closed(self):
        value = fake("", 24, "q7W2e9R4")
        with tempfile.TemporaryDirectory() as folder:
            for name in (".env.example.local", ".env.local", "example.env.production", ".env.exampled"):
                path = write(folder, name, "SECRET=" + value)
                code, out = run(find_secrets, ["--show", path])
                self.assertEqual(code, 2, name)
                self.assertNotIn(value, out)


class CompareEnv(unittest.TestCase):
    def compare(self, local, live):
        with tempfile.TemporaryDirectory() as folder:
            return run(compare_env, [write(folder, "local", local), write(folder, "live", live)])

    def test_names_it_used_to_miss(self):
        url = "redis://" + ":" + "samepassword1" + "@cache.example.com:6379"
        both = f"SMTP_PASS=abc123xyz789\nREDIS_URL={url}\nNEXT_PUBLIC_ADMIN_SECRET=zzzzzzzzzzzz\n"
        code, out = self.compare(both, both)
        self.assertEqual(code, 1)
        self.assertIn("SHARED secrets (give each setup its own): 3", out)
        self.assertNotIn("samepassword1", out)

    def test_same_password_inside_different_addresses(self):
        a = "MONGODB_URI=mongodb://" + "app:" + "onepassword99" + "@local.example.com/db\n"
        b = "MONGODB_URI=mongodb://" + "app:" + "onepassword99" + "@live.example.com/db\n"
        code, out = self.compare(a, b)
        self.assertEqual(code, 1)
        self.assertNotIn("onepassword99", out)

    def test_short_shared_password_is_never_a_pass(self):
        for line in ("ADMIN_PASSWORD=4821\n", "DB_PASSWORD=test\n"):
            code, out = self.compare(line, line)
            self.assertEqual(code, 1, line)

    def test_shared_on_off_switch_is_not_a_secret(self):
        code, _ = self.compare("REQUIRE_TOKEN=true\n", "REQUIRE_TOKEN=true\n")
        self.assertEqual(code, 0)

    def test_unclear_shared_value_is_not_a_pass(self):
        code, _ = self.compare("MAILER=abcdefghijkl\n", "MAILER=abcdefghijkl\n")
        self.assertEqual(code, 3)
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
