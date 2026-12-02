---
name: devlog
description: Append a short, factual devlog entry to docs/devlog/ at the end of a work session or when a PR is opened or merged. Use when a session ends, a release is cut, something breaks unexpectedly, or a measurable result is produced.
---

# Devlog

The devlog is the project's public build journal. It records facts, not marketing: what was
built, what broke, what was measured, and what was decided. It is the raw material for release
notes, blog write-ups and anything written about the project later, so accuracy matters more than
polish.

## When to write an entry

- At the end of every work session that changed code, data models, evals or docs.
- When a PR is opened or merged.
- Immediately when something breaks in a surprising way, or when an eval produces a new number
  (do not wait for the end of the session).

## Where

- One file per day: `docs/devlog/YYYY-MM-DD.md`. If the file exists, append a new entry below the
  previous one.
- Keep `docs/devlog/index.md` as a reverse-chronological list of links (newest first).

## Entry template

```markdown
## HH:MM — <short title in plain words>

**Release:** vX.Y (or "unreleased")
**Built:** <1–3 bullets, concrete: modules, models, commands>
**Broke:** <what failed, the actual error or symptom, and the root cause if known; "nothing" is valid>
**Measured:** <numbers with their context: metric, value, baseline, runs, cost; "none" is valid>
**Decided:** <decision + one-line reason; link the ADR or PR if any>
**Next:** <the single next step>
**Links:** <PR, commit, issue, eval JSON>
```

## Rules

- **Facts only.** Copy numbers from eval outputs, logs or test results; never estimate or round
  them up. If a number is not available, write "not measured yet".
- **Always give a number its context:** what it is compared against, how many runs, and the
  dataset or scenario it comes from.
- **Failures are first-class.** Record what broke with the real symptom and cause; do not soften
  or omit it.
- **Short.** An entry should take under a minute to read. No adjectives such as "amazing" or
  "huge".
- **Public-safe.** Only public data and generic patterns. Never mention employers, clients,
  companies, private repositories, credentials, internal URLs or personal information. If
  something you would write touches any of these, leave it out.
- **Do not invent "Next".** If the next step is unclear, write "to decide".
- **Ship it with the work.** Commit the entry in the same branch or PR as the work it describes,
  as its own commit with the Conventional Commits type `docs(devlog): …`.
