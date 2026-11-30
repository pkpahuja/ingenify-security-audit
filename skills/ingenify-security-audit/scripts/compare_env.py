#!/usr/bin/env python3
"""Find keys that are shared between two setups, without ever showing a key.

    python3 compare_env.py .env.local .env.production

Example of why this matters: if your laptop and your live app use the same
email key, a leak from the laptop is a leak from the live app.

It prints setting NAMES only. It never prints a value, not even part of one.
It reads the two files on your machine and makes no network calls.
Standard library only.

Exit code: 0 = nothing of 8 characters or more is shared and no shared secret was found,
1 = a secret is shared, 3 = no clear secret is shared but some shared values need
checking by a person (not a pass yet), 2 = could not run.
"""
import re
import sys

LOOKS_SECRET = re.compile(r"KEY|SECRET|TOKEN|PASS|PWD|DSN|WEBHOOK|CREDENTIAL|PRIVATE|SALT|DATABASE_URL|CONNECTION", re.I)
# A public-looking name does not make these safe.
NEVER_PUBLIC = re.compile(r"SECRET|SERVICE_ROLE|PRIVATE|PASSWORD|PASSWD", re.I)
# An address with a username or password inside it, such as postgres://user:password@host
URL_LOGIN = re.compile(r"://[^\s/@]*:([^\s/@]+)@")
# Under a secret-looking name, only an on/off switch is ignored. Short numbers and words can be real passwords.
SWITCH_WORDS = {"true", "false", "on", "off", "yes", "no", "none", "null"}
# Settings that are made to be public, so sharing them is normally fine.
LOOKS_PUBLIC = re.compile(r"^(NEXT_PUBLIC_|VITE_|REACT_APP_|PUBLIC_|EXPO_PUBLIC_|NUXT_PUBLIC_)|PUBLISHABLE|ANON_KEY|PUBLIC_KEY", re.I)


def read_env(path):
    """Return {name: value}. The values stay in memory and are only compared."""
    values = {}
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            name = name.strip()
            if name.startswith("export "):
                name = name[len("export "):].strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", name):
                values[name] = value
    return values


def shared(first, second):
    """Pairs of names, one from each file, that hold the same non-empty value."""
    by_value = {}
    for name, value in second.items():
        by_value.setdefault(value, []).append(name)
    pairs = []
    for name, value in first.items():
        if not value:
            continue
        for other in by_value.get(value, []):
            pairs.append((name, other, value))
    return sorted(pairs)


def shared_passwords(first, second):
    """Names whose addresses differ but contain the same password."""
    def passwords(values):
        return {name: m.group(1) for name, value in values.items() for m in [URL_LOGIN.search(value)] if m}
    a, b = passwords(first), passwords(second)
    return sorted((x, y) for x in a for y in b if a[x] == b[y] and first[x] != second[y])


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        first, second = read_env(argv[0]), read_env(argv[1])
    except OSError as error:
        print(f"Could not run: {error.strerror}: {error.filename}")
        return 2
    if not first or not second:
        print("Could not run: one of the files has no settings in it, so this result means nothing.")
        return 2

    risky, other, short = [], [], 0
    for a, b, value in shared(first, second):
        has_login = bool(URL_LOGIN.search(value))
        never_public = NEVER_PUBLIC.search(a) or NEVER_PUBLIC.search(b)
        public = (LOOKS_PUBLIC.search(a) or LOOKS_PUBLIC.search(b)) and not never_public
        secret = LOOKS_SECRET.search(a) or LOOKS_SECRET.search(b)
        switch = value.lower() in SWITCH_WORDS
        if has_login or (secret and not public and not switch):
            risky.append((a, b))
        elif len(value) >= 8:
            other.append((a, b))
        else:
            short += 1  # things like true, 3000 or eu
    risky += [pair for pair in shared_passwords(first, second) if pair not in risky]

    print(f"Settings read: {len(first)} in {argv[0]}, {len(second)} in {argv[1]}")
    print(f"\nSHARED secrets (give each setup its own): {len(risky)}")
    for a, b in risky:
        print(f"  {a}" + ("" if a == b else f"  is the same as  {b}"))
    print(f"\nOther shared values (check they are meant to match): {len(other)}")
    for a, b in other:
        print(f"  {a}" + ("" if a == b else f"  is the same as  {b}"))
    if short:
        print(f"\nShort shared values with ordinary names, not judged: {short}")
    print("\nSettings stored somewhere else (a hosting dashboard, a secrets manager) are not compared.")
    if risky:
        return 1
    return 3 if other else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
