---
name: architecture-decision
description: Use when adding a dependency, tool or service, choosing between architectural options, or reversing an earlier decision. Writes an ADR in docs/adr/ with context, decision, consequences and the alternatives rejected, and evaluates new dependencies (license, maintenance, footprint, lock-in) before they are added.
---

# Architecture decision records

Decisions that outlive the pull request that made them are written down as ADRs in `docs/adr/`,
using [docs/adr/template.md](../../../docs/adr/template.md). Small decisions go in the spec's
design notes or the PR description instead.

## When an ADR is required

- A new runtime dependency, external tool or service.
- A choice between approaches that constrains future work (execution targets, agent framework,
  semantic layer, storage format).
- Reversing or replacing an accepted ADR.

Dev-only tooling needs a one-line justification in the PR, not an ADR.

## Writing it

1. Next number, kebab-case title: `docs/adr/NNN-short-title.md`.
2. **Context**: the forces at play, with facts verified at the time of writing (versions,
   licenses, limits), each with its date or source.
3. **Decision**: one paragraph, active voice. "We will ..."
4. **Consequences**: what becomes easier, what becomes harder, what we must now watch.
5. **Alternatives considered**: each with the concrete reason it lost. "Not considered" is not
   an alternative.
6. Status: `Proposed` → `Accepted` (by a human) → `Superseded by ADR-NNN`. Accepted ADRs are never
   rewritten; a change of mind is a new ADR that supersedes the old one.
7. Add it to the index in `docs/adr/README.md`.

## Evaluating a new dependency

Answer each line before adding it to `pyproject.toml`:

| Question | Disqualifies when |
|---|---|
| Does the standard library or an existing dependency already do this? | yes, with reasonable effort |
| License compatible with Apache-2.0 distribution? | copyleft or source-available terms that restrict use |
| Maintained? (last release, open-issue response, number of maintainers) | no release in 12 months, single inactive maintainer |
| Footprint (transitive deps, native builds, install size) | disproportionate to the use |
| Lock-in (how hard to remove later) | the core domain would depend on it |
| Verified against current docs, not memory? | not verified |

Record the answers in the ADR (or, for dev tools, the PR) with the date they were checked.
