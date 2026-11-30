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
5. Check uploaded files restore and open.
6. Time the whole thing, from starting to working.
7. Write the steps down so someone could repeat them under stress.
8. Delete the restored copy when done, after the owner says yes.

## D. Keep it true

Do backups alert you when they fail or stop (check 6)? When is the next practice restore?

## Result

- **PASS:** a copy kept away from the server has been restored into a separate place, the data and files were confirmed, and the time is known. Say the date of that restore. An older restore of a different setup does not count.
- **FAIL:** no backups, copies only on the same server, or **nobody has ever restored one**.
- **COULD NOT CHECK:** the owner says a restore happened but there is nothing to show it, or you have no access.
- **NOT APPLICABLE:** the app stores nothing that would matter if lost.
