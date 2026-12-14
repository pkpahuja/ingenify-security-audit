#!/usr/bin/env python3
"""Look for secret keys in files, without ever printing a key.

Use it on what the browser receives (your build folder), or on any folder.

    python3 find_secrets.py .next/static
    python3 find_secrets.py dist build

To read a flagged file without seeing the keys in it:

    python3 find_secrets.py --show static/app.js

A scan prints the file, the line number and what kind of thing it found.
It never prints the value, not even part of it. It makes no network calls.
--show prints the file with every key shape it recognises, and other long
code-like text, replaced by [HIDDEN]. It can miss an unusual or plain-looking
password. It will not show .env files or key files. Sample files that are meant
to be shared, such as .env.example, are the one exception: they are scanned and
shown like any other file, because they can hold planted text or a pasted key.
Standard library only.

Exit code: 0 = nothing secret found, 1 = found something secret, 2 = could not run.
"""
import base64
import json
import os
import re
import sys

# Things that must never reach a browser.
SECRET_PATTERNS = [
    ("Stripe secret key", r"\bsk_(?:live|test)_[0-9A-Za-z]{16,}"),
    ("Stripe restricted key", r"\brk_(?:live|test)_[0-9A-Za-z]{16,}"),
    ("Stripe webhook signing secret", r"\bwhsec_[0-9A-Za-z]{24,}"),
    ("Anthropic API key", r"\bsk-ant-[0-9A-Za-z_\-]{20,}"),
    ("OpenAI API key", r"\bsk-(?:proj-|svcacct-|admin-)[0-9A-Za-z_\-]{20,}"),
    ("OpenAI-style API key", r"\bsk-[0-9A-Za-z]{32,}"),
    ("Supabase secret key", r"\bsb_secret_[0-9A-Za-z_\-]{20,}"),
    ("AWS access key ID", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(?:gh[pousr]_[0-9A-Za-z]{36,}|github_pat_[0-9A-Za-z_]{50,})"),
    ("Slack token", r"\bxox[abprs]-[0-9A-Za-z\-]{20,}"),
    ("Slack webhook URL", r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{30,}"),
    ("Discord webhook URL", r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_\-]{40,}"),
    ("Telegram bot token", r"\b\d{8,10}:AA[0-9A-Za-z_\-]{33}"),
    ("SendGrid API key", r"\bSG\.[0-9A-Za-z_\-]{20,}\.[0-9A-Za-z_\-]{30,}"),
    ("Resend API key", r"\bre_[0-9A-Za-z]{8}_[0-9A-Za-z]{20,}"),
    ("Private key block", r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----"),
    ("Database address with a password", r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|rediss|amqps?)://[^\s:/@'\"]*:[^\s@'\"/]{3,}@[^\s'\"]+"),
]

# Often fine in a browser, but only if they are locked down. Reported, not counted as a leak.
CHECK_PATTERNS = [
    ("Google API key (check it is restricted)", r"\bAIza[0-9A-Za-z_\-]{35}"),
    ("Supabase publishable key (safe only if database rules are right)", r"\bsb_publishable_[0-9A-Za-z_\-]{20,}"),
    ("Stripe publishable key (made to be public)", r"\bpk_(?:live|test)_[0-9A-Za-z]{16,}"),
]

JWT_PATTERN = re.compile(r"\beyJ[0-9A-Za-z_\-]{8,}\.eyJ[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{8,}")

# Used only by --show, which hides more than a scan reports. Hiding too much is the safe mistake.
NAMED_VALUE = re.compile(
    r"""(?i)(?:key|secret|token|pass(?:word|wd)?|pwd|credential|salt|dsn|auth)[\w\-]*["']?\s*[:=]\s*(["'`])((?:(?!\1).){6,})\1""")
BARE_VALUE = re.compile(r"""(?i)^\s*(?:export\s+)?[\w.\-]*(?:key|secret|token|pass(?:word|wd)?|pwd|credential|salt|dsn)[\w.\-]*\s*[:=]\s*([^\s"'`(){}\[\],;]{6,})\s*$""")
URL_LOGIN = re.compile(r"://([^\s/@'\"]*:[^\s/@'\"]+)@")
LONG_CODE = re.compile(r"(?<![A-Za-z0-9_+\-])(?=[A-Za-z0-9_+\-]*[0-9])(?=[A-Za-z0-9_+\-]*[A-Za-z])[A-Za-z0-9_+\-]{20,}={0,2}")
KEY_FILE_ENDINGS = (".pem", ".key", ".p12", ".pfx", ".keystore", ".jks")
MEDIA_ENDINGS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".woff", ".woff2", ".ttf", ".otf",
                 ".eot", ".mp3", ".mp4", ".mov", ".webm", ".pdf")

SKIP_FOLDERS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
MAX_BYTES = 20 * 1024 * 1024  # very large files are reported as skipped, never silently


def jwt_kind(token):
    """Read only the 'role' inside a token, to tell a master key from a public one."""
    try:
        middle = token.split(".")[1]
        middle += "=" * (-len(middle) % 4)
        role = str(json.loads(base64.urlsafe_b64decode(middle)).get("role", ""))
    except Exception:
        return ("check", "Login-style token (JWT), work out what it is")
    if role == "service_role":
        return ("secret", "Master database key (service_role token)")
    if role == "anon":
        return ("check", "Public database key (anon token, safe only if database rules are right)")
    return ("check", "Login-style token (JWT), work out what it is")


def find_spans(line):
    """Return [(start, end, level, kind)] for one line, one entry per key found."""
    found = []
    for level, patterns in (("secret", SECRET_PATTERNS), ("check", CHECK_PATTERNS)):
        for kind, pattern in patterns:
            for match in re.finditer(pattern, line):
                found.append((match.start(), match.end(), level, kind))
    for match in JWT_PATTERN.finditer(line):
        level, kind = jwt_kind(match.group(0))
        found.append((match.start(), match.end(), level, kind))
    # If two patterns hit the same text, count it once.
    kept = []
    for span in sorted(found, key=lambda s: (s[0], -(s[1] - s[0]), s[2] != "secret")):
        if not kept or span[0] >= kept[-1][1]:
            kept.append(span)
    return kept


def scan_line(line):
    """Return a list of (level, kind) for one line. Values are never returned."""
    return [(level, kind) for _, _, level, kind in find_spans(line)]


def mask_line(line):
    """Return the line with anything that looks like a key replaced."""
    hide = [(start, end, kind) for start, end, _, kind in find_spans(line)]
    hide += [(m.start(2), m.end(2), "value") for m in NAMED_VALUE.finditer(line)]
    hide += [(m.start(1), m.end(1), "value") for m in BARE_VALUE.finditer(line)]
    hide += [(m.start(1), m.end(1), "login in address") for m in URL_LOGIN.finditer(line)]
    hide += [(m.start(), m.end(), "long code") for m in LONG_CODE.finditer(line)]
    merged = []
    for start, end, kind in sorted(hide):
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end, kind])
    for start, end, kind in reversed(merged):
        line = line[:start] + "[HIDDEN: " + kind + "]" + line[end:]
    return line


