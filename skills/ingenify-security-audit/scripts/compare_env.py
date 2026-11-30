#!/usr/bin/env python3
"""Find keys that are shared between two setups, without ever showing a key.

    python3 compare_env.py .env.local .env.production

Example of why this matters: if your laptop and your live app use the same
email key, a leak from the laptop is a leak from the live app.

It prints setting NAMES only. It never prints a value, not even part of one.
It reads the two files on your machine and makes no network calls.
Standard library only.

Exit code: 0 = no shared secret values, 1 = something is shared, 2 = could not run.
"""
import re
import sys

LOOKS_SECRET = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSWD|PWD|DSN|WEBHOOK|CREDENTIAL|DATABASE_URL|CONNECTION", re.I)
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
        if len(value) < 8:
            continue  # short values like true, 3000 or production are not keys
        for other in by_value.get(value, []):
            pairs.append((name, other))
    return sorted(pairs)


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

    risky, other = [], []
    for a, b in shared(first, second):
        public = LOOKS_PUBLIC.search(a) or LOOKS_PUBLIC.search(b)
        secret = LOOKS_SECRET.search(a) or LOOKS_SECRET.search(b)
        (risky if secret and not public else other).append((a, b))

    print(f"Settings read: {len(first)} in {argv[0]}, {len(second)} in {argv[1]}")
    print(f"\nSHARED secrets (give each setup its own): {len(risky)}")
    for a, b in risky:
        print(f"  {a}" + ("" if a == b else f"  is the same as  {b}"))
    print(f"\nOther shared values (check they are meant to match): {len(other)}")
    for a, b in other:
        print(f"  {a}" + ("" if a == b else f"  is the same as  {b}"))
    print("\nSettings stored somewhere else (a hosting dashboard, a secrets manager) are not compared.")
    return 1 if risky else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
