# The test copy

A test copy is a second version of the app that you can safely try to break.

## What it must have

- Its own database, filled with **made-up** data. Never a copy of the live database.
- Its own keys, or fake ones. No live keys.
- No way to send real email, texts, chat messages or webhooks. Use a test mode, a local catcher, or leave the key empty.
- No way to take real payments. Use the payment provider's test mode.
- Scheduled jobs that cannot touch anything real.
- At least two separate customers or businesses, and one user of each role, all made up.

## Prove it is separate

Before the first attack test, show the owner each line with how you checked it. Compare setting names and hosts, never values:

1. Which database does it connect to? Show the host name only, with the username and password removed.
2. Does it share any key with live? Run `python3 <skill-folder>/scripts/compare_env.py <test settings file> <live settings file>` if the owner agrees and both exist.
3. What happens when it tries to send an email or message?
4. Is the payment provider in test mode?
5. What address will scanners hit? It should be one the owner runs, such as `localhost`.

If any answer is "not sure", stop. Fix that first.

## Before anything that writes

Take a copy of the test data so it can be reset. Full scans and injection tools can fill forms with junk, change records or delete them.

## Whose server is it?

Scanning a test copy on the owner's own computer is simplest. For anything hosted, check the host's rules about security testing first. A shared server, a client's site or a no-code platform's domain is not the owner's to scan without permission.
