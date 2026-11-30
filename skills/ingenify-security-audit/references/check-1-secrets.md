# Check 1: Are any secret keys on show?

**In plain words:** a key is like a password your app uses to get into other services. If someone finds a secret one, they can use it, and you pay the bill or lose the data.

## A. What the browser receives

Anything sent to the browser can be read by anyone, however it is hidden or minified.

1. Build the app the way it is built for production. A development build can differ. Building runs the project's code, so ask first.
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

- **Git history.** Covered in check 3, because a database key is the worst one to find there.
- **Committed files.** `git ls-files | grep -i -E '(^|/)\.env|\.pem$|\.key$|credential|service.?account'` lists names only. Is `.env` ignored by git?
- **AI tool settings.** Config files for coding agents and MCP servers often hold keys. Check whether they are committed.
- **Logs, screenshots, docs, pasted chat messages.** Ask the owner.
- **On the test copy,** request `/.env` and `/.git/config`. Either one returning content is a FAIL. For the live app, ask the owner to open those two addresses themselves.

## D. One key per setup

If the laptop, the test copy and the live app share a key, a leak from the weakest one is a leak from all of them. With the owner's yes:

```bash
python3 <skill-folder>/scripts/compare_env.py .env.local .env.production
```

It prints setting names only. Where live settings sit in a hosting dashboard, ask the owner to compare them there. Do not ask them to paste values to you.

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
