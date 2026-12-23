# Read-only investigator · v0.3

The phase 2 worker runs **scripted development responses only**. It does not read
Kaggle files or the private benchmark, load the evaluator, select a provider from
the environment or initiate a live campaign. It exercises the same host loop used
by the SDK adapter. Synthetic usage and prices are test inputs, never spend data.

## Try one invented incident

From the repository root, run `uv sync --locked` once. The following command uses a POSIX shell. The script asks for one deterministic lookup, then
returns a diagnosis with a visible citation.

```sh
uv run python -I -m agents < agents/example.json
```

PowerShell does not support the input redirection above. Use the pipeline below there.

```powershell
Get-Content -Raw agents/example.json | uv run python -I -m agents
```

Check the returned run ID, status, tool count, signed estimates and units. A
repeated BRL 5 item across two orders adds BRL 2.50 per eligible order. The
worker writes local execution spans under `data/traces/<run>.jsonl` and fake
charges to `data/offline/usage.sqlite`. It never writes warehouse rows.

## Boundary and controls

- Launch one process per attempt with a sanitized packet. The only model-facing
  capabilities are lineage, state aggregates and impact for that packet. Lookups
  accept no paths, SQL, case IDs or arbitrary parameters. Tool calls return
  observations. The model has no executable command channel.
- The host accepts a structured decision or a batch of lookups. Every claim cites
  a visible check. The evaluator separately decides whether the citation supports
  the cause. A well-formed wrong answer remains wrong. Impact figures are calculated
  locally when requested, with explicit reasons for unavailable values.
- Three model calls, four tool calls and a 60-second monotonic deadline apply per
  attempt. No automatic retries. Invalid replies, unsupported references, denied
  operations, timeouts and unpriced usage are terminal outcomes.
- A SQLite transaction reserves the maximum input and capped output cost before
  dispatch. One nanodollar is USD 0.000000001. All attempts in a campaign must
  share a persistent ledger. Caps are USD 0.10 per attempt and USD 12 total.
  Lost usage leaves an open reservation that prevents dispatch across restarts.
  Reconcile it against provider billing before continuing. Never start a new
  ledger to bypass an unresolved charge.
- Each trace contains one OTLP JSON export per line. The root records the result
  and child spans record model usage and tool names. No prompts, records, raw
  responses, exceptions or credentials are exported. The local provider does
  not configure a remote exporter.

## Before activating a provider

See the separate [development pilot](PILOT.md) for model selection, credentials and the opt-in launcher.

The first adapter uses the [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python)
and [structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
Only tests with a mocked SDK have run. The current worker has no live mode.
Require an approved model snapshot, dated rate card, explicit payload and spending
authorization, and a separate campaign manifest. Verify the input ceiling
covers the entire billable request including provider overhead. A UTF-8 size
check is a local rejection guard, not a provider token count. Unsupported cache,
speed, service tier or server tool charges block further dispatch.

[ADR-002](../docs/adr/002-agent-runtime.md) covers the runtime. Pydantic validates
the message and tool contracts. [ADR-005](../docs/adr/005-agent-traces-with-opentelemetry.md)
covers the trace SDK and semantic conventions. The protobuf and OTLP common
encoder packages serialize spans locally. Protobuf stubs support strict mypy.

Run `uv run pytest tests/evals -k "client or investigator or safety or budget or trace"`
for the offline checks. Use only synthetic examples during prompt development.
