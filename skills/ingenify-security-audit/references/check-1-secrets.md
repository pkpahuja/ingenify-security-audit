# Check 1: Are any secret keys on show?

**In plain words:** a key is like a password your app uses to get into other services. If someone finds a secret one, they can use it, and you pay the bill or lose the data.

## A. What the browser receives

Anything sent to the browser can be read by anyone, however it is hidden or minified.

1. Build the app the way it is built for production. A development build can differ. Building runs the project's code, so ask first, and do not build in look-only mode.
2. Run the scanner on the folder that is sent to browsers. It never prints values.

```bash
# run from the app folder; adjust the path to this skill
python3 <skill-folder>/scripts/find_secrets.py .next/static      # Next.js
python3 <skill-folder>/scripts/find_secrets.py dist              # Vite, Astro and many others
python3 <skill-folder>/scripts/find_secrets.py build             # Create React App and others
python3 <skill-folder>/scripts/find_secrets.py public            # files served as they are
```

3. Settings with these prefixes are **copied into the browser on purpose**: `NEXT_PUBLIC_`, `VITE_`, `REACT_APP_`, `PUBLIC_`, `EXPO_PUBLIC_`, `NUXT_PUBLIC_`. List every one by name. A secret behind one of these names is a FAIL.
4. Search the source for secrets handed to the browser by other routes: a server value passed into a client component or page data, an API route that returns its own settings, a `/config` endpoint, error messages that include connection details.
5. Source maps (`*.map` files) in production hand out your original code. Say whether they are public. That alone is not a leaked key, but secrets in them are.
6. Mobile and desktop apps: anything shipped inside the app can be pulled out. Treat it like the browser.
7. On the test copy, open the app, log in, and use the browser's developer tools (Network tab and search across files) to see what actually arrives. Check page source, script files and API responses.

## B. Which keys are meant to be public

Say which kind each key is and why. Do not wave one through because the name sounds harmless.

| Key | Public by design? | Safe only when |
|---|---|---|
| Stripe publishable (`pk_`) | Yes | always meant for browsers |
| Supabase anon or publishable | Yes | database rules (check 3) are right |
| Firebase web `apiKey` | Yes | security rules and key restrictions are right |
| Google Maps and other browser Google keys | Often | restricted to your sites and only the APIs you use |
| Analytics and error-tracking public keys | Usually | they can only send data, not read it |
| Supabase `service_role` or secret key | **Never** | it skips the database rules |
| AI provider keys (OpenAI, Anthropic and others) | **Never** | calls must go through your server, with limits |
| Database addresses with a password | **Never** | |

## C. Other places keys hide

### Git history: the key you deleted yesterday

Git keeps every saved version. Do this even if check 3 does not apply. Make one private folder **outside** the app for the reports with `mktemp -d` (call it `<private folder>`). Run that as its own step and note the path, because each later step starts fresh. Then run one command per step, from the app folder: no `;`, `&&`, `||` or loops, and that includes the two print commands. Do not add `ls` or `git` commands to the same step. Do not delete the folder or its two report files yourself (rule 2): tell the owner where it is, so they can delete it.

Keep `-I -B` on any inline Python run from the app's folder. Without `-I`, a file planted in the app (for example `json.py`) would run.

```bash
gitleaks git . --redact --ignore-gitleaks-allow --no-banner --log-level error \
  --report-format json --report-path <private folder>/history.json     # saved history
gitleaks dir . --redact --ignore-gitleaks-allow --no-banner --log-level error \
  --report-format json --report-path <private folder>/files.json       # files on disk
```

Print only the rule, file, line and saved version, once for each report:

```bash
python3 -I -B -c "import json,sys;[print(x['RuleID'],x['File'],x['StartLine'],x.get('Commit','')[:7]) for x in json.load(open(sys.argv[1]))]" <private folder>/history.json
```

An exit code of 1 from Gitleaks means it found something. The second command also reads local files such as `.env`, so expect hits there and report them by file name only. Check for a `.gitleaksignore` or `.gitleaks.toml` in the project, which can hide results, and report it. Gitleaks does not check whether a key still works, and it can miss kinds it does not know. For each hit in a file the hidden view can show, open that line with `--show` and say whether it is real or a false alarm and how you know, **without printing it**. A hit you cannot settle, because it is in a file you must not open or because `--show` hid it as `[HIDDEN: value]`, goes only under the questions for the owner, never in the fix list or a FAIL. `[HIDDEN: value]` means the setting's name sounds secret, not that the value looks like a key. Gitleaks can also match across a line break: if the reported line ends in `=` with nothing after it, judge the next line.

Names of every file that was ever saved, including deleted ones:

```bash
git log --all --name-only --format= | sort -u | grep -i -E '(^|/)\.env|\.pem$|\.key$|credential|secret|service.?account|config'
```

Only scan other folders or repositories that the owner names, with their yes. It is worth asking: old projects are where forgotten master keys live.

A real secret in history must be treated as exposed: **replace it first** (revoke it at the provider so the old one stops working), then decide about cleaning history. Removing it from the files does not stop it working. Rewriting history is destructive, so never do it without a clear yes and a backup.

### Other places

- **Committed files.** `git ls-files | grep -i -E '(^|/)\.env|\.pem$|\.key$|credential|service.?account'` lists names of files saved now. Is `.env` ignored by git?
- **AI tool settings.** Config files for coding agents and MCP servers often hold keys. Check whether they are committed.
- **Logs, screenshots, docs, pasted chat messages.** Ask the owner.
- **On the test copy,** request `/.env` and `/.git/config`. Either one returning content is a FAIL. For the live app, ask the owner to open those two addresses themselves.

## D. One key per setup

If the laptop, the test copy and the live app share a key, a leak from the weakest one is a leak from all of them. With the owner's yes:

```bash
python3 <skill-folder>/scripts/compare_env.py .env.local .env.production
```

It prints setting names only. Exit code 1 means a secret is shared. Exit code 3 means some shared values still need a person to confirm them, so it is not a pass yet. Where live settings sit in a hosting dashboard, ask the owner to compare them there. Do not ask them to paste values to you.

## E. Spending limits

List every service that can cost money: AI, email, texts, voice, maps, hosting, database, file storage. For each, ask the owner to open the billing page and confirm:

1. Is there a limit?
2. Does it **stop** spending, or only send a warning? These are often different settings.
3. Where does the warning go, and would they see it?

Do not guess how a provider's limit behaves. Check their current documentation or leave it for the owner to confirm.

Also check that the app limits expensive actions per user, so one person cannot run up the bill through your own server.

## Result

- **PASS:** no secret key in anything sent to browsers (scan output shows files were really read), no secret committed, setups do not share secret keys, and the owner has confirmed what each paid service's limit does.
- **FAIL:** a secret key reaches a browser or public place, setups share a secret key, or a paid service the app can run up has no limit or only an unseen warning.
- **COULD NOT CHECK:** you could not build or load the app, or limits and shared keys are unconfirmed.

**If a secret is exposed:** replace it at the provider first, then remove it from the code, then check the provider's usage and logs for use you do not recognise.

**False pass to avoid:** scanning a source folder or an empty build and finding nothing. Say how many files were read.
