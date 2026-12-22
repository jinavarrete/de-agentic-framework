# Run past releases

Each release has a Git tag. The source links open the exact tree without changing
your checkout. Use the instructions inside that version.

| Version | Source | Release notes | First experiment |
|---|---|---|---|
| v0.1.0 | [Snapshot](https://github.com/jinavarrete/de-agentic-framework/tree/v0.1.0) | [Notes](https://github.com/jinavarrete/de-agentic-framework/releases/tag/v0.1.0) | `make demo` |
| v0.2.0 | [Daily recovery](https://github.com/jinavarrete/de-agentic-framework/tree/v0.2.0) | [Notes](https://github.com/jinavarrete/de-agentic-framework/releases/tag/v0.2.0) | `make recovery-demo WORKSPACE=data/demo-recovery SCENARIO=duplicates` |

## Compare releases side by side

From your clone, create two sibling directories once. This leaves your active branch
and uncommitted changes in place. Choose unused paths.

```sh
git fetch origin --tags
git worktree add --detach ../olist-v010 v0.1.0
git worktree add --detach ../olist-v020 v0.2.0
git worktree list
```

Open each directory in a separate terminal with no other virtual environment active.
Run `uv sync --locked` in each and follow that checkout's README. Both demos use
fixtures and require no Kaggle credentials. Use a fresh recovery workspace per run.

The tag pins code and the dependency lockfile. Real data, secrets and local databases
stay outside Git. Keep each version's generated files separate. Compare the source
hashes in the [recovery report](specs/2026-12-20_v0.2-reliability/recovery-evidence.json)
before comparing real-data results. The v0.1.0 tag predates the architecture drawings
added later to main.
