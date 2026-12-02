# Lenses

Each lens is one rubric. Inputs are passed as paths; a reviewer opens nothing else.

| Lens | Document | Its references (max 5) | Approved decisions |
|---|---|---|---|
| comprehension | yes | no | no |
| scope-consistency | yes | yes | yes |
| data-model | yes | yes | yes |
| pii-security | yes | yes | yes |

- **References**: relative links and backticked paths in the document that resolve to files in the
  repo, in order of appearance, max 5; list the omitted ones in the report.
- **Approved decisions**: accepted ADRs in `docs/adr/` and the specs in state APPROVED or later
  that the document modifies, passed as paths and sections, never as a summary.

`comprehension` sees only the document on purpose: its value is reading without context. The other
lenses deliberately see the approved decisions, otherwise they cannot notice that the document
contradicts an agreement it does not cite.

## comprehension (CO)

1. Can a newcomer state the goal and the out-of-scope items after one read?
2. Is every term, acronym and metric defined before it is used?
3. Does each section say what to do, not only what exists?
4. Are numbers given with unit, period and source?

## scope-consistency (SC)

1. Does the document stay inside its spec's goals, and is anything outside them listed as out of scope?
2. Does it contradict an accepted ADR or an approved spec without saying so?
3. Does every requirement have an acceptance criterion, and every criterion an origin?
4. Does every plan phase have a verification command and a rollback step?

## data-model (DM)

1. Can the grain of every fact be stated in one sentence, and is it compatible with its inputs?
2. Are join keys identified, with their expected match rate?
3. Are incremental loading, late-arriving data, deletes and idempotency resolved?
4. Is history (SCD) requested where the source cannot provide it?
5. Is an entity used by several domains modeled once as a conformed dimension?
6. Is the impact on existing models, metrics and dashboards stated?

## pii-security (PS)

1. Is every new or changed column that can identify a person tagged in `meta.pii`?
2. Can any output (MCP answer, dashboard, log, eval artifact) expose PII-tagged columns at row level?
3. Are secrets read from the environment only, never from files in the repo, prompts or logs?
4. Does a change to the MCP server or agent tools widen what data or actions are reachable?
