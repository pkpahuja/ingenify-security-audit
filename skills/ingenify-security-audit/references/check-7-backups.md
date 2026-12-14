# Check 7: Can you get your data back?

**In plain words:** a backup you have never restored is a hope. This check passes only when a restore has really worked.

## A. What is backed up

For each kind of data (database, uploaded files, login accounts, settings needed to rebuild): what is backed up, how often, how long copies are kept, and where.

- A database backup often does **not** include uploaded files. Check separately.
- Check what the owner's hosting or database plan really includes today. Do not assume a plan includes backups.
- Two plain questions: how much work could you lose (time since the last good copy), and how long could you be down (time to restore)?

## B. Would the copy survive the disaster?

- A copy only on the same server is not enough.
- Could someone who takes over the server, or the app's account, also delete the backups? Backup storage should have separate access, ideally with versioning or delete protection.
- Is the backup encrypted? Is the key to unlock it kept somewhere that would survive losing the server?
- Who can read the backups? They hold everything.

## C. Restore it

**This uses real data. Get a clear yes first, and agree where it will go.**

1. Restore into a **new, separate, throwaway place**. Never over the live app. Check the target twice before running the command.
2. **Before starting any app against it,** switch off outgoing email, texts, messages, webhooks, payments and scheduled jobs, or cut it off from the network. A restored copy can otherwise email or charge real customers.
3. Keep it where only the owner can reach it. Do not copy it anywhere else without a yes.
4. Do not read customer rows. Compare **counts** per table, check that tables, rules and indexes came back (including row-level security policies), and confirm the newest record time looks right. Let the owner open a few records themselves.
   - **Compare database-level permissions too,** not only tables: who can create objects, and role settings. A plain dump and restore without the create-database option does not carry database-level permissions, so a restored copy may be unable to run later changes until they are applied again.
   - A restore into the same server cannot show whether the roles come back. Say so.
5. Check uploaded files restore and open.
6. Time the whole thing, from starting to working.
7. Write the steps down so someone could repeat them under stress.
8. Delete the restored copy when done, after the owner says yes.

## D. Read how the copies are kept

Read the project's own backup, sync and restore scripts. A restore test can pass while the way copies are kept is still weak.

- Does the off-site copy **mirror deletions** (for example `sync --delete`)? If local copies disappear, the matching off-site copies may go too.
- Does the script delete old copies even when making the new one **failed**?
- Does it depend on the folder it is started from, or use relative paths?
- Does it copy a live database file in a way that can be inconsistent?
- Are uploaded files and the settings needed to rebuild included?
- Can the server's own credentials delete the off-site copies? Is versioning or a delete lock on?

## E. Keep it true

Do backups alert you when they fail or stop (check 6)? When is the next practice restore?

## Result

- **PASS:** a copy kept away from the server has been restored into a separate place, the data and files were confirmed, and the time is known. Say the date of that restore. An older restore of a different setup does not count.
- **FAIL:** no backups, or the owner confirms **nobody has ever restored one**. Also FAIL (read, not run) when the backup code keeps every copy on the same server: say that host snapshots could exist and ask the owner.
- **COULD NOT CHECK:** the owner says a restore happened but there is nothing to show it, you have no access, or the code does not show where copies go and you cannot see host snapshots or copies kept somewhere else. Say what you could not see.
- **NOT APPLICABLE:** the app stores nothing that would matter if lost.

A restore of made-up test data into a throwaway database says nothing about the live backups. Say so in the report.
