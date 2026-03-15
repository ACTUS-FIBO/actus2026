# Session Work Report: L4 Legal API for ACTUS Stress Test

**Date:** 2026-03-15 (Singapore time) / 2026-03-15–16 (spanning US Eastern)
**Author:** Meng Wong, with Claude Code
**Audience:** Mark Flood, Pete Rivett, Elisa Kendall, Matt Wilson, ACTUS reviewers

---

## Executive Summary

In a single session, we delivered a working **L4 Legal API** for the ACTUS competition stress test. The API implements IFEMA §5(x) cross-default detection — given a network of master agreements and a default event, it returns the transaction IDs implicated by cross-defaults. The API is live at `dev.jl4.legalese.com`, callable via REST, and has been integrated with Mark's NetworkX simulation and the ACTUS cash flow engine.

**Key deliverables:**

1. **Live REST APIs** — two L4 endpoints deployed at `dev.jl4.legalese.com`:
   - `findCrossDefaults` — IFEMA §5(x) cross-default detection (`ifema-cross-defaults` deployment)
   - `computeCloseOutNetting` — IFEMA §5.1(b) close-out netting (`ifema-close-out-netting` deployment)
2. **L4 source** — `ifema/find-cross-defaults.l4` and `ifema/close-out-netting.l4`, both importing from the IFEMA library
3. **Python bridge** — `src/py/find_cross_defaults.py`, matching Mark's proposed API signature
4. **Full pipeline demo** — `src/py/actus_l4_bridge.py`, NetworkX → L4 → ACTUS → L4 → results
5. **NetworkX demo** — `src/py/demo_networkx_crossdefault.py`, generates network and calls L4
6. **README overhaul** — first-principles IFEMA walkthrough, API docs, diagrams
7. **Diagrams** — cross-default cascade diagram, IFEMA state machines, NetworkX visualizations

Mark confirmed integration is working. His Jupyter notebook (`src/jup/actus.ipynb`) calls our API successfully and returns correct results for Société Générale NY's cross-default cascade across 3 master agreements and 12 transactions.

---

## Architecture Delivered

```
Mark's fxnet.py (NetworkX)
  │  generates 20-bank interbank FX network
  │  with IFEMA schedule terms and ACTUS FXOUT contracts
  │
  ▼
find_cross_defaults.py (Python wrapper)
  │  extracts agreements, transactions, default event from graph
  │  calls L4 REST API (falls back to jl4-cli if service is down)
  │
  ▼
dev.jl4.legalese.com — deployment: ifema-cross-defaults
  │  @export findCrossDefaults (find-cross-defaults.l4)
  │  imports ifema-definitions.l4
  │  IFEMA §5(x) cross-default logic
  │
  ▼
actus_l4_bridge.py (full pipeline)
  │  takes cross-defaulted transaction IDs
  │  calls ACTUS Docker service (localhost:8083) for FXOUT cash flows
  │
  ▼
dev.jl4.legalese.com — deployment: ifema-close-out-netting
  │  @export computeCloseOutNetting (close-out-netting.l4)
  │  imports ifema-section5-closeout.l4, ifema-definitions.l4
  │  IFEMA §5.1(b) close-out netting per currency
  │
  ▼
Result: net settlement amounts per currency
  e.g., NDP receives $1,437,500 USD, owes £1,000,000 GBP
```

---

## Technical Notes

### L4 Service Deployment

The L4 function is deployed to `jl4-service` as a standard deployment bundle:

```bash
# How we deployed it
zip /tmp/ifema-cross-defaults.zip ifema/find-cross-defaults.l4 ifema/ifema-definitions.l4
curl -X POST https://dev.jl4.legalese.com/service/deployments \
  -F "id=ifema-cross-defaults" \
  -F "sources=@/tmp/ifema-cross-defaults.zip"
```

The service auto-discovers the `@export default` function, extracts parameter schemas from the L4 types, and serves it as a REST endpoint. The deployment status can be checked at:

```
GET https://dev.jl4.legalese.com/service/deployments/ifema-cross-defaults
```

The function schema (auto-generated from L4 types) is at:

```
GET https://dev.jl4.legalese.com/service/deployments/ifema-cross-defaults/functions/findCrossDefaults
```

### L4 Source: find-cross-defaults.l4

The L4 file now lives at `ifema/find-cross-defaults.l4` and imports from `ifema-definitions.l4`, grounding the API in the canonical IFEMA type system. It defines simplified "Summary" types for the JSON API boundary, with documented mappings to the full IFEMA types:

- `AgreementSummary` — agreementId, partyA, partyB, threshold (→ IFEMA `Agreement` + `ThresholdAmount`)
- `TransactionSummary` — transactionId, agreementId, amount (→ IFEMA `FXTransaction`)
- `DefaultEventSummary` — transactionId, defaultingParty, amount (→ IFEMA `EventOfDefault` with `CrossDefault` variant)
- `CrossDefaultInput` — wraps all three in a single record (needed for the `@export` function interface)

