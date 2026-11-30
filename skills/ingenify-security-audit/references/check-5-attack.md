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

First, read the code: find every place a query is built by joining text, including "raw" query helpers in your database library, sort and filter fields, and AI-generated queries. Queries that pass values separately (parameterised queries) are the fix.

Then test with [sqlmap](https://sqlmap.org/) on the test copy. It can damage data.

```bash
# A web address with a value in it
sqlmap -u "http://localhost:3000/search?q=test" --batch --output-dir="<private folder>"

# A page that needs a login: use a TEST COPY session cookie, never a live one
sqlmap -u "http://localhost:3000/search?q=test" --cookie="session=TEST_COPY_COOKIE" --batch --output-dir="<private folder>"

# Forms and JSON requests: save one real test request to a file, then
sqlmap -r <private folder>/request.txt --batch --output-dir="<private folder>"
```

Keep the default `--risk`. Higher risk levels try statements that can change many rows. A saved request file holds a session cookie, so delete it afterwards and keep it out of git.

sqlmap saves results in its own output folder, which can include data it pulled from the test copy. Delete that folder when you finish.

**Read the output.** A redirect to the login page, lots of 401, 403, 404 or 429 errors, or a connection failure means sqlmap never reached the database code, and "not injectable" means nothing. First show the same request works by hand and that the value you are testing changes the response. A clean result covers only the places it really reached. List them.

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

- **PASS:** a scan that demonstrably reached the app, SQL injection tests that demonstrably reached the inputs, every high and medium explained with evidence, and no real serious problem left open. State what was not reached.
- **FAIL:** any confirmed injection or other real serious hole.
- **COULD NOT CHECK:** no safe test copy, or the tools did not reach the app.

A clean scan does not mean the app is safe. Scanners cannot understand who should own what, which is why checks 2, 3 and 4 exist.
