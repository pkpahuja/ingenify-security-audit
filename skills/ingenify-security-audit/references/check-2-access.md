# Check 2: Can one customer see another customer's stuff?

**In plain words:** think of a hotel. Your key card gets you through the front door, but it should only open your own room. Many apps check the front door (the login) and forget to check the rooms.

Broken access control is at the top of the OWASP Top 10 list of web app risks. A scanner usually cannot find it, because it does not know who is meant to own what. You have to test it with two users.

## A. Read the code first

For every way in on your map, find the line that answers both questions **on the server**:

1. Who is asking? (a verified session or token, not a user ID sent by the caller)
2. Are they allowed to do **this action** on **this record**?

Red flags:

- A record is fetched by its ID alone, with no owner or tenant condition.
- The user ID, tenant ID, role or price is taken from the request body, query or a header the caller controls.
- The check happens only in the page, the button, or the browser.
- The check happens only in middleware, with nothing next to the data. Middleware can be misconfigured or skip paths, and frameworks have had bypass bugs. Keep the framework up to date and check again where the data is read.
- A Next.js server action or database function with no check inside it.
- The whole request body is saved to the database, so a caller can add `role`, `owner_id`, `is_admin`, `plan` or `price`.
- A list, search, export, report, count or autocomplete that forgets the owner condition, even though the single-record page has it.
- Files served from guessable or permanent public links.

## B. Test it on the test copy

Make two made-up customers, A and B, with their own records, and one user for each role.

Build a table: **every action x every kind of caller**. Mark what should happen, then test what does happen. Send requests straight to the server (with the app's own request format and each caller's session), because a hidden button is not security.

At minimum, try each of these as B against A's data:

- open, list, search, export
- change and delete
- download and upload files
- change the ID in the address, request body and query
- guess or reuse invite links, share links, password reset links and signed file links
- live updates (websockets and realtime channels): can B subscribe to A's?

Then:

- **Logged out:** the same requests with no session.
- **Lower role:** a view-only user sends a change directly. The server must refuse.
- **Raise yourself:** a normal user sends `role`, `is_admin` or another tenant's ID in create and update requests, then check the stored record.
- **Removed user:** remove a team member who is still logged in. Their next request must fail.
- **Logout:** after logging out, replay an old request. It should fail.
- **Webhooks and API keys:** send a webhook with no signature and a wrong one. Use A's API key on B's records.

## C. The control

For every refused request, show the same request succeeding for the person who is allowed to make it. Then confirm in the test database that the refused request changed nothing. A "not found" screen is not enough if the write happened anyway.

## D. Login basics

Check these while you are here, and report problems under this check:

- Session cookies are `HttpOnly`, `Secure` and have a sensible `SameSite` setting.
- Password reset and invite links expire and work once.
- Login, signup, reset and code-entry have a limit on repeated tries.
- **That limit cannot be used against someone else.** After several wrong passwords for one email, can a stranger lock that person out of signing in? Limits that count the account and the source together are safer than counting the account alone. Test with a made-up account, and clear the lock afterwards.
- Passwords are handled by a trusted library or login service, not by home-made code.
- Admin accounts can use a second step at login.
- **Sensitive account changes need a recent check.** Switching off the second step, changing the email or deleting the account should ask for a fresh password or passkey check, not only a session that is already signed in. To test an old session, you may age one in the throwaway database. List that change in the report.

## Result

- **PASS:** every action was tested against another customer, logged out and lower roles, the server refused each wrong caller, and every control succeeded. Show the table.
- **FAIL:** any wrong caller could read or change anything.
- **COULD NOT CHECK:** actions left untested, or a control did not work. Say which.
- **NOT APPLICABLE:** only if the app truly has one user and no separate data. Logged-out access still needs testing.

Offer to turn the table into automated tests, so a later change cannot quietly open a door.
