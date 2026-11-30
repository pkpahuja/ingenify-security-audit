# Extra tests

These go beyond the seven. Run the ones that fit the app. Same rules: the owner's app, test copy, made-up data. They are not an eighth check. Where a check's own instructions use one of them, what it finds counts for that check. Report each as PASS, FAIL, COULD NOT CHECK or NOT APPLICABLE with evidence, and put real problems in the fix list.

## Sneaky text in your own fields (cross-site scripting)

Someone saves a bit of code as their name, and it runs when another person opens the page.

- Search the code for places that put raw HTML on the page (`dangerouslySetInnerHTML`, `innerHTML`, `v-html`, `{@html}`, "safe" filters) and for links built from user input (a `javascript:` link runs code).
- Save a harmless marker such as `<img src=x onerror="document.title='XSS-TEST'">` in every field, including file names, then open every place it appears, as another user. Also check emails and PDFs the app creates.
- **Spreadsheet formulas:** save values starting with `=`, `+`, `-` or `@` (for example `=1+1`), export to CSV, open it, and see whether the spreadsheet calculates them.

## File uploads

- Can someone upload an HTML or SVG file that runs code when opened from your domain?
- Is the type checked from the file's contents, not only its name?
- Are size and number of files limited?
- Can a file name such as `../../test` write somewhere else?
- Are private files private, even with the direct link? Do links expire?
- Do photos keep hidden location data that others can download?

## Making your server fetch things (server-side request forgery)

If the app fetches an address a user gives it (link previews, imports, webhooks, image from URL), try `http://localhost`, a private network address, and a redirect that leads to one. The server must refuse. On cloud hosts, internal metadata addresses can hand out credentials, so they must be blocked. Test only against the test copy.

## Requests from other websites

- Send a change request with a different `Origin` and no anti-forgery token, using a logged-in test session. It must not change anything.
- **CORS** (which other websites may read your API): does the server echo back any website's address while also allowing cookies? That is a FAIL.
- Redirect settings such as `?next=` must not send users to another website.

## Odd input and error pages

Send very long text, strange characters, wrong types, huge numbers, negative prices and quantities, and broken JSON. The app should refuse politely, with no crash and no error page showing code, file paths or database messages. Debug mode must be off in production.

## Too many tries

Repeat wrong passwords, code entry, password reset, signup, contact forms and anything that sends a message or costs money. Something should slow or block it. Can a caller dodge the limit by changing a header such as the one that reports their IP address?

## Signed inbound requests (webhooks, inbound email)

Send an unsigned request and one with a wrong signature: both must be refused. Resend an exact copy of a valid request: it must be refused as a replay. Then resend it with the signature's letter case changed. A replay guard that stores the signature as typed can be bypassed this way, because the signature check accepts either case. Use the test copy's own test signing value and never print it.

## Money and business rules

Change the price, plan, quantity, currency or discount in the request. Use a one-time coupon twice at the same moment. Replay a payment success message. The server must work out prices itself and verify payment webhooks by signature, and handle the same event arriving twice.

## Security headers

On the test copy and, with a yes, on the owner's live address (an ordinary page request), check for `Content-Security-Policy`, `Strict-Transport-Security` (live HTTPS only), `X-Content-Type-Options`, `Referrer-Policy` and protection against being framed (`frame-ancestors`). A missing header is a gap to explain, not automatically a break-in.

## Every role against every action

If check 2 did not already cover it: build the full table for every role and API key against every action, including exports and bulk actions, and confirm a removed team member loses access straight away.

## The accounts that control everything

Ask the owner to confirm, without sharing any secret:

- A second step at login (not only a password) on GitHub, hosting, database, domain, DNS, payment, email and AI provider accounts.
- Recovery codes stored safely.
- Old team members, tokens, deploy keys and connected apps removed.
- Branch protection or review on the code that deploys to live, and automated jobs that cannot hand secrets to outside contributions.

## If they run their own server

Ask before connecting. Read-only first.

- Login by SSH key, password login off.
- A firewall, with only the needed ports open. The database port is not open to the internet. Note that Docker can publish ports past some firewall setups, so check from outside.
- Updates being installed.
- Admin panels and automation tools not open to the public without strong login.
- Every automation and webhook listed, with unused ones switched off.

## A second pass over the code

[Cloudflare's security-audit-skill](https://github.com/cloudflare/security-audit-skill) is a separate, free project (MIT licence) that has your AI hunt through source code and then try to disprove its own findings. It is not part of this skill. Read its instructions and requirements first. A full run can use a lot of your AI plan. Treat what it finds as leads to confirm.
