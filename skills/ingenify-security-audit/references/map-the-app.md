# Map the app

You cannot protect a door you do not know about. Build this map by reading, then have the owner correct it.

## 1. The stack

Find the framework, the database, how login works, where it is hosted, and the package files and lock files. Say what you found and where.

## 2. The data

List the tables, collections and file storage. For each: does it hold personal data, money data, private business data, or nothing sensitive? Use schema files and migrations. Do not read real rows.

## 3. The people

List every kind of caller. At least:

- a logged-out visitor
- a normal user
- a second normal user, or a second customer or business, if the app separates them
- each higher role (viewer, editor, admin, owner)
- a removed or suspended user
- anything that is not a person: API keys, webhooks, scheduled jobs, the AI assistant

**Starter accounts:** look for accounts made by setup or sample-data code, default or published passwords, and accounts that get created automatically when the database is empty. Could any exist on the live app?

## 4. Every way in

Do not trust the screens to tell you. Search the code. A few places people miss:

| Stack | Look for |
|---|---|
| Next.js | `app/**/route.*`, `pages/api/**`, every `"use server"` function (each one is a public endpoint, even if no button calls it), `middleware.*` or `proxy.*` |
| Express, Fastify, Hono | router files, mounted sub-routers, static folders |
| FastAPI, Flask, Django | route decorators, `urls.py`, admin panel, auto-generated API docs |
| Supabase | tables exposed through the data API, database functions callable by RPC, edge functions, storage buckets, realtime channels |
| Firebase | Firestore, Realtime Database and Storage rules, callable and HTTP functions |
| Anything | webhooks, cron jobs, health and debug pages, export and import, password reset, invite links, public share links, signed file links |
| Outside the code | automation tools (n8n, Zapier, Make), serverless functions made for a one-off job, old preview or staging deployments |

## 5. Forgotten doors

Ask the owner directly: "Did you ever set up a helper, webhook, test page or automation for a one-off job?" Then check each one: is it still on, and what can someone do with it without logging in?

This is not theoretical. The author of this skill built a small AI-made helper for a one-off job, named it "delete me", and left it running with no password. For about three months, anyone with the link could read or delete files in his Google Drive. Nothing was broken, so nothing told him.

## 6. Show the map

Give the owner a short table: way in, who should be able to use it, where that is enforced in code (file and line), and "not found" where you could not find any enforcement. Those "not found" rows are where checks 2 and 3 start.