def decode(data):
    """Turn file bytes into text, or None if it is not a text file."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    if b"\x00" in data[:4096]:
        return None
    return data.decode("utf-8", "replace")


def show(path):
    """Print one file with keys hidden."""
    name = os.path.basename(path)
    if holds_secrets_by_name(name) or name.lower().endswith(KEY_FILE_ENDINGS):
        print("Not shown: this kind of file exists to hold secrets. Use compare_env.py for settings names.")
        return 2
    if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) > MAX_BYTES:
        print("Not shown: not an ordinary file, or bigger than 20 MB.")
        return 2
    with open(path, "rb") as handle:
        text = decode(handle.read())
    if text is None:
        print("Not shown: this is not a text file.")
        return 2
    inside_private_key = False
    for number, line in enumerate(text.splitlines(), 1):
        if re.search(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----", line):
            inside_private_key = "-----END" not in line
            print(f"{number}: [HIDDEN: private key]")
        elif inside_private_key:
            inside_private_key = "-----END" not in line
            print(f"{number}: [HIDDEN: private key]")
        else:
            print(f"{number}: {mask_line(line)}")
    return 0


def is_env_file(name):
    """Settings files: .env, .env.local, .envrc, prod.env, app.env.production and the like."""
    name = name.lower()
    return name.startswith(".env") or ".env." in name or name.endswith(".env")


EXAMPLE_ENDINGS = (".example", ".sample", ".template", ".dist", ".defaults")
EXAMPLE_ENV_NAMES = ("example.env", "sample.env", "template.env")


def is_example_env_file(name):
    """A sample settings file that is meant to be shared (committed), not a real one."""
    name = name.lower()
    return name in EXAMPLE_ENV_NAMES or (is_env_file(name) and name.endswith(EXAMPLE_ENDINGS))


def holds_secrets_by_name(name):
    return is_env_file(name) and not is_example_env_file(name)


def walk(paths):
    for path in paths:
        if os.path.isfile(path):
            yield path
            continue
        for folder, subfolders, files in os.walk(path):
            subfolders[:] = [s for s in subfolders if s not in SKIP_FOLDERS]
            for name in files:
                yield os.path.join(folder, name)


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    if argv[0] == "--show":
        if len(argv) != 2 or not os.path.exists(argv[1]):
            print("Could not run. Give --show one file that exists.")
            return 2
        return show(argv[1])
    missing = [p for p in argv if not os.path.exists(p)]
    if missing:
        print("Could not run. These paths do not exist: " + ", ".join(missing))
        return 2

    secrets, checks, scanned, skipped, media = [], [], 0, [], 0
    for path in walk(argv):
        if os.path.islink(path):
            skipped.append((path, "link, not followed"))
            continue
        if holds_secrets_by_name(os.path.basename(path)):
            # Report that it is here, but do not open it.
            skipped.append((path, "env file, not opened. If this folder is sent to browsers, that is a leak"))
            continue
        try:
            if os.path.getsize(path) > MAX_BYTES:
                skipped.append((path, "bigger than 20 MB"))
                continue
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError:
            skipped.append((path, "could not be read"))
            continue
        text = decode(data)
        if text is None:
            if path.lower().endswith(MEDIA_ENDINGS):
                media += 1
            else:
                skipped.append((path, "not a text file"))
            continue
        scanned += 1
        for number, line in enumerate(text.splitlines(), 1):
            for level, kind in scan_line(line):
                (secrets if level == "secret" else checks).append((path, number, kind))

    print(f"Files read: {scanned}")
    if media:
        print(f"Images, fonts and other media not read: {media}")
    print(f"\nSECRET, must not be here: {len(secrets)}")
    for path, number, kind in secrets:
        print(f"  {path}:{number}  {kind}")
    print(f"\nCHECK these: {len(checks)}")
    for path, number, kind in checks:
        print(f"  {path}:{number}  {kind}")
    if skipped:
        print(f"\nNot read: {len(skipped)}")
        for path, why in skipped:
            print(f"  {path}  ({why})")
    if scanned == 0:
        print("\nNo files were read, so this result means nothing. Build the app first, or check the path.")
        return 2
    print("\nThis only finds known key shapes. A clean result does not prove there are no secrets.")
    return 1 if secrets else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
