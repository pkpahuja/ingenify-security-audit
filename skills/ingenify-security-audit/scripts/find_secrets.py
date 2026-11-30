#!/usr/bin/env python3
"""Look for secret keys in files, without ever printing a key.

Use it on what the browser receives (your build folder), or on any folder.

    python3 find_secrets.py .next/static
    python3 find_secrets.py dist build

It prints the file, the line number and what kind of thing it found.
It never prints the value, not even part of it. It makes no network calls.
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


def scan_line(line):
    """Return a list of (level, kind) for one line. Values are never returned."""
    found = []
    for kind, pattern in SECRET_PATTERNS:
        if re.search(pattern, line):
            found.append(("secret", kind))
    for kind, pattern in CHECK_PATTERNS:
        if re.search(pattern, line):
            found.append(("check", kind))
    for match in JWT_PATTERN.finditer(line):
        found.append(jwt_kind(match.group(0)))
    return sorted(set(found))


def is_env_file(name):
    return name == ".env" or name.startswith(".env.")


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
    missing = [p for p in argv if not os.path.exists(p)]
    if missing:
        print("Could not run. These paths do not exist: " + ", ".join(missing))
        return 2

    secrets, checks, scanned, skipped = [], [], 0, []
    for path in walk(argv):
        if os.path.islink(path):
            skipped.append((path, "link, not followed"))
            continue
        if is_env_file(os.path.basename(path)):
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
        if b"\x00" in data[:4096]:
            continue  # images, fonts and other binary files
        scanned += 1
        for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            for level, kind in scan_line(line):
                (secrets if level == "secret" else checks).append((path, number, kind))

    print(f"Files read: {scanned}")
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
