# Check 3: Is the data itself locked?

**In plain words:** even if the app blocks the wrong people, the database (where the information is kept) should block them too. Then one forgotten check in the code does not open everything.

Run database queries only with the owner's yes. Prefer the test copy. The queries below read settings, not customer rows.

## A. Postgres and Supabase

**Row-level security** means the database checks, row by row, who is allowed to see or change it.

Which tables have it:

```sql
select n.nspname as schema, c.relname as table_name,
       c.relrowsecurity as rls_on, c.relforcerowsecurity as rls_forced
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where c.relkind in ('r','p')
  and n.nspname not in ('pg_catalog','information_schema')
order by 1, 2;
```

What the rules actually say:

```sql
select schemaname, tablename, policyname, cmd, roles, qual, with_check
from pg_policies
order by 1, 2, 3;
```

Who the app connects as (run this **through the app's own database connection**, not an admin console):

```sql
select current_user, rolsuper, rolbypassrls
from pg_roles
where rolname = current_user;
```

Traps that make rules look on when they do nothing:

- The app connects as a superuser or a role with `BYPASSRLS`. Rules are skipped.
- The app connects as the table's owner. Owners skip the rules unless `FORCE ROW LEVEL SECURITY` is set.
- A policy of `using (true)`, or a rule that only checks "is logged in", lets any signed-in user read every row.
- A weak `with check` on an insert or update policy lets a user write rows into someone else's account, for example by setting the owner field. `with check` is the part that judges the **new** row. (On an update policy with no `with check`, Postgres reuses `using` for the new row. Test inserts and updates, do not assume.)
- The rule trusts something the user can edit. In Supabase, `user_metadata` can be changed by the user. Do not use it to decide access.
- Views normally run with the view owner's rights, which can skip the rules. From Postgres 15, check for `security_invoker = true`.
- `SECURITY DEFINER` functions run with their creator's rights. List them, check each one verifies the caller, and check who may run it.
- Storage has its own rules. A public bucket, or a loose storage policy, exposes files even when tables are locked.

## B. Firebase

Read the rules for Firestore, Realtime Database and Storage, in the repo **and** in the console, because they can differ. `allow read, write: if true;` is a FAIL. So is "any signed-in user" on private data. Test the rules with the local emulator: user B reading and writing A's documents, and a logged-out caller.

## C. Other databases, or an ORM with no database rules

If only the application code separates customers, say so plainly. Check 2 then carries all the weight. For this check, find out:

- whether the database itself has any per-customer rule or separation
- whether the app's database account can do more than the app needs (drop tables, read other databases, create users)

## D. Master keys and doors to the database

- Search for the master key (`service_role`, a secret key, an admin database password) in browser code and public settings. Server code that uses it **skips all the rules**, so every such use needs its own permission check next to it. List each use.
- Can the database be reached from the whole internet? Ask the owner to check the host's network settings.
- Do test and live use different databases and different passwords?

## E. The test

On the test copy, acting as customer B (through the same kind of connection or token the app uses, never an admin console), try to select, insert, update and delete A's rows in each table that holds customer data. Run the same statements as A to show they work.

An admin SQL editor usually skips the rules, so a query that works or fails there tells you nothing.

## F. History: the key you deleted yesterday

Git keeps every saved version. Scan all of it, with values hidden:

```bash
gitleaks git . --redact -v      # the history
gitleaks dir . --redact -v      # files on disk, including ones not committed
```

Always keep `--redact`. The second command also reads local files such as `.env`, so expect hits there and report them by file name only. Gitleaks does not check whether a key still works, and it can miss kinds it does not know. For each hit, say whether it is real or a false alarm and how you know, **without printing it**.

Check other repositories and older projects too. Old projects are where forgotten master keys live.

A real secret in history must be treated as exposed: **replace it first** (revoke it at the provider so the old one stops working), then decide about cleaning history. Removing it from the files does not stop it working. Rewriting history is destructive, so never do it without a clear yes and a backup.

## Result

- **PASS:** the database or its access rules stop customer B (shown by test, with controls) on every table and bucket holding customer data, no master key is reachable from outside the server, and the history scan has no unhandled real secret.
- **FAIL:** a table or bucket with customer data is open to the wrong caller, rules are skipped by the connection serving user requests, a master key is exposed, a real secret in history still works, or customers are separated by application code alone.
- **COULD NOT CHECK:** no safe way to test as another customer, or no access to the live rules.
- **NOT APPLICABLE:** no database or stored data at all.
