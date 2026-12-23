# Development pilot · v0.3

## Decision record · 2026-12-22

Start with [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview)
(`claude-haiku-5-5`) at [low effort](https://platform.claude.com/docs/en/build-with-claude/effort).
The task is bounded classification, evidence selection and safe next actions. The host
computes the numbers. This recommendation is based on price and task fit. The initial decision preceded live measurements.

Use the [standard direct Claude API prices](https://platform.claude.com/docs/en/about-claude/pricing)
for global short prompts. The table assumes 8,000 billable input tokens and
1,024 output tokens per call including reasoning, with three calls per investigation.
Rates are USD per million tokens. Other columns are USD. No discounts or taxes assumed.

| Model | Input | Output | One investigation | Five pilot cases | 120 model attempts |
|---|---:|---:|---:|---:|---:|
| Haiku 5.5 | 0.10 | 0.50 | 0.003936 | 0.01968 | 0.47232 |
| Sonnet 5.6 | 2 | 10 | 0.07872 | 0.39360 | 9.44640 |
| Opus 5.6 | 4 | 20 | 0.15744 | 0.78720 | 18.89280 |

These are planning scenarios, not invoices or hard provider limits. At this load
Opus would hit the USD 0.10 attempt and USD 12 campaign limits. The other 120
attempts are local rules. Do not extrapolate performance from this table.

## Rehearse without a key

From the repo root after `uv sync --locked`, run the following in PowerShell 7.

```powershell
uv run --locked --offline python -I -m agents.pilot
```

Default mode is scripted even with credentials present. Every reply is fixed. This
checks transport, traces and accounting only. Never score these results. The five
invented packets cover a clean observation, missing price, missing seller, a repeated
item with missing seller, and an ambiguous failure. No Olist files, private cases,
labels or raw reviews are read. Requests contain instructions, a structured schema,
packet aggregates and any requested lookups. No arbitrary input files are accepted.

## Credentials and authorization

1. Check API billing and access in the [Claude Console](https://platform.claude.com/keys/api-keys).
   Create a dedicated Developer API key scoped to one workspace. Prefer a short
   expiration. Follow the [key guide](https://platform.claude.com/docs/en/get-api-key).
2. Use a fresh PowerShell 7 terminal in the project root. Enter the key only at the
   masked prompt. The variable exists in that process and inherited child processes.
   Do not use a literal key in shell history, a Git file or a chat message.

```powershell
$env:ANTHROPIC_API_KEY = Read-Host -MaskInput 'Developer API key'
-not [string]::IsNullOrWhiteSpace($env:ANTHROPIC_API_KEY)
```

3. The boolean checks presence only. No request has been made. Run the following
   **only after explicit approval** of the payload, model and USD 0.02 pilot ledger.
   Recheck the prices and model access first. Use the same terminal. The direct
   Python invocation avoids dependency installation while the key is present.

```powershell
try {
    .\.venv\Scripts\python.exe -I -m agents.pilot --approve-live-usd-0-02
} finally {
    Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue
}
```

The local ledger under `data/v03-pilot/round-2/live/` persists across attempts. This round has already run and refuses a second launch. A transport
failure or unknown usage stops dispatch with a pending reservation. Do not reset
the ledger to retry. Reconcile with Console first. Model input is screened by byte
size with the schema included. The local guard cannot guarantee the provider's
final token count. Unexpected billing dimensions or usage outside the selected
limits halt the pilot. The separate full campaign is not authorized by this flag.

## What to inspect

Record terminal status, citations, both causes on the compound case, clean and
ambiguous dispositions, token totals, latency and billed amounts from local spans
and provider usage. Investigate integration failures before judging reasoning.
If Haiku misses visible causes or fails to abstain after the interface is verified,
consider Sonnet on development observations under separate approval. Lock one
model before the held-out campaign. Never tune from reserved results.

## First live pilot · 2026-12-22

The maintainer authorized USD 0.02 for five invented packets. Direct model discovery
confirmed access to Claude Haiku 5.5. Used low effort, standard service and the
unchanged development prompt. The CLI halted on the first invalid answer. An
operator then dispatched only the four unstarted cases with the same investigator,
model, limits and ledger. For these four the operator inspected response shape
without retaining raw replies. No retries, case substitutions or held-out cases.

| Observation | Outcome | Calls | Input | Output | Seconds | USD |
|---|---|---:|---:|---:|---:|---:|
| Clean | Invalid, precise reason unavailable | 2 | 2666 | 751 | 13.469 | 0.0006421 |
| Missing price | Invalid abstention with two KPIs | 1 | 1285 | 457 | 13.281 | 0.0003570 |
| Missing seller | Correct cause and action, wrong KPI set | 1 | 1296 | 462 | 2.640 | 0.0003606 |
| Duplicate and missing seller | Invalid abstention with two KPIs | 2 | 2721 | 832 | 5.219 | 0.0006881 |
| Insufficient evidence | Valid abstention requesting the failed check | 1 | 1287 | 186 | 1.468 | 0.0002217 |

Seven calls consumed 9,255 input and 2,688 output tokens. Per-run trace usage
matched all seven SQLite settlements, USD 0.0022695 total at the listed rates.
No open reservations. Provider invoice amounts were not inspected.

Two final decisions met the output contract. Missing seller IDs alone do not alter
GMV or average order value in this experiment. The fifth case met the expected
abstention behavior. The first failure cannot be attributed to a specific field.
This is a development integration check, not a comparative accuracy estimate.

Before freezing the campaign, clarify the allowed fields per disposition and
the distinction between a contract failure and a measurable KPI change. Add
sanitized rejection codes. Keep the original pilot results and require fresh
approval before another paid run.

## Second live pilot · 2026-12-23

The maintainer authorized a new USD 0.02 ceiling for the same five synthetic
packets. Used a separate persistent ledger, the same Haiku 5.5 model, low effort,
standard service and unchanged token limits. No retries or held-out cases.
The CLI now continues after settled format errors, but still stops on safety,
provider or budget failures. No continuation was needed this time.

Development prompt 2 specifies mutually exclusive fields for each disposition
and supplies the KPI definitions and the role of seller ID in the warehouse.
The lineage tool distinguishes individual fields. Rejections log an allowlisted
reason and turn number without copying response text. The scoring criteria were
unchanged.

| Observation | Decision and KPI set | Calls | Input | Output | Seconds | USD |
|---|---|---:|---:|---:|---:|---:|
| Clean | Clean, no action or KPIs | 1 | 1652 | 318 | 9.796 | 0.0003242 |
| Missing price | Schema drift, GMV and average order value | 1 | 1654 | 635 | 3.219 | 0.0004829 |
| Missing seller | Missing seller, no KPI change | 1 | 1665 | 415 | 2.109 | 0.0003740 |
| Duplicate and missing seller | Both causes and actions, both sales KPIs | 2 | 3451 | 1279 | 6.156 | 0.0009846 |
| Insufficient evidence | Abstain and request the failed check | 1 | 1656 | 482 | 2.969 | 0.0004066 |

The five decisions met the output contract (previously two). All three
answerable cases had the expected causes, citations, actions and affected KPI
sets. Only the compound case used the impact tool. It returned BRL +5 GMV,
BRL +2.50 average order value and zero changes for late rate and review score.
The two single faults returned no numeric estimates. Preserve missing estimates
in the coverage denominator whenever the oracle can compute the target.

Six calls used 10,078 input and 3,129 output tokens. All trace-based charges
matched the SQLite settlements by run, with zero pending reservations. Total
USD 0.0025723 at the published rates, versus USD 0.0022695 initially. Mean
latency was 4.85 s versus 7.22 s. The provider invoice was not checked.
These repeated examples informed prompt design and cannot estimate generalization
or demonstrate an advantage over rules. No additional live spend is authorized.