Bridge functions construct proper IFEMA types from the API inputs:
- `to ifema event type` — builds `EventOfDefaultType.CrossDefault` with `SpecifiedIndebtedness`
- `placeholder party` — constructs a minimal IFEMA `Party` from a LEI string
- `exceeds ifema threshold` — checks against the IFEMA `ThresholdAmount` type

The cross-default algorithm:

1. Find all agreements where the defaulting party is partyA or partyB
2. Filter to agreements where the default amount >= threshold
3. Collect all transaction IDs under those agreements
4. Return the list

The API boundary types use the same JSON field names (`agreementId`, `partyA`, `partyB`, `threshold`, etc.) as the Python wrapper and Mark's notebook expect, so the L4 refactoring is transparent to callers.

### Python Bridge: find_cross_defaults.py

Two backends with automatic fallback:

1. **Primary: jl4-service REST API** — calls `POST .../evaluation` with `fnArguments` payload, parses `contents.fnResult.value` from response
2. **Fallback: jl4-cli batch mode** — shells out to `jl4-cli --batch - --format json`, parses result with regex (the CLI batch output uses Haskell `Show` format rather than clean JSON — there's a spec for fixing this at `l4-ide/main/specs/todo/batch-json-output.md`)

Bug fix committed: Mark hit `KeyError: 'fnResult'` because the service returned an error response with a different JSON shape. Fixed by checking for `ErrorResponse` tag and providing clear error messages. The jl4-cli fallback also now catches `FileNotFoundError` gracefully (Mark doesn't have jl4-cli installed).

Mark's working approach in his notebook: calling curl via `subprocess.run()`, which bypasses both backends entirely and works reliably.

### ACTUS Integration

We brought up the full ACTUS Docker stack locally (`quickstart-docker-actus-rf20.yml`) and verified that FXOUT contract evaluation works end-to-end. The `actus_l4_bridge.py` script calls both the L4 REST API (remote, at dev.jl4.legalese.com) and the ACTUS contract server (local Docker) to demonstrate the complete four-component pipeline.

The ACTUS Docker stack provides:

- **:8083** — ACTUS contract server (Java/Spring Boot, actus-server-rf20)
- **:8082** — Risk factor server (actus-riskserver-ce)
- **:27018** — MongoDB

The contract server accepts FXOUT contracts at `POST /events`:

```json
{
  "contract": {
    "contractType": "FXOUT",
    "contractID": "...",
    "contractRole": "RPA",
    "currency": "GBP",
    "currency2": "USD",
    "notionalPrincipal": 3000000,
    "notionalPrincipal2": 3750000,
    "statusDate": "2026-01-05T00:00:00",
    "contractDealDate": "2026-01-05T00:00:00",
    "maturityDate": "2026-01-07T00:00:00"
  },
  "riskFactors": []
}
```

Returns maturity events with payoff per currency leg. Note: the batch endpoint (`POST /eventsBatch`) uses a different payload shape (`{"contracts": [...]}`) and failed with 400 errors when we tried the single-contract format — use `/events` for single contracts.

### Close-Out Netting (IFEMA §5.1(b))

Implemented in Python in `actus_l4_bridge.py`. For each cross-defaulted transaction:

1. Get ACTUS events (MD events with payoff per currency)
2. Determine direction based on `legal_entity_id` (whether the contract is from the defaulting or non-defaulting party's perspective)
3. Aggregate receivables and payables by currency
4. Net per currency to get the settlement amount

This is a simplified version of the full §5.1(b) calculation (which also includes interest accrual for past-due obligations, present value discounting, and FX conversion to base currency). The full logic is encoded in `ifema/ifema-section5-closeout.l4` and could be deployed as a separate L4 endpoint.

### Diagrams Generated

All in `doc/diagrams/`:

| File | Source | Description |
|------|--------|-------------|
| `crossdefault-cascade.svg` | Graphviz (hand-authored DOT) | Scenario diagram: 3 banks, thresholds, triggered/not-triggered |
| `ifema-graph-2.svg` | `jl4-cli --state-graph` | FX Transaction lifecycle |
| `ifema-graph-4.svg` | `jl4-cli --state-graph` | Delivery Default with cure period |
| `ifema-graph-5.svg` | `jl4-cli --state-graph` | Event of Default → close-out right |
| `ifema-graph-6.svg` | `jl4-cli --state-graph` | Close-Out Obligations → settlement |
| `networkx-master-agreements.png` | matplotlib/NetworkX | 13-bank network with cross-default edges highlighted |
| `networkx-transactions.png` | matplotlib/NetworkX | Transaction network with affected edges in red |

The IFEMA state machine diagrams are auto-generated from the L4 source using `jl4-cli --state-graph --graphviz-format dot`. They update automatically when the L4 encoding changes.

### README Structure

The README now walks through:

1. **Cross-Default Detection: From Legal Text to Live API** — the IFEMA §5 legal analysis
2. **Scenario** — 3 banks, 5 transactions, step-by-step reasoning from the 1997 source text
3. **Try it now** — curl command anyone can paste
4. **From Python** — `find_cross_defaults()` usage
5. **How it works** — actual L4 source (not pseudocode)
6. **NetworkX Integration** — visualizations of the cascade
7. **Why this matters** — positions L4 in the four-component architecture
8. **Extending the API** — table of future endpoints + deployment instructions
9. **Architecture** — the four-component simulation design
10. **Build Status** — what's done vs. planned

---

## Commits (chronological)

| SHA | Description |
|-----|-------------|
| `9610cc8` | Add L4 cross-default detection with Python bridge |
| `0fff92f` | Switch Python bridge to jl4-service REST API |
| `37eac9d` | Update README with cross-default API walkthrough and current status |
| `424534a` | Add IFEMA first-principles walkthrough to README |
| `692852d` | Add diagrams, NetworkX demo, and visual walkthrough |
| `eaef318` | Add NetworkX-generated network visualizations to README |
| `7679092` | Fix Python wrapper error handling for Mark's environment |
| `e2eda28` | Add ACTUS-L4 bridge: full stress test pipeline |
| *(post-submission)* | |
| `18ca361` | Refactor find-cross-defaults.l4: import ifema-definitions, move to ifema/ |
| `7fe63dd` | Add L4 close-out netting endpoint (IFEMA §5.1(b)) |

---

## Known Issues / Future Work

### Resolved (post-submission)

- **~~L4 library architecture~~** ✅: `find-cross-defaults.l4` now imports from `ifema-definitions.l4`. Moved from `src/l4/` to `ifema/` (same directory enables import resolution). API types renamed to `AgreementSummary`, `TransactionSummary`, `DefaultEventSummary` to avoid conflicts with the imported IFEMA `Agreement` type. Bridge functions construct proper IFEMA types (`EventOfDefaultType.CrossDefault`, `SpecifiedIndebtedness`, `ThresholdAmount`) from the simplified API inputs. JSON API is backward-compatible.

- **~~jl4-cli batch JSON output~~** ✅: PR 848 merged, adding `--json` flag to jl4-cli batch mode.

- **~~Close-out netting in L4~~** ✅: New `ifema/close-out-netting.l4` with `@export computeCloseOutNetting`. Accepts signed ACTUS payoff events with perspective flag, classifies into NDP receivables/payables, aggregates per currency, nets per §5.1(b)(iii). Deployed as `ifema-close-out-netting` at `dev.jl4.legalese.com`. Python bridge (`actus_l4_bridge.py`) updated to call L4 endpoint with Python fallback. Pipeline is now NetworkX → L4 → ACTUS → L4 → results.

### Remaining

### Next endpoints to deploy

| Function | IFEMA Section | Source |
|----------|--------------|--------|
| Cherry-picking detection | §5.1(a) "all but not less than all" | `ifema/ifema-main.l4` |
| Settlement payment determination | §5.4 | `ifema/ifema-section5-closeout.l4` |
| Force majeure handling | §6 | `ifema/ifema-section6-force-majeure.l4` |

### ACTUS integration notes

- The ACTUS Docker stack uses images `actusfrf/actus-server-rf20:latest` and `actusfrf/actus-riskserver-ce:latest`. On Linux, you may need `extra_hosts: - "host.docker.internal:host-gateway"` in the docker-compose YAML (see `ACTUS_README.md`).

- The `/events` endpoint (singular contract) works; the `/eventsBatch` endpoint expects `{"contracts": [...], "riskFactors": [...]}` (not a bare array). The risk factor format for cash-settled FXOUT needs the `marketObjectCode` to match the currency pair.

- Mark's `fxnet.py` now includes `augment_fibo()`, `augment_l4()`, and `augment_actus()` functions that attach FIBO node attributes (LEI), L4 edge attributes (IFEMA schedule), and ACTUS edge attributes (FXOUT contract terms) to the NetworkX graphs. Transaction edges include `mast_id` linking to the governing master agreement, `contract_id` (UUID-based), `notional_principal`, `futures_price`, currencies, and dates.

---

## Verification

The full pipeline has been verified end-to-end:

```
$ PYTHONPATH=src/py python3 src/py/actus_l4_bridge.py

Step 3: L4 cross-default detection (IFEMA §5(x))
  Cross-defaulted transactions: 12

Step 4: ACTUS cash flow computation for affected transactions
  24 events computed (12 contracts × 2 currency legs)

Step 5: L4 close-out netting (IFEMA §5.1(b))
  GBP: NDP receivable 18M, payable 19M, net -1M (NDP pays)
  USD: NDP receivable 24M, payable 22.5M, net +1.4M (NDP receives)
```

Mark's notebook (`src/jup/actus.ipynb`) also executes cleanly when run with `PYTHONPATH=src/py`.
