# Check 6: Would you know if it broke?

**In plain words:** if something breaks at two in the morning, who tells you? A warning sent by your server dies with your server.

## A. Find what tells you today

Search the code and ask the owner. For each alert: what triggers it, **what sends it**, where it arrives, and whether anyone would see it.

## B. The questions that find the gaps

1. If the whole server is off, what messages you? It must come from somewhere else.
2. If the site loads but login or the database is broken, would the check notice? A check that only loads the home page can stay green. A health address that really tests the database is better. It must not reveal versions, settings or errors to the public.
3. Do you hear about the things that matter, not only "is the page up": failed emails, failed AI calls, failed background jobs, stopped backups, failed payments, disk filling up, certificates close to expiry, unusual spending?
4. **Silence:** if a scheduled job stops running altogether, nothing fails and nothing is sent. Have each important job check in with an outside service that warns you when the check-in is **missing** (often called a dead man's switch).
5. Would you notice an attack: a burst of failed logins, a sudden jump in requests, a new admin account?
6. If email is the broken part, how would an email alert reach you? Have a second route.

## C. Set up and test

With the owner's yes, help set up an outside uptime check (for example [UptimeRobot](https://uptimerobot.com/), which has a free plan; check its current terms) and a missed-job check. The owner creates the accounts.

Then **send a real test alert** and ask the owner to confirm it arrived on their phone. Test a failure of something that matters too, on the test copy or with the provider's test button. Tell the owner before triggering anything.

## D. Logs

When something goes wrong, can you find out what happened? And check logs do **not** contain passwords, keys, session tokens, reset links or more personal data than needed. Search for logging calls that print whole requests, headers or user objects. Do not paste real log lines containing personal data into the chat.

## Result

- **PASS:** an alert from outside the server has been tested and the owner confirms it reached them, and failures of the things that matter (including stopped backups and jobs) would also reach them.
- **FAIL:** nobody would be told if the server died, or the only warnings come from the thing being watched, or important failures are silent.
- **COULD NOT CHECK:** alerts exist but no test alert has been confirmed received. Also use this when you only read the code and see no outside monitor: an outside monitor usually is not in the code, so a missing line does not prove none exists. Use FAIL when the owner confirms there is none, or that the only warnings come from the system being watched.
