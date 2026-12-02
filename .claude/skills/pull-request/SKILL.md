---
name: pull-request
description: Use when committing work or preparing a pull request, by a human or an agent. Scopes the commit to the requested change, runs the gates on exactly what will be committed, writes Conventional Commit messages and a PR description with real evidence. Agents follow it to deliver every change as a branch plus PR, never as a commit on main.
---

# Commit and pull request

## 1. Scope what goes in

- Read `git status` and the diff first. The working tree can contain changes that are not yours
  or not part of this request: leave them alone.
- Stage files explicitly. Never `git add -A` / `git add .` without reading what it would add.
- Never stage data, credentials, `.env*`, or anything git-ignored by force.

## 2. Run the gates on what will be committed

- `make check` (lint, types, tests). For changes under `dbt_project/`: the `dbt-conventions`
  checklist, `dbt build` for the affected selection, and the architecture tests.
- Gates run on the staged content. If you change files after a green run, run again.
- Never bypass hooks (`--no-verify`, `-n`, a different `core.hooksPath`). If a rule is wrong, fix
  the rule in its own reviewed commit.

## 3. Commit message

[Conventional Commits](https://www.conventionalcommits.org/): `<type>(<scope>): <summary>` in
the imperative, lowercase, no period, at most 72 characters. Types: `feat`, `fix`, `refactor`,
`perf`, `test`, `docs`, `build`, `ci`, `chore`. Scopes follow top-level folders (`simulator`,
`dbt`, `agents`, `evals`, ...). The body explains *why*, not what the diff already shows.
One logical change per commit.

## 4. Pull request

Branch names: `<type>/<slug>` for humans, `agent/<agent-name>/<slug>` for agents.

```markdown
## Problem
What is wrong or missing, and how we know. Link the spec: specs/<id>/spec.md

## Change
What this PR does, in a few bullets. Decisions with the rejected alternative.

## Evidence
Commands actually run and their result (copy the summary line, not a claim):
- `make check`: 63 passed
- `dbt build --select slv_orders+`: PASS=41 WARN=0 ERROR=0

## Risk and rollback
What could break, and how to undo it.

## Not done
Verifications pending or not applicable, and why.
```

Do not tick a check that was not run. If tests were skipped or failed, say so in *Evidence*.

## 5. Publishing

Pushing, creating repositories, merging and releasing always need explicit human approval. For
agents, the autonomy policy decides what the approver agent may merge; by default it may not.
