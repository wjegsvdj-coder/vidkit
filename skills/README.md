# Skills used in this repo

Five capability packs, each small enough to read in one sitting. None of them needs a paid API.

| Skill | What it does | Where it runs |
| --- | --- | --- |
| `memory` | durable facts about the channel, one SQLite file, CLI remember/recall/forget | local + CI |
| `scientific` | turns channel questions into testable experiments with real statistics | local |
| `diagram` | story-beat and pipeline diagrams as SVG, no drawing app | local + README |
| `security` | secret scan, dependency audit, policy gate | GitHub Actions on every push |
| browser use | reading live platform policy pages and competitor metadata | agent browser tool (no install) |

## 1. memory

```bash
python skills/memory/cli.py remember "KathaSutra: no CTA below 10k views" --tag rule
python skills/memory/cli.py recall --tag rule
python skills/memory/cli.py forget 3
```

SQLite at `~/.vidkit/memory.db` (override with `VIDKIT_MEMORY_DB`). Facts are append-only with a
`superseded_by` pointer, so a corrected rule never silently disappears.

## 2. scientific

```bash
python skills/scientific/experiment.py two_prop --a 120 4000 --b 165 4100
python skills/scientific/experiment.py plan --question "does a Roman title beat Devanagari?"
```

Gives a p-value, a confidence interval and the sample size you still need, so a "better" thumbnail
is a decision with numbers instead of a hunch.

## 3. diagram

```bash
python skills/diagram/beats.py films/kamra9/spec.json --out docs/beats.svg
python skills/diagram/pipeline.py --out docs/pipeline.svg
```

Writes standalone SVG (no fonts to install, opens in any browser, embeds in README).

## 4. security

```bash
python skills/security/scan.py .
```

Checks: hard-coded API keys and tokens, `.env` committed, private keys, YouTube/Google key shapes,
high-entropy strings, and a dependency list for audit. Exits non-zero on a finding, so CI blocks the push.

## 5. browser use

The agent has a real browser, so policy and competitor checks happen live instead of from memory:

* YouTube upload / monetisation / AI-disclosure pages before the first upload of a platform
* competitor video pages for title, tags and view counts
* screenshots saved into `docs/` as evidence

It is a tool, not a dependency, so nothing to install.
