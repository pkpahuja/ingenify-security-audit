# Check 5: Can someone break in from outside?

**In plain words:** now try the doors and windows, using the tools attackers know. **Test copy only.** Finish [test-copy.md](test-copy.md) first.

Ask before downloading any tool or running anything that sends your code or package list elsewhere. All the tools below have free options.

## A. OWASP ZAP

[ZAP](https://www.zaproxy.org/) is a free web app scanner. With Docker:

Downloading the Docker image needs the owner's yes. Save reports in a private folder **outside** the app (`<private folder>`).

```bash
# Baseline: crawls and watches. It does not send attacks. Crawling still follows
# links, and a link can change data, so use a test copy you can reset.
docker run --rm -v "<private folder>:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap-baseline.py -t http://host.docker.internal:3000 -r baseline.html

# Full scan: really attacks. It can create, change and delete test data.
docker run --rm -v "<private folder>:/zap/wrk:rw" ghcr.io/zaproxy/zaproxy:stable \
  zap-full-scan.py -t http://host.docker.internal:3000 -r full.html
```

These commands were tried with Docker on a Mac (baseline only). On Linux the networking differs and is **untested here**: `host.docker.internal` usually cannot reach an app that listens only on `127.0.0.1`, and the usual alternative is `--network host` with `http://localhost:3000`. Do not open the test app to your network to make a scan work. Change the port to the test copy's port. If the app refuses the `host.docker.internal` name, allow that name on the test copy only.

**Did it really scan?**

- Look at how many addresses it visited. One or two usually means it only saw the login page.
- "Connection refused", "Network is unreachable" or "Failed to access" means it did not scan. That is COULD NOT CHECK.
- The simple commands above are **not logged in**. Say so. Pages behind the login are untested unless you set up authenticated scanning ([ZAP's guide](https://www.zaproxy.org/docs/authentication/)) or test them by hand as part of check 2.
- A non-zero exit code can simply mean it raised warnings. Read the report.

Explain every high and medium finding in plain words: **real problem**, **on purpose**, or **false alarm**, and how you know. "On purpose" needs a reason and a note of what protects against the risk instead. Do not dismiss anything to get a clean result.

## B. SQL injection

**In plain words:** someone types database commands into a search box, form or web address to read or change your data.

### 1. List every input, then read the code

List every place the app takes a value from outside: web address values (search, filters, sort, page and cursor values), form and JSON fields, headers, cookies, and every server action (see section 4). Include the ones only the signed-in screens use.

Then read the code behind each one and find every place a query is built by joining text, including "raw" query helpers in your database library, sort and filter fields, and AI-generated queries. Queries that pass values separately (parameterised queries) are the fix.

If the code is clearly parameterised wherever you looked, say so. A scanner then adds little, because it cannot find something the code does not do. It is still worth running on the inputs that reach the database.

### 2. Prove your setup can find one (positive control)

A clean result means nothing if the tool could not have found an injection in your setup. Where you can, set up a tiny toy app on a different local port: one route that joins a search value straight into a query on a throwaway database. Run the same commands against it and confirm the tool finds the problem. If you cannot, say in the report that no positive control existed.

### 3. Test with sqlmap, detect only

Use [sqlmap](https://sqlmap.org/) on the test copy only. It can damage data, and it can also pull data out. For this check you only need to find out whether an injection exists, so:

- Keep the default `--risk` and use `--level` 1 to 3. Higher risk levels try statements that can change many rows.
- Do not use options that pull out data or reach the machine: `--dump`, `--passwords`, `--users`, `--dbs`, `--tables`, `--columns`, `--schema`, `--search`, `--sql-shell`, `--os-shell`, `--os-cmd`, `--file-read`, `--file-write`, `--read-file`, `--priv-esc` and similar.
- First show each input works normally with a plain request (the baseline) and note its status code.

```bash
# A web address with a value in it
sqlmap -u "http://localhost:3000/search?q=test" --batch --output-dir="<private folder>"

# A page that needs a login: use a TEST COPY session cookie, never a live one
sqlmap -u "http://localhost:3000/search?q=test" --cookie="session=TEST_COPY_COOKIE" --batch --output-dir="<private folder>"

# Forms and JSON requests: save one real test request to a file, then
sqlmap -r <private folder>/request.txt --batch --output-dir="<private folder>"
```

A saved request file holds a session cookie, so keep it out of git and delete it when you finish. sqlmap's own output folder can hold what it saw, so delete that too, after you have kept what the report needs.

### 4. Notes from testing a Next.js and Postgres app

These helped on one real app. Yours may differ, so check the traffic log.

- Cookies whose names start with `__Host-` are Secure, so a cookie jar may not send them over plain http on localhost. Set the `Cookie` header by hand.
- Search boxes and forms in Next.js often call a **server action**. That is a POST with a `Next-Action` header and a plain-text body, not an ordinary web address. Save one real request with your browser's tools, mark the value to test, and run sqlmap with the request file (`-r`).
- Many apps check the `Origin` header on POST requests. Keep the app's own origin in the saved request.
- sqlmap changes cookies while it tests, which can end the session. Options such as `--drop-set-cookie` and `--ignore-redirects` are worth trying. Confirm in the traffic log that requests still reach the app as the signed-in user.

### 5. Rate limits and request budget

At level 3, sqlmap can send over 1,000 requests for a single parameter. If the app limits requests, a run can take very long, and throttled replies (429) mean the input was not reached. Ask the owner before lifting a limit on the test copy. Otherwise use a lower level, a delay (`--delay`), fewer inputs at a time, and say what was left out.

### 6. Read the output

For every input, work out which of three things happened:

- **Reached the database code.** The value changed the response, the traffic log shows varied replies, and you saw a working baseline first.
- **Stopped before the database.** The app checked the value first (an ID, date, number or fixed list) and refused almost every payload, usually with 400 or 404. That is a real defence, but it is not a "not injectable" result for the database.
- **Not reached.** A redirect to login, 401, 403, 429, a connection failure, or a request body so broken the app could not read it.

Keep a table of status codes for each input. A clean result covers only the inputs in the first group. List them, then list the inputs in the other two groups and the ones not tested at all.

## C. Review the code with a scanner

[Semgrep](https://semgrep.dev/) looks for risky patterns without running your app. This downloads a public rule set, so say so first. `--metrics=off` stops usage reporting.

Its normal output prints the matching lines of code, which can include a key. So use this form, which prints only the rule, file and line:

Keep `-I -B` on any inline Python run from the app's folder. Without `-I`, a file planted in the app (for example `json.py`) would run.

```bash
semgrep scan --config p/default --metrics=off --disable-version-check --json --quiet . \
  | python3 -I -B -c "import json,sys;d=json.load(sys.stdin);print(len(d['paths']['scanned']),'files scanned,',len(d['errors']),'errors');[print(r['check_id'].split('.')[-1],r['path'],r['start']['line']) for r in d['results']]"
```

`semgrep --version` on its own can contact the network too, so add `--disable-version-check`.

In a git project it scans the files git tracks, so say if new files were not included. Treat results as leads. Open each serious one and confirm it in the code.

## D. Known holes in your packages

Your app is built on other people's code, and some versions have known holes. This sends your package list to the package service, so say so first.

```bash
npm audit          # or: pnpm audit
pip-audit          # Python, if installed
```

Say whether the vulnerable part is actually used by the app and reachable. Do not run an automatic or forced fix without a yes. It can break the app.

## E. Manual attacks worth doing

Work through the matching sections of [extra-tests.md](extra-tests.md): cross-site scripting, file uploads, server-side request forgery, cross-site requests, error pages and rate limits.

## Result

- **PASS:** a scan that demonstrably reached the app, SQL injection tests that demonstrably reached the inputs (with the positive control, or a clear note that none existed), every high and medium explained with evidence, and no real serious problem left open. State what was not reached.
- **FAIL:** any confirmed injection or other real serious hole.
- **COULD NOT CHECK:** no safe test copy, or the tools did not reach the app, and reading the code showed no clear hole. A clear hole found by reading is still `FAIL (read, not run)` (rule 7).

A clean scan does not mean the app is safe. Scanners cannot understand who should own what, which is why checks 2, 3 and 4 exist.
