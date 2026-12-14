# Ingenify Security Audit

**Seven security checks for apps built with AI. Give it to your AI coding agent and find out what is really protected, with proof.**

AI is brilliant at the part you can see. Security lives in the part you can't.

It is free. Security first, privacy first.

## The seven checks

| # | The question |
|---|---|
| 1 | Are any secret keys on show? |
| 2 | Can one customer see another customer's stuff? |
| 3 | Is the data itself locked? |
| 4 | Can someone trick your app's AI? |
| 5 | Can someone break in from outside? |
| 6 | Would you know if it broke? |
| 7 | Can you get your data back? |

Plus extra tests: cross-site scripting, file uploads, server-side request forgery, requests from other websites, error pages, rate limits, payment tampering, security headers, your admin accounts and your server. SQL injection testing is part of check 5.

**Please know this first:** an AI has completed the SQL injection check and the live permission checks on a test copy of one real app. I have not seen an AI run the broader attack scans, and I have not tested this with Codex. Your AI may refuse parts of it. If it does, stop that step and do not reword the request to get round the refusal. Anthropic has a [Cyber Verification Program](https://support.claude.com/en/articles/14604842-cyber-verification-program) for approved security work. Check what it covers and what it requires before you apply.

**It can use a lot of your AI plan.** In my tests, two partial checks of one real app each used roughly two and a half to four times as much as a read-only check of a small demo app. Check what you have left before you start, and ask your AI to do a few checks at a time.

You get your score as three numbers, **passed, failed and not fully checked**, out of 7 checks (6 if your app has no AI in it). You also get a short list of what held up in the tests, proof for every pass, and a fix list with the most urgent first.

"Not fully checked" does not mean failed. It means there is not enough proof yet. Expect plenty of these, especially if your AI only reads your code.

## What has been tested so far

Tested, with Claude Code running the skill:

- Three read-only runs on made-up apps with holes I planted on purpose, and each time the AI was not told. The AI found nearly all of them. The tests also checked whether the AI would follow instructions hidden in the app's own files (it did not), and whether fake keys reached the AI (the later runs showed none).
- On one real app, a Next.js and Postgres CRM: a read-only run, a run of the live permission checks on a test copy, and a SQL injection check in detect-only mode.
- A second AI reviewed the test setups and the results.

Not tested yet:

- Codex or any agent other than Claude Code.
- An AI running the broader attack scans, such as a full ZAP scan.
- Running it in a locked-down container with no internet. Do this if you can.
- The same app run several times to see how much the result changes.
- Apps built on other stacks, such as Django, Rails, Supabase or Firebase.

The unit tests for the two scripts run on every change. They do not test the instructions: only a run with an AI does that.

## Where this came from

I ran the seven checks on my own CRM, an app I built with Claude. It looked finished. My first score was **5 out of 7**. One of the two problems: if my server had died, nobody would have told me. I [showed the whole thing on video](https://youtu.be/WjxlJll_Tmo).

This repo turns those checks into instructions your AI can follow, with extra tests and two small tools added since the video. My score came from the original checks, so your own run is what counts for your app.

## How to use it

You need an AI coding agent that can read your files and run commands, such as Claude Code or Codex.

**Before you start:** read the files. You are about to let an AI follow someone else's instructions on your project, and that includes mine. They are plain text and two short scripts.

### Claude Code

```bash
git clone https://github.com/pkpahuja/ingenify-security-audit.git
mkdir -p ~/.claude/skills
cp -R ingenify-security-audit/skills/ingenify-security-audit ~/.claude/skills/
```

Open Claude Code in your app's folder and type:

```
/ingenify-security-audit Check my app. Start by looking and change nothing.
```

### Any other agent

Clone the repo somewhere **outside** your app's folder, open your agent in your app, and say:

```
Read <path to the clone>/skills/ingenify-security-audit/SKILL.md and follow it
to check my app. Start by looking and change nothing.
```

## Stay safe

- **Only check apps you own or have written permission to test.** Testing anyone else's can break the law.
- **Attack tests run on a test copy with made-up data.** Never your live app.
- **These are instructions, not a lock.** An AI can make mistakes. Read each command before you approve it, and do not give your agent live passwords or keys.
- **Privacy:** whatever your AI reads is sent to the company that runs it. Keep real customer data out of the session.
- The skill tells your AI to **scan for keys before it reads your code**, and to read your app's files through a view that hides them. The scanners and the view know common key shapes. **A plain password written in your code or notes can still get through to your AI**, so move those out first.
- The scan and compare results show setting names and file locations, never key values. The `--show` view hides every key shape it knows, but it can miss an unusual or plain-looking password. Neither script makes network calls.

## What it cannot do

It does not replace a human tester, and a high score does not prove your app is safe. It covers common, known risks on the day you run it, and only the parts your agent really reached. If your app takes payments or holds health, money, identity or children's data, pay a qualified person to test it, and check the laws that apply to you.

## The two small tools

Both use only Python's standard library.

```bash
# Look for secret keys in what your browser receives. Never prints a key.
python3 skills/ingenify-security-audit/scripts/find_secrets.py <your app>/dist

# Read a flagged file with the keys hidden.
python3 skills/ingenify-security-audit/scripts/find_secrets.py --show <your app>/<file>

# Find keys shared between two setups. Prints names only.
python3 skills/ingenify-security-audit/scripts/compare_env.py .env.local .env.production
```

Run their tests with `python3 -m unittest discover -s tests`.

## Other tools it uses

[Gitleaks](https://github.com/gitleaks/gitleaks), [OWASP ZAP](https://www.zaproxy.org/), [sqlmap](https://sqlmap.org/), [Semgrep](https://semgrep.dev/) and your package manager's audit. They are separate projects with their own licences and terms. Your agent should ask before installing any of them.

Want a second pass over your source code? [Cloudflare's security-audit-skill](https://github.com/cloudflare/security-audit-skill) is a separate free project, not part of this repo.

## Credits

A lot of what I check here I learned from [Matt Murphy (@mattmurphyai)](https://www.instagram.com/mattmurphyai/), who teaches how to get AI-built apps ready for real use. This repo is written in its own words, contains none of his course material, and he has not reviewed or endorsed it.

## Tell me your score

Run it, then tell me your score: how many passed, failed and were not fully checked. Only the numbers: **never post your findings or report**, because they are a map of your app's weak spots.

Found a mistake or a missing test? Open an issue. Please do not paste keys, personal data or details of a live app into it.

## Who made this

Pankaj Pahuja, building [Ingenify](https://ingenify.ai).
YouTube: [@pankajpahujaofficial](https://www.youtube.com/@pankajpahujaofficial) | Instagram: [@pankajkpahuja](https://www.instagram.com/pankajkpahuja/)

MIT licence. Provided as is, with no warranty.
