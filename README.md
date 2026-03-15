# ACTUS 2026 - Computational Law for Financial Contracts

This repository contains L4 formalizations of financial master agreements, starting with IFEMA 1997 (International Foreign Exchange Master Agreement). The L4 encoding serves as the **Legal API** in a multi-component stress-testing simulation of interbank FX networks.

## Project Context

This work is part of a collaboration (Flood, Kendall, Rivett, Wilson, Wong) to demonstrate feasibility of parsing and modeling financial contracts in machine-readable format, capturing: (a) promised cash flows, (b) legal commitments and contingencies, and (c) descriptive metadata for accounting and reporting. The proof of concept focuses on spot and forward FX contracts governed by IFEMA.

## Cross-Default Detection: From Legal Text to Live API

### The Legal Problem

When a bank defaults on an FX transaction, the immediate counterparty can exercise close-out rights under their bilateral IFEMA. But the default can also **cascade** to the defaulting bank's *other* master agreements with *other* counterparties — a cross-default. Understanding this cascade is critical for systemic risk analysis.

The following walkthrough traces the logic from the IFEMA 1997 source text through a concrete scenario, then shows how the same logic is formalized in L4 and served as a callable API.

### Scenario

Three banks maintain bilateral IFEMA master agreements, each with a negotiated Threshold Amount (IFEMA Schedule Part VIII):

| Agreement | Parties       | Threshold Amount |
|-----------|---------------|------------------|
| MA-1      | BankA ↔ BankB | $100,000         |
| MA-2      | BankA ↔ BankC | $50,000          |
| MA-3      | BankB ↔ BankC | $200,000         |

Five FX transactions exist under these agreements:

| Transaction | Agreement | Notional |
|-------------|-----------|----------|
| TX-1        | MA-1      | $500,000 |
| TX-2        | MA-1      | $300,000 |
| TX-3        | MA-2      | $400,000 |
| TX-4        | MA-2      | $200,000 |
| TX-5        | MA-3      | $600,000 |

**Event:** BankA fails to deliver $75,000 owed under TX-1.

**Question:** Which transactions are implicated by cross-defaults?

![Cross-Default Cascade Diagram](doc/diagrams/crossdefault-cascade.svg)

### Step 1: The Direct Default (MA-1)

IFEMA §5(i)(A) defines payment default:

> *"the Defaulting Party shall (A) default in any payment when due under the Agreement to the Non-Defaulting Party with respect to any Currency Obligation and such failure shall continue for two (2) Business Days after the Non-Defaulting Party has given the Defaulting Party written notice of non-payment"*

BankB gives written notice. If BankA fails to cure within 2 Business Days, an **Event of Default** exists under MA-1. BankB may then exercise close-out rights under §5.1(a) over *"all, but not less than all, outstanding Currency Obligations"* — both TX-1 and TX-2 are swept into the close-out netting calculation.

This much is straightforward. The interesting question is what happens *beyond* MA-1.

### Step 2: Cross-Default Cascade to MA-2

MA-2 is a **separate** bilateral IFEMA between BankA and BankC. BankC had nothing to do with TX-1. But IFEMA provides mechanisms by which a default under one agreement can cascade to another:

**Mechanism A — §5(x): Specified Indebtedness with Threshold Amount**

> *"(x) by reason of any default... any Specified Indebtedness (being Specified Indebtedness of an amount which, when expressed in the Currency of the Threshold Amount, is in aggregate equal to or in excess of the Threshold Amount) of the Defaulting Party... (A) is not paid on the due date therefor and remains unpaid after any applicable grace period has elapsed"*

"Specified Indebtedness" is defined as *"any obligation... in respect of borrowed money, other than in respect of deposits received."* Strictly speaking, FX delivery obligations are not "borrowed money" — they are currency exchanges, not loans. So a pure reading of §5(x) would say BankA's failure to deliver USD under TX-1 does *not* constitute Specified Indebtedness.

**Mechanism B — §5(xi): Specified Transaction Default (no threshold)**

> *"(xi) the Defaulting Party is in breach of or default under any Specified Transaction and any applicable grace period has elapsed, and there occurs any liquidation or early termination of, or acceleration of obligations under, that Specified Transaction"*

"Specified Transaction" explicitly includes *"foreign exchange transaction"* in its definition. So if BankA's default has led to **liquidation or early termination** under MA-1 (i.e., BankB has exercised close-out), then §5(xi) fires under MA-2 — giving BankC close-out rights. Critically, **§5(xi) has no Threshold Amount test**: any liquidated Specified Transaction triggers it, regardless of size.

**Mechanism C — §5(xiii): Schedule-Negotiated Events**

> *"(xiii) any other condition or event specified in Part IX of the Schedule"*

In practice, banks routinely negotiate additional cross-default triggers in Part IX that reference defaults under other master agreements, often with threshold amounts. This is the mechanism that most closely matches our simulation's threshold-gated model.

### Step 3: MA-3 — Not Implicated

MA-3 is between BankB and BankC. **BankA is not a party to MA-3** and is not a Credit Support Provider for either party. No §5 Event of Default trigger can fire against BankA under MA-3.

The only way MA-3 could be affected is through **secondary contagion**: if losses from the close-out under MA-1 or MA-2 cause BankB or BankC to default on *their* obligations — a separate event analyzed in a subsequent simulation iteration.

### Step 4: Expected Result

| Agreement | BankA is a party? | Trigger                 | Threshold test                                   | Result                                                 |
|-----------|-------------------|-------------------------|--------------------------------------------------|--------------------------------------------------------|
| MA-1      | Yes (Defaulting)  | §5(i)(A) direct default | N/A                                              | **Event of Default** — TX-1, TX-2 subject to close-out |
| MA-2      | Yes               | §5(xi) or §5(xiii)      | If threshold applies: $75K vs $50K → **exceeds** | **Cross-default** — TX-3, TX-4 subject to close-out    |
| MA-3      | **No**            | No trigger possible     | N/A                                              | **Not implicated**                                     |

Transactions implicated by cross-default: **TX-3 and TX-4**.

TX-1 and TX-2 are implicated by the *direct* default, not cross-default. TX-5 is not implicated at all.

### Modeling Choice: Threshold-Gated Cross-Defaults

Our simulation uses a threshold-gated model (matching the §5(x)/§5(xiii) pattern) rather than the threshold-free §5(xi) mechanism. This is a deliberate choice for three reasons:

1. **Realistic practice.** Banks negotiate threshold amounts for cross-default triggers in Part IX, even for FX-related defaults. Thresholds prevent minor operational failures from cascading systemically.

2. **Graduated response.** §5(xi) without thresholds produces binary "everything or nothing" cascades. Thresholds create graduated dynamics: small defaults stay contained; large defaults propagate. This makes the stress test analytically interesting.

3. **Extensible.** The full IFEMA L4 encoding (`ifema-definitions.l4`) models *both* `CrossDefault` (with `SpecifiedIndebtedness` and threshold) and `SpecifiedTransactionDefault` (without threshold) as separate `EventOfDefaultType` variants. The simulation can be configured to use either mechanism per agreement.

### The L4 Formalization

The cross-default logic above is formalized in L4 (`ifema/find-cross-defaults.l4`) as an executable, type-checked specification. The L4 API is **live and callable today** — deployed as a REST endpoint that takes the same inputs (agreements, transactions, default event) and returns the same output (implicated transaction IDs).

### Try it now

**From the command line** (no installation required):

```bash
curl -s -X POST https://dev.jl4.legalese.com/service/deployments/ifema-cross-defaults/functions/findCrossDefaults/evaluation \
  -H "Content-Type: application/json" \
  -d '{
    "fnArguments": {
      "input": {
        "agreements": [
          {"agreementId": "MA-1", "partyA": "BankA", "partyB": "BankB", "threshold": 100000},
          {"agreementId": "MA-2", "partyA": "BankA", "partyB": "BankC", "threshold": 50000},
          {"agreementId": "MA-3", "partyA": "BankB", "partyB": "BankC", "threshold": 200000}
        ],
        "transactions": [
          {"transactionId": "TX-1", "agreementId": "MA-1", "amount": 500000},
          {"transactionId": "TX-2", "agreementId": "MA-1", "amount": 300000},
          {"transactionId": "TX-3", "agreementId": "MA-2", "amount": 400000},
          {"transactionId": "TX-4", "agreementId": "MA-2", "amount": 200000},
          {"transactionId": "TX-5", "agreementId": "MA-3", "amount": 600000}
        ],
        "dflt": {
          "transactionId": "TX-1",
          "defaultingParty": "BankA",
          "amount": 75000
        }
      }
    }
  }'
```

**Response:**

```json
{
  "tag": "SimpleResponse",
  "contents": {
    "fnResult": {
      "value": ["TX-3", "TX-4"]
    }
  }
}
```

BankA defaulted with amount $75,000. The engine checked each master agreement where BankA is a party:
- **MA-1** (BankA–BankB, threshold $100K): *not* cross-defaulted — $75K is below the threshold
- **MA-2** (BankA–BankC, threshold $50K): **cross-defaulted** — $75K exceeds the $50K threshold
- **MA-3** (BankB–BankC): not involved — BankA is not a party

All transactions under cross-defaulted agreements are returned: TX-3 and TX-4 (both under MA-2). BankC may now exercise close-out rights on those transactions.

### From Python

```python
from find_cross_defaults import find_cross_defaults

result = find_cross_defaults(
    masts_json=[
        {"agreementId": "MA-1", "partyA": "BankA", "partyB": "BankB", "threshold": 100000},
        {"agreementId": "MA-2", "partyA": "BankA", "partyB": "BankC", "threshold": 50000},
    ],
    tran_json=[
        {"transactionId": "TX-1", "agreementId": "MA-1", "amount": 500000},
        {"transactionId": "TX-3", "agreementId": "MA-2", "amount": 400000},
    ],
    dflt_json={"transactionId": "TX-1", "defaultingParty": "BankA", "amount": 75000}
)
# result == ["TX-3"]
```

The Python wrapper (`src/py/find_cross_defaults.py`) calls the REST API and falls back to local `jl4-cli` if the service is unreachable. It also provides `find_cross_defaults_from_networkx()` for direct integration with NetworkX graphs.

### How it works: L4 as a legal reasoning engine

The cross-default logic is written in **L4**, a programming language for law. The L4 source (`ifema/find-cross-defaults.l4`) reads like a specification of IFEMA §5(x):

```l4
-- Check whether a single agreement is cross-defaulted by this event.
-- IFEMA §5(x): cross-default on Specified Indebtedness when amount
-- exceeds the Threshold Amount specified in Part VIII of the Schedule.
GIVEN agreement IS A Agreement
      dflt      IS A DefaultEvent
GIVETH A BOOLEAN
DECIDE `is cross defaulted` IF
    partyInvolved AND thresholdExceeded
    WHERE
        partyInvolved MEANS
            `party is in agreement` (dflt's defaultingParty) agreement
        thresholdExceeded MEANS
            (dflt's amount) AT LEAST (agreement's threshold)
```

This is not pseudocode — it is the actual executable specification that the API runs. The L4 toolchain type-checks it, evaluates it, and serves it as a REST endpoint via [jl4-service](https://github.com/smucclaw/l4-ide). Changes to the legal logic are made in L4 and redeployed; the Python layer needs no modification.

"It reads like English!" you say. That's more than a happy accident. Several years of programming language design and implementation went into that.

The L4 toolchain also generates state machine diagrams directly from the regulative rules. Here is the FX Transaction lifecycle from the IFEMA encoding:

| FX Transaction | Delivery Default | Event of Default | Close-Out Obligations |
|:-:|:-:|:-:|:-:|
| ![FX Transaction](doc/diagrams/ifema-graph-2.svg) | ![Delivery Default](doc/diagrams/ifema-graph-4.svg) | ![Event of Default](doc/diagrams/ifema-graph-5.svg) | ![Close Out](doc/diagrams/ifema-graph-6.svg) |

These diagrams are auto-generated from the L4 source — they are not hand-drawn. When the legal logic changes, the diagrams update automatically.

### NetworkX Integration: Visualizing the Cascade

The `demo_networkx_crossdefault.py` script generates Mark's interbank network using `fxnet.py`, assigns IFEMA threshold amounts, simulates a bank default, and calls the L4 API. Here is the output visualized:

| Master Agreement Network | FX Transaction Network |
|:-:|:-:|
| ![Master Agreements](doc/diagrams/networkx-master-agreements.png) | ![Transactions](doc/diagrams/networkx-transactions.png) |

Bank 1 (red node) defaults. Red edges show cross-defaulted agreements/transactions where the default amount exceeds the IFEMA threshold. Gray edges show agreements where the threshold was not exceeded, and light gray shows unrelated agreements.

### Why this matters for the ACTUS simulation

This endpoint is the **L4 Legal API** in the four-component architecture. It answers the legal question: *"Given a default event, which counterparties have actionable cross-default claims, and over which transactions?"*

In the stress test simulation, the flow is:

```
1. NetworkX generates interbank FX network (fxnet.py)
2. ACTUS computes cash flows and detects credit events (CE)
3. L4 determines legal consequences:
   └─ find_cross_defaults() identifies the cascade
      (this endpoint)
   └─ computeCloseOutNetting() calculates net settlement amounts
      (close-out-netting.l4 — live)
   └─ cherry-picking detection validates "all but not less than all"
      (ifema-main.l4 state machine — next endpoint)
4. FIBO maps implicated regulators via SPARQL
5. Mesa orchestrates agent decisions and contagion cascades
```

The L4 layer is the only component that models **strategic behavior under contract law** — not just what the cash flows are, but what each party is *legally entitled to do* when things go wrong, and what consequences follow from each choice.

### Extending the API

The cross-default endpoint is the first of several L4 functions that will be deployed. The IFEMA encoding already contains the logic for:

| Function                         | IFEMA Section                       | Status                      |
|----------------------------------|-------------------------------------|-----------------------------|
| `findCrossDefaults`              | §5(x) cross-default detection       | **Live**                    |
| `computeCloseOutNetting`         | §5.1(b) close-out netting           | **Live**                    |
| Cherry-picking detection         | §5.1(a) "all but not less than all" | Encoded, deployment pending |
| Force majeure handling           | §6                                  | Encoded, deployment pending |
| Settlement payment determination | §5.4                                | Encoded, deployment pending |

To add a new endpoint, write an `@export` function in L4, ZIP it with its dependencies, and POST to the service:

```bash
# Bundle the API file with its IFEMA library dependency
zip bundle.zip ifema/find-cross-defaults.l4 ifema/ifema-definitions.l4
curl -X POST https://dev.jl4.legalese.com/service/deployments \
  -F "id=my-deployment" \
  -F "sources=@bundle.zip"
```

The service auto-discovers exported functions, generates parameter schemas, and serves them as REST endpoints.

---

## Architecture: Four-Component Simulation

The stress test simulation integrates four complementary components:

```
Mesa (orchestrator) -- agent-based modeling framework
  |
  +-- NetworkX (Structural API) -- interbank network topology
  |     Banks are nodes, IFEMA contracts are edges
  |
  +-- ACTUS (Cash Flow API) -- cash flow projections, VaR, mark-to-market
  |
  +-- FIBO (Regulatory API) -- ontological classification, regulator mapping
  |
  +-- L4 (Legal API) -- contractual behavior, decision logic, consequence tracing
```

Each component answers different questions:

| Component    | Question                         | Example                                                        |
|--------------|----------------------------------|----------------------------------------------------------------|
| **NetworkX** | What's the topology?             | "Bank_0 has 7 counterparties"                                  |
| **ACTUS**    | What are the cash flows?         | "Bank_3's VaR is $45M"                                         |
| **FIBO**     | Who regulates this?              | "SEC and FCA are implicated"                                   |
| **L4**       | What are the legal consequences? | "Cherry-picking violates §5.1; close-out netting yields $3.7M" |

### Competency Questions

The simulation aims to answer one key question per facet:

1. **Legal (L4):** Can we itemize all counterparties' contractually defined options in the event of counterparty default, and can we do this at system scale?
2. **Cash flows (ACTUS):** Can we estimate (pre-default) the value at risk for each bank's FX portfolio, and visualize exposures at system scale?
3. **Regulatory (FIBO):** Can we identify all global regulators implicated in a default event, including bank-regulator mappings and aggregate exposure amounts?

## Four Codebases, One Simulation

The simulation draws on four codebases, each maintained by different team members:

```
actus2026/ifema/*.l4                            IFEMA legal logic (Meng)
  |                                             state machine, close-out,
  |  CE (Credit Event) triggers                 deontic rules, netting
  |  EventOfDefault                                     |
  v                                                     |
l4-ide/jl4-core/libraries/actus*.l4             ACTUS cash flow engine (Meng)
  |                                             POF/STF functions, FXOUT
  |  validates against                          terms, schedules
  v                                                     |
actusfrf/                                               |
  +-- actus-dictionary/  (canonical terms)              |
  +-- actus-tests/       (reference test cases)         |
  +-- actus-techspecs/   (formal specification)         |  transpile / bridge
  +-- actus-service/     (Java REST service)            |  to Python
                                                        |
edmcouncil/fibo/                                        |
  +-- ACTUS/             FIBO-ACTUS bridge (Pete/Elisa, |
  |                      Elisa reviewing & completing)  |
  |   ACTUSTaxonomy.rdf  contract types mapped to FIBO  |
  |   ACTUSContractTerms.rdf  data dictionary in OWL    |
  |   ACTUS-examples.ttl FX swap example (SEC EDGAR)    |
  +-- DER/               Derivatives ontology           |
  |   CurrencyContracts.rdf  FX class hierarchy         |
  |   DerivativesMasterAgreements.rdf  IFEMA/ISDA       |
  +-- FND/               Foundations                    |
  |   Agreements/Contracts  parties, obligations        |
  +-- FBC/               Financial Business             v
      DebtAndEquities/CreditEvents  FailureToPay  Mesa/NetworkX simulation
                                                  (agent decisions, graph
                                                   topology, cascades)
```

### ACTUS L4 Library (`l4-ide/jl4-core/libraries/actus*.l4`)

The L4 toolchain already ships an ACTUS library with:

| File                | What it provides                                                                                                                  |
|---------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| `actus-core.l4`     | All ACTUS types: 32 contract types (PAM, ANN, FXOUT, etc.), contract roles, performance status, day count conventions, currencies |
| `actus-terms.l4`    | Contract terms including **`FXOUT Terms`** -- the FX outright type used in IFEMA transactions                                     |
| `actus-events.l4`   | Event types including **`CE` (Credit Event)** -- the "Boom" trigger                                                               |
| `actus-state.l4`    | Contract state variables, performance predicates (`is in default`, `outstanding balance`)                                         |
| `actus-daycount.l4` | Year fraction calculations (A365, A360) for interest accrual                                                                      |
| `actus-schedule.l4` | Schedule generation for payment dates                                                                                             |
| `actus.l4`          | Main entry -- re-exports everything plus POF/STF functions and FXOUT evaluation                                                   |

### IFEMA L4 Encoding (`actus2026/ifema/*.l4`)

The IFEMA encoding in this repo provides the legal consequence engine:

| File                                   | What it provides                                                       |
|----------------------------------------|------------------------------------------------------------------------|
| `ifema-main.l4`                        | Entry point, state machine, HENCE/LEST game tree                       |
| `ifema-definitions.l4`                 | IFEMA-specific types (Party, CurrencyObligation, EventOfDefault, etc.) |
| `ifema-section2-fx-transactions.l4`    | Transaction creation and delivery obligations                          |
| `ifema-section3-settlement-netting.l4` | Settlement and novation netting                                        |
| `ifema-section5-closeout.l4`           | Close-out liquidation, gain/loss calculation, settlement payment       |
| `ifema-section6-force-majeure.l4`      | Force majeure handling                                                 |
| `ifema-regulative.l4`                  | Deontic rules (MUST/MAY/SHANT)                                         |
| `ifema-section4,7,8,9`                 | Pragmas: representations, expertise, miscellaneous, jurisdiction       |

### ACTUS Reference Implementation (`actusfrf/`)

The canonical ACTUS implementation provides validation data:

| Directory           | Use in simulation                                                             |
|---------------------|-------------------------------------------------------------------------------|
| `actus-dictionary/` | Canonical term definitions (JSON) -- validates our L4 type names              |
| `actus-tests/`      | Reference test cases per contract type -- validates our L4 FXOUT calculations |
| `actus-techspecs/`  | Formal specification (LaTeX/PDF) -- authoritative behavioral definitions      |
| `actus-service/`    | Java REST service for contract simulation -- can cross-validate results       |

### ACTUS FXOUT: How ACTUS Represents FX Contracts

ACTUS classifies FX outright transactions as **FXOUT** -- family: Combined, class: Symmetric. The official definition: *"Two parties agree to exchange two fixed cash flows in different currencies at a certain point in time in future."*

The ACTUS reference test suite (`actus-tests/tests/actus-tests-fxout.json`) contains 12 FXOUT test cases. The contract terms are:

| ACTUS Term               | Example                           | Maps to IFEMA                     |
|--------------------------|-----------------------------------|-----------------------------------|
| `contractType`           | `"FXOUT"`                         | Implicit (IFEMA FX Transaction)   |
| `contractRole`           | `"RPA"` (receive) / `"RPL"` (pay) | Which party's perspective         |
| `currency`               | `"USD"`                           | First leg currency                |
| `currency2`              | `"EUR"`                           | Second leg currency               |
| `notionalPrincipal`      | `2000`                            | Amount of currency 1              |
| `notionalPrincipal2`     | `1000`                            | Amount of currency 2              |
| `maturityDate`           | `"2014-12-31"`                    | Value date                        |
| `contractDealDate`       | `"2013-12-20"`                    | Trade date                        |
| `deliverySettlement`     | `"S"` or `"D"`                    | Cash-settled vs physical delivery |
| `purchaseDate`           | (optional)                        | Secondary market entry            |
| `terminationDate`        | (optional)                        | Early termination / close-out     |
| `priceAtTerminationDate` | (optional)                        | Close-out settlement amount       |

The test cases exercise four event types:

| ACTUS Event        | Meaning                                 | Simulation Role                              |
|--------------------|-----------------------------------------|----------------------------------------------|
| `MD` (Maturity)    | Exchange both currency legs at maturity | Normal settlement -- the happy path          |
| `STD` (Settlement) | Cash-settled at observed market rate    | Uses live FX rate to net into single payment |
| `TD` (Termination) | Early termination at agreed price       | **Close-out on default** (maps to IFEMA §5)  |
| `PRD` (Purchase)   | Secondary market acquisition            | Entering an existing position                |

**The STD (cash settlement) case is structurally identical to IFEMA §5.1 close-out.** Test case `fxout03` demonstrates: given notional 2000 USD / 1000 EUR with observed EUR/USD rate of 1.2612, the settlement payoff is **738.80 USD**. The calculation: `(1000 * 1.2612) - 2000 = -738.8`, sign-flipped for the RPA role. This is exactly the close-out netting arithmetic that IFEMA §5.1(b) performs when liquidating obligations.

### The Bridge: ACTUS Events to IFEMA Legal Logic

The key integration point between the two L4 encodings:

```
ACTUS Contract Performance states:        IFEMA default escalation:
  PF (Performant)                           Active Contract
    |                                         |
    v  payment delayed                        v  fails to deliver
  DL (Delayed)                              Delivery Default (2-day cure)
    |                                         |
    v  beyond grace period                    v  fails to cure
  DQ (Delinquent)                           Event of Default
    |                                         |
    v  formally in default                    v  non-defaulting party decides
  DF (Default)              =======>        Close-Out / Suspend / Litigate

ACTUS event types:                        IFEMA provisions:
  MD  (Maturity)            =======>        Transaction Complete (FULFILLED)
  STD (Settlement)          =======>        Settlement Netting (§3) / Close-out (§5.1)
  TD  (Termination)         =======>        Close-Out Obligations (§5.1)
  CE  (Credit Event)        =======>        Event of Default (§5)
```

When the ACTUS engine transitions a contract to `DF` or fires a `CE` event, that maps to IFEMA's `EventOfDefault`, and the IFEMA legal logic takes over -- determining close-out rights, netting obligations, cherry-picking detection, and settlement calculations. The ACTUS `STD` payoff calculation and IFEMA §5.1(b) liquidation arithmetic are two views of the same operation -- the PoC can cross-validate results between them.

### Three-Way Type Alignment: L4 IFEMA / ACTUS / FIBO

The three systems model the same financial domain from different angles. FIBO provides the ontological vocabulary (OWL/RDF), ACTUS provides the cash flow computation engine (algorithmic contract types), and L4 IFEMA provides the legal consequence logic (deontic state machines). Pete Rivett's `ACTUS-examples.ttl` in the FIBO repo demonstrates the FIBO-ACTUS bridge using a real HSBC/Infosonics FX master agreement from SEC EDGAR.

#### Contract Structure

| Concept          | L4 IFEMA (`ifema/*.l4`)       | ACTUS (`actus*.l4` + JSON)         | FIBO (OWL/RDF)                                      |
|------------------|-------------------------------|------------------------------------|-----------------------------------------------------|
| Master agreement | Implicit (the whole encoding) | Implicit (contract type rules)     | `ForeignExchangeMasterAgreement`                    |
| FX transaction   | `FXTransaction`               | `FXOUT Terms` / `FXOUT` type       | `CurrencyForwardOutright` or `CurrencySpotContract` |
| FX swap          | (not yet encoded)             | (FXOUT covers outrights)           | `CurrencySpotForwardSwap` (spot + forward legs)     |
| Swap leg         | (individual obligations)      | (implicit in two-amount structure) | `hasLeg` property linking to `CurrencySpotContract` |
| Confirmation     | `Confirmation` (§2.3)         | (not modeled)                      | (document instance linked to transaction)           |

#### Parties and Roles

| Concept                 | L4 IFEMA                                        | ACTUS                                    | FIBO                                                     |
|-------------------------|-------------------------------------------------|------------------------------------------|----------------------------------------------------------|
| Party identity          | `Party` (name, jurisdiction, offices)           | `CPID` (counterparty ID string)          | `ContractParty` → `Counterparty`, linked via LEI         |
| Party role in contract  | `IFEMAParty` (PartyA / PartyB)                  | `Contract Role` (RPA / RPL)              | `SwapParty`, with `isPlayedBy` linking to legal entity   |
| Buyer / seller          | Determined per-transaction by who delivers what | `RPA` = receive asset, `RPL` = pay asset | `ContractPrincipal` / `Counterparty`                     |
| Designated office       | `DesignatedOffice` (name, location)             | (not modeled)                            | (implicit in party)                                      |
| Credit support provider | `CreditSupportProvider`                         | (not modeled)                            | `DerivativeCreditSupportAgreement` subordinate to master |

#### Financial Terms

| Concept               | L4 IFEMA                          | ACTUS                                      | FIBO                                                          |
|-----------------------|-----------------------------------|--------------------------------------------|---------------------------------------------------------------|
| Currency              | `Currency` (USD, EUR, GBP...)     | `ACTUS Currency` (`ACTUS USD`...)          | `fibo-fnd-acc-4217:USD` (ISO 4217 OWL individuals)            |
| Amount leg 1          | `boughtAmount` / `soldAmount`     | `notionalPrincipal` (`NT`)                 | Implicit in ExchangeRate + `cmns-qtu:hasQuantityValue`        |
| Amount leg 2          | (via second obligation)           | `notionalPrincipal2` (`NT2`)               | Implicit in composition structure                             |
| Exchange rate         | Implicit (ratio of amounts)       | `exchangeRate`                             | `hasSpotExchangeRate` / `hasForwardExchangeRate`              |
| Value / maturity date | `valueDate` (in `FXTransaction`)  | `maturityDate`                             | `hasEffectiveDate`                                            |
| Trade date            | `tradeDate`                       | `contractDealDate`                         | `hasDateOfIssuance` / `hasExecutionDate`                      |
| Day count convention  | (not modeled; uses calendar days) | `Day Count Convention` (AA, A360, A365...) | (in interest rate ontology)                                   |
| Settlement type       | `isCashSettled` boolean           | `deliverySettlement` ("S" or "D")          | Implicit in contract type (spot = delivery, forward = either) |

#### Netting and Settlement

| Concept                    | L4 IFEMA                                        | ACTUS                           | FIBO                                        |
|----------------------------|-------------------------------------------------|---------------------------------|---------------------------------------------|
| Settlement netting         | `ifema-section3-settlement-netting.l4`          | (master agreement level)        | `ForeignExchangeSettlementNettingProvision` |
| Novation netting           | Modeled (§3.3)                                  | (not modeled)                   | Subtype of `SettlementNettingProvision`     |
| Close-out netting          | `ifema-section5-closeout.l4` (full calculation) | `TD` (Termination) event payoff | `CloseOutNettingProvision`                  |
| Settlement payment         | `SettlementPayment` (payer, payee, amount)      | `STD` event payoff              | (implied by netting provisions)             |
| Set-off against collateral | `SetOffResult` (§5.2)                           | (not modeled)                   | `DerivativeCreditSupportAgreement`          |
| General set-off            | `GeneralSetOffRight` (§5.8)                     | (not modeled)                   | (general contract right)                    |

#### Default and Termination

| Concept              | L4 IFEMA                                                           | ACTUS                                        | FIBO                                                   |
|----------------------|--------------------------------------------------------------------|----------------------------------------------|--------------------------------------------------------|
| Default event        | `EventOfDefault` with 13 typed variants                            | `CE` (Credit Event) + `DF` performance state | `FailureToPay`, `MasterAgreementEarlyTerminationRight` |
| Payment default      | `PaymentDefault` (§5(i)(A))                                        | `DQ` (Delinquent) → `DF` (Default)           | `FailureToPay` with `hasGracePeriod "P2D"`             |
| Insolvency           | `VoluntaryInsolvencyProceeding`, `InvoluntaryInsolvencyProceeding` | (not modeled at this granularity)            | (general credit event types)                           |
| Cross-default        | `CrossDefault` (§5(x))                                             | (not modeled)                                | (not explicitly in current FIBO)                       |
| Cure period          | `WITHIN 2` in deontic rules (L4 models as time-bounded obligation) | (not modeled)                                | `hasGracePeriod` with `xsd:duration`                   |
| Automatic close-out  | `triggers automatic close out` (insolvency events)                 | (not modeled)                                | (implicit in early termination provisions)             |
| Contract performance | Implicit in state machine (Active/Suspended/Defaulted/Terminated)  | `Contract Performance` (PF/DL/DQ/DF/MA/TE)   | (contract status)                                      |
| Force majeure        | `ifema-section6-force-majeure.l4`                                  | (not modeled)                                | (not in derivatives ontology)                          |

#### Behavioral Modeling (L4's Unique Contribution)

| Concept                    | L4 IFEMA                                                       | ACTUS                                         | FIBO                                                         |
|----------------------------|----------------------------------------------------------------|-----------------------------------------------|--------------------------------------------------------------|
| Deontic modality           | `MUST` / `MAY` / `SHANT` per provision                         | (not modeled -- cash flows are deterministic) | (not modeled -- ontology is descriptive)                     |
| Compliance vs violation    | `HENCE` (comply) / `LEST` (violate) branching                  | (not modeled)                                 | (not modeled)                                                |
| Strategic choice           | Agent chooses HENCE or LEST at each decision point             | (not applicable)                              | (not applicable)                                             |
| Cherry-picking detection   | Portfolio-level "all but not less than all" rule               | (not modeled)                                 | (not modeled)                                                |
| Consequence tracing        | Full audit trail citing specific provisions                    | (event sequence with payoffs)                 | (inference via ontological reasoning)                        |
| Potential vs actual events | Naturally modeled: `MAY DO X` is potential; `DOES X` is actual | (not distinguished)                           | Pete's open question: "not really an event until it happens" |

#### What Each System Does Best

| Strength                                      | System                                                                         |
|-----------------------------------------------|--------------------------------------------------------------------------------|
| "What kind of contract is this?"              | **FIBO** -- ontological classification, regulatory jurisdiction                |
| "What cash flows does it generate?"           | **ACTUS** -- POF/STF functions, schedule generation, mark-to-market            |
| "What happens when someone breaks the rules?" | **L4** -- deontic logic, HENCE/LEST branching, consequence tracing             |
| "What are the legal options on default?"      | **L4** -- enumerates all contractually defined options at each state           |
| "Who regulates the parties?"                  | **FIBO** -- LEI linkage, jurisdiction mapping, regulatory relationships        |
| "What is the net exposure?"                   | **ACTUS** -- STD settlement calculation, VaR                                   |
| "Does the close-out amount include interest?" | **Both L4 and ACTUS** -- cross-validatable (IFEMA §5.1(b) vs ACTUS STD payoff) |

#### Pete's Open Questions (from ACTUS-examples.ttl)

Pete Rivett flagged several modeling challenges in his FIBO/ACTUS example that L4 naturally addresses:

1. **"Not really an event until it happens"** -- FIBO's `FailureToPay` class seems intended for actual occurrences, but contracts define *potential* events. L4 solves this: `MAY DO IssueCloseOutNotice` is potential; when an agent takes the action, it becomes actual.

2. **"Unclear from ontology if this is for the buying or the selling currency"** -- FIBO's `hasQuantityValue` is ambiguous about which leg. L4 and ACTUS are both explicit: L4 parameterizes both legs (`firstCcy firstAmt secondCcy secondAmt`), ACTUS has `NT` and `NT2`.

3. **"Is the period valid without a start or end date?"** -- Grace periods need anchoring. L4's `WITHIN 2` is relative to the obligation's due date, making the cure window unambiguous.

4. **"We may need to introduce a class for potential events"** -- L4's deontic operators (`MUST`, `MAY`) inherently distinguish potential from actual. A `MUST` obligation that times out triggers the `LEST` branch; one that's performed triggers `HENCE`.

For the PoC, the three type systems are structurally similar enough that trivial adapters at the Python layer suffice -- no need to unify the L4 types with FIBO OWL or merge the ACTUS and IFEMA L4 encodings. The important alignment is semantic, and the table above documents it.

## The Stress Test: Left of Boom, Boom, Right of Boom

### Act 1: Left of Boom -- Network Formation (Mark)

Mark generates the interbank network using awesome-actus-lib: a mix of federal and state-chartered banks, potentially spanning multiple US states, connected by IFEMA-governed FX contracts with realistic portfolios. The regulatory diversity is deliberate -- it exercises the FIBO regulatory mapping (competency question #3: "which regulators are implicated?") by ensuring the network includes banks under different regulatory regimes (OCC, Fed, FDIC, state banking departments). We build on his output to layer in the legal logic.

```
Generating interbank FX network (awesome-actus-lib)...
  Bank_0 (federal, OCC-regulated, capital: $2.4B, New York)
  Bank_1 (state-chartered, NYDFS-regulated, capital: $1.8B, New York)
  Bank_2 (federal, OCC-regulated, capital: $1.2B, California)
  ...
  Bank_7 (state-chartered, IDFPR-regulated, capital: $0.9B, Illinois)

Generated 20 IFEMA agreements with 47 FX transactions
Network: 8 nodes, 20 edges, avg degree 5.0
Regulators implicated: OCC, Fed, FDIC, NYDFS, DBO, IDFPR
```

Each NetworkX edge carries an instantiated `IFEMAContract` (from L4 types) with `FXTransaction` objects specifying amounts, dates, and exchange rates. Contract state: **Active**.

### Act 2: Boom -- Bank Failure

A bank is declared insolvent. L4 analyzes each affected contract:

```
Shock: Bank_3 declared insolvent (VoluntaryInsolvencyProceeding)

L4 Legal Analysis:
  Bank_0: 2 contracts affected
    triggers_automatic_close_out = True (insolvency, IFEMA §5.1(a))
    3 outstanding CurrencyObligations, total exposure: $12.3M
  Bank_1: 1 contract affected
    triggers_automatic_close_out = True
    1 outstanding CurrencyObligation, exposure: $4.1M
```

### Act 3: Right of Boom -- Cherry-Picking and Litigation

This is where L4's unique contribution becomes visible. The failing bank attempts **cherry-picking**: selectively performing only on contracts where exchange rates moved in its favor.

#### Rules Are Made to Be Broken

A key insight: L4's deontic logic doesn't just enforce rules -- it models what happens when rules are *deliberately violated*. Every `MUST ... HENCE ... LEST` provision is a **decision point** where a rational actor chooses between compliance and breach:

```
`FX Transaction` ...
    PARTY firstObligor
    MUST DeliverCurrency ccy amt
    HENCE `Counterparty Delivery`      -- comply: transaction proceeds
    LEST  `Delivery Default`           -- violate: default path begins

`Delivery Default` ...
    PARTY defaulting
    MUST DeliverCurrency ccy amt
    WITHIN 2                           -- cure period
    HENCE `Default Cured`              -- cure: forgiven
    LEST  `Event of Default`           -- still in breach: escalates

`Event of Default` ...
    PARTY nonDefaulting
    MAY DO IssueCloseOutNotice         -- counterparty's choice now
    HENCE `Close Out Obligations`      -- exercise the right
```

The L4 state machine is a **game tree**: each node is a party choosing between HENCE (comply) and LEST (violate), and the leaves are outcomes (FULFILLED, BREACH, settlement amounts). The simulation traverses *both* branches -- agents make strategic decisions, and L4 maps the consequences.

#### The Cherry-Picking Scenario

Bank_X has 4 outstanding FX contracts:

| Contract | Counterparty | Bank_X owes     | Bank_X receives   | Net to Bank_X |
|----------|--------------|-----------------|-------------------|---------------|
| #1       | Bank_A       | $5M USD         | EUR 4.2M (=$4.6M) | -$400K        |
| #2       | Bank_B       | EUR 3M (=$3.3M) | $3.8M USD         | +$500K        |
| #3       | Bank_A       | $2M USD         | JPY 220M (=$1.9M) | -$100K        |
| #4       | Bank_C       | EUR 1M (=$1.1M) | $1.5M USD         | +$400K        |

Bank_X's strategy: perform on #2 and #4 (favorable), default on #1 and #3 (unfavorable).

**L4 trace for the cherry-pick:**

```
Contract #2 (favorable): Bank_X takes HENCE branch
  PARTY Bank_X DOES DeliverCurrency "EUR" 3000000
  --> Transaction Complete --> FULFILLED

Contract #1 (unfavorable): Bank_X takes LEST branch
  (fails to deliver within cure period)
  --> Delivery Default Bank_X "USD" 5000000 Bank_A
  (fails to cure within 2 days)
  --> Event of Default Bank_X Bank_A
  --> Bank_A MAY DO IssueCloseOutNotice
```

**But IFEMA §5.1 requires close-out of "all, but not less than all" outstanding Currency Obligations.** Bank_A's close-out netting sweeps *all* contracts between Bank_A and Bank_X -- including the one Bank_X tried to settle separately:

```
Bank_A exercises close-out:
  Netting set: contracts #1, #2, #3 (all Bank_A <-> Bank_X)

  Liquidation (§5.1(b)):
    Receivable by Bank_A:  $5M + $2M = $7M
    Payable by Bank_A:     $3.3M (contract #2, credited back)
    Net liquidated amount: $3.7M owed BY Bank_X TO Bank_A

Bank_C exercises close-out on contract #4 separately
  (different counterparty, different netting set)
```

The cherry-picking is defeated by close-out netting. Bank_X's selective performance on contract #2 doesn't escape the net -- it becomes a credit in the liquidation calculation.

#### Contagion

After close-out, the simulation checks whether losses cascade:

```
Bank_A absorbs $3.7M loss -- capital adequate, no cascade
Bank_B absorbs $0.5M loss -- capital adequate, no cascade
Bank_C absorbs $0.4M loss -- capital adequate, no cascade

System status: Shock contained. No secondary defaults.
```

In a more dramatic scenario, a large exposure could breach a counterparty's capital ratio, triggering cross-default clauses and secondary cascades.

## What L4 Uniquely Provides

Without L4, the simulation can model cash flows (ACTUS) and classify instruments (FIBO). With L4, it models **strategic behavior under contract law**:

1. **Decision modeling** -- HENCE/LEST branching lets agents deliberately violate rules (efficient breach), not just follow them
2. **Cross-contract netting** -- portfolio-level sweep that defeats cherry-picking, operating *across* individual contract state machines
3. **Consequence tracing** -- audit trail showing *why* the net settlement is $3.7M, citing specific IFEMA provisions
4. **Violation detection** -- identifying when a party's actions violate contractual requirements (selective performance vs. "all but not less than all")

## Integration: L4 to Python/Mesa via awesome-actus-lib

### The awesome-actus-lib Python Bridge

The [awesome-actus-library](https://documentation.actusfrf.org/docs/awesome-actus-lib/awesome-actus-library) provides a **Python-native interface** to the ACTUS simulation backend. This significantly simplifies our architecture: instead of transpiling both L4 codebases to Python, we only transpile the IFEMA legal logic and use awesome-actus-lib for cash flow calculations.

```
                    awesome-actus-lib (Python)
                         |
                         v
                    ACTUS Java backend
                    (POF/STF functions,
                     FXOUT evaluation,         L4 IFEMA (transpiled to Python)
                     schedule generation)       (state machine, close-out,
                         |                       cherry-picking, netting)
                         |                              |
                         +----------+-------------------+
                                    |
                                    v
                              Mesa / NetworkX
                              (agent decisions,
                               graph topology,
                               cascades)
```

The awesome-actus-lib handles:
- Contract definition and validation against ACTUS business rules
- Connection to the Java-based ACTUS simulation engine
- Event-based analysis (income, value, liquidity metrics)
- Portfolio-level modeling with risk factor integration

This means we **don't need to transpile** the L4 ACTUS library (`actus*.l4`) to Python -- the canonical Java implementation is already accessible from Python. The L4 ACTUS library remains valuable for type-checking and cross-validation, but the simulation calls the real ACTUS engine.

### What We Do Transpile: IFEMA Legal Logic

Only the IFEMA encoding needs transpilation to Python, in three layers:

### Layer 1: Types --> Python dataclasses

L4 `DECLARE` blocks become dataclasses:

```
L4:  DECLARE CurrencyObligation HAS        Python:  @dataclass
       obligor IS A Party                   class CurrencyObligation:
       currency IS A Currency                   obligor: Party
       amount IS A NUMBER                       currency: Currency
       valueDate IS A DATE                      amount: float
                                                value_date: date
```

IFEMA types: `EventOfDefault`, `CloseOutAmount`, `LiquidationResult`, `CurrencyObligation`, etc.

### Layer 2: Constitutive functions --> Pure Python functions

L4 `GIVEN ... GIVETH ... MEANS` blocks become calculation functions. These translate nearly 1:1 because L4's constitutive logic is already functional -- no state mutation, no deontic modality.

- `calculate close out amount` -- per-obligation close-out with interest
- `calculate closing gain loss` -- net gain/loss per value date
- `calculate liquidation` -- aggregate netting into single settlement
- `determine settlement payment` -- who pays whom, how much
- `triggers automatic close out` -- insolvency event detection

### Layer 3: Regulative provisions --> State machine + agent strategy

L4's `PARTY ... MUST/MAY ... HENCE/LEST` provisions split into two concerns:

- **State machine** (from L4): defines what moves are *legal* at each state, and what consequences flow from each choice
- **Agent strategy** (simulation parameter): decides what each bank *actually does* -- always close out? wait for cure? attempt cherry-pick?

```python
class BankAgent(mesa.Agent):
    def on_default_event(self, defaulting_contracts):
        """Strategy: what does this bank do when a counterparty defaults?"""
        # L4 tells us what's legal; the agent decides what to do
        for contract in defaulting_contracts:
            options = contract.get_available_actions()  # from L4 state machine
            chosen = self.strategy.choose(options)       # simulation parameter
            contract.execute(chosen)                     # L4 maps consequences
```

### Simulation output structure

```
simulation/
  ifema_contract/
    __init__.py
    types.py             <-- Layer 1: IFEMA DECLARE blocks
    calculations.py      <-- Layer 2: IFEMA constitutive functions
    state_machine.py     <-- Layer 3: IFEMA regulative provisions
  actus_bridge.py        <-- awesome-actus-lib wrapper (FXOUT contracts, CE events)
  ifema_actus_bridge.py  <-- ACTUS CE <-> IFEMA EventOfDefault mapping
  mesa_agent.py          <-- Mesa BankAgent with pluggable strategies
  network.py             <-- NetworkX graph construction
  simulate.py            <-- Main entry point
```

## What Useful Work Can We Do With This Encoding?

Beyond the stress test simulation, the L4 encoding enables:

### Visualization of Contract Logic

L4's tooling renders contract state transitions as visual graphs:

```
+-----------+    Execute   +----------+   FX Txn    +-------------+
| Negotiat- |------------->|  Active  |------------>| Awaiting    |
| ing       |              +----------+             | Delivery    |
+-----------+                    |                  +------+------+
                                 | Terminate               |
                                 v                 Deliver | Fail
                           +----------+                    v
                           | Wind Down|             +-------------+
                           +----------+             | Default/Cure|
                                                    +-------------+
```

### Automated Compliance Checking

Given a log of actual events, the L4 encoding validates that each action was permitted, detects breaches, calculates damages, and generates audit trails.

### What-If Analysis

- "If PartyA had delivered 2 days late instead of 3, would it still be an Event of Default?"
- "Under what exchange rate would the close-out amount flip direction?"
- "If we had novation netting enabled, how would our exposure change?"

### Contract Comparison and Diff

When IFEMA is updated (e.g., 1997 to 2024), L4 encodings can be diffed to show which states changed, how transition conditions shifted, and where obligations were strengthened or relaxed.

### Interoperability with ACTUS and FIBO

L4 represents contracts as **automata** (bottom-up, behavioral). ACTUS and FIBO take a complementary **taxonomic** approach (top-down, classificatory). The bidirectional mapping enables regulatory reporting in ACTUS/FIBO formats while preserving behavioral precision.

```
       Top-Down (Taxonomic)                  Bottom-Up (Behavioral)
  +---------------------------+         +---------------------------+
  |       FIBO Ontology       |         |    L4 State Machine       |
  |  DerivativeContract       |         |                           |
  |    +-- FXForward          |  <-->   |  [S1] --event--> [S2]     |
  |         +-- IFEMA         |         |   |   MUST/MAY    |       |
  |                           |         |   v               v       |
  |       ACTUS Types         |         |  FULFILLED      BREACH    |
  |  PAM, ANN, NAM, STK...    |         |                           |
  +---------------------------+         +---------------------------+
```

## Build Status

| Component                      | Status             | Location                                     | Notes                                             |
|--------------------------------|--------------------|----------------------------------------------|---------------------------------------------------|
| **IFEMA L4 Encoding**          |                    |                                              |                                                   |
| Contract state machine         | Done               | `ifema/ifema-main.l4`                        | HENCE/LEST game tree                              |
| Type definitions (§1)          | Done               | `ifema/ifema-definitions.l4`                 |                                                   |
| FX Transactions (§2)           | Done               | `ifema/ifema-section2-fx-transactions.l4`    |                                                   |
| Settlement netting (§3)        | Done               | `ifema/ifema-section3-settlement-netting.l4` |                                                   |
| Representations (§4)           | Done               | `ifema/ifema-section4-representations.l4`    | Pragma                                            |
| Close-out and liquidation (§5) | Done               | `ifema/ifema-section5-closeout.l4`           |                                                   |
| Force majeure (§6)             | Done               | `ifema/ifema-section6-force-majeure.l4`      |                                                   |
| Expertise (§7)                 | Done               | `ifema/ifema-section7-expertise.l4`          | Pragma                                            |
| Miscellaneous (§8)             | Done               | `ifema/ifema-section8-miscellaneous.l4`      | Pragma                                            |
| Jurisdiction (§9)              | Done               | `ifema/ifema-section9-jurisdiction.l4`       | Pragma                                            |
| Deontic rules                  | Done               | `ifema/ifema-regulative.l4`                  |                                                   |
| **ACTUS L4 Library**           |                    |                                              |                                                   |
| Core types (32 contract types) | Done               | `l4-ide: actus-core.l4`                      | Shipped with jl4-cli                              |
| FXOUT terms and evaluation     | Done               | `l4-ide: actus-terms.l4`, `actus.l4`         |                                                   |
| Event types (incl. CE)         | Done               | `l4-ide: actus-events.l4`                    |                                                   |
| State variables                | Done               | `l4-ide: actus-state.l4`                     |                                                   |
| Day count conventions          | Done               | `l4-ide: actus-daycount.l4`                  |                                                   |
| Schedule generation            | Done               | `l4-ide: actus-schedule.l4`                  |                                                   |
| POF/STF functions              | Done               | `l4-ide: actus.l4`                           | IED, IP, MD, PR                                   |
| **Integration & Simulation**   |                    |                                              |                                                   |
| Cross-default detection API    | **Done**           | `ifema/find-cross-defaults.l4`              | Live at dev.jl4.legalese.com                      |
| Python bridge                  | **Done**           | `src/py/find_cross_defaults.py`              | REST API with jl4-cli fallback                    |
| NetworkX → L4 demo             | **Done**           | `src/py/demo_networkx_crossdefault.py`       | End-to-end: generate network → detect cascade     |
| Contract term constructors     | Done               | `src/py/fx_contracts.py`                     | ACTUS, FIBO, L4 facets (Mark)                     |
| Network generation             | Done               | `src/py/fxnet.py`                            | Barabasi-Albert + periphery (Mark)                |
| awesome-actus-lib integration  | Planned            | `simulation/actus_bridge.py`                 | Python interface to ACTUS Java backend            |
| ACTUS CE to IFEMA EOD bridge   | Planned            | `simulation/ifema_actus_bridge.py`           | Credit Event triggers default logic               |
| Close-out netting API          | **Done**           | `ifema/close-out-netting.l4`                 | Live at dev.jl4.legalese.com                      |
| Cherry-picking detection API   | Pending deployment | `ifema/ifema-main.l4`                        | Logic encoded, needs @export wrapper              |
| Mesa BankAgent                 | Planned            | `simulation/mesa_agent.py`                   | Pluggable strategies (comply/default/cherry-pick) |
| Demo harness                   | Planned            | `simulation/simulate.py`                     | Three-act stress test narrative                   |

## Repository Structure

```
actus2026/
+-- README.md                           # This file
+-- src/
|   +-- py/
|       +-- find_cross_defaults.py      # Python bridge (REST API + jl4-cli fallback)
|       +-- fx_contracts.py             # Contract term constructors (ACTUS/FIBO/L4)
|       +-- fxnet.py                    # NetworkX interbank network generator
+-- ifema/                              # IFEMA 1997 L4 formalization (full encoding)
|   +-- ifema-main.l4                   # Entry point and state machine
|   +-- ifema-definitions.l4            # Type definitions (§1)
|   +-- ifema-section*.l4               # Section-by-section encoding
|   +-- ifema-regulative.l4             # Deontic rules (MUST/MAY/SHANT)
|   +-- find-cross-defaults.l4         # Cross-default API (@export, imports ifema-definitions)
|   +-- close-out-netting.l4           # Netting API (@export, imports ifema-section5-closeout)
|   +-- output/                         # Generated state diagrams (SVG/DOT)
+-- doc/
|   +-- specs/                          # Design specifications
+-- shock-simulation-spec/              # Stress test design documents
+-- source docs and templates/
    +-- ifema-1997.pdf                  # Source IFEMA document
    +-- trade-confirmation-examples/    # 7 FX trade confirmation samples
```

Related repositories:

```
l4-ide/jl4-core/libraries/actus*.l4    # ACTUS L4 library (ships with jl4-cli)
actusfrf/                               # ACTUS reference implementation
  +-- actus-dictionary/                 # Canonical term definitions (JSON)
  +-- actus-tests/                      # Reference test cases
  +-- actus-techspecs/                  # Formal specification (LaTeX)
  +-- actus-service/                    # Java REST service
```

## Getting Started

### Prerequisites

- **Python 3.10+** — for the simulation scripts and Python bridge
- **No other installation required** — the L4 API is deployed at `dev.jl4.legalese.com`

Optional (for local development):
- L4 toolchain (`jl4-cli`) — for typechecking and local evaluation
- Graphviz — for state diagram visualization
- ACTUS Docker stack — for cash flow cross-validation

### Calling the L4 API

```bash
# Run the cross-default demo (calls the live API)
python3 src/py/find_cross_defaults.py --demo

# Pipe your own JSON input
echo '{"agreements": [...], "transactions": [...], "dflt": {...}}' \
  | python3 src/py/find_cross_defaults.py -

# Or call the REST API directly
curl -X POST https://dev.jl4.legalese.com/service/deployments/ifema-cross-defaults/functions/findCrossDefaults/evaluation \
  -H "Content-Type: application/json" \
  -d '{"fnArguments": {"input": {...}}}'
```

### Running the IFEMA Formalization Locally

```bash
# Typecheck the full IFEMA encoding
jl4-cli ifema/ifema-main.l4

# Typecheck and run the cross-default tests
jl4-cli ifema/find-cross-defaults.l4

# Generate state diagram
jl4-cli --graphviz-format svg -o ifema/output ifema/ifema-main.l4
```

### Running the Network Generator

```bash
# Generate interbank FX network (outputs .tex, .csv, .pik files)
python3 src/py/fxnet.py
```

## References

- [IFEMA 1997](https://www.newyorkfed.org/fxc/annualreports/ar1997/ifema.html) - Source document
- [IFEMA Guide](https://www.newyorkfed.org/medialibrary/microsites/fmlg/files/ifemagui.pdf) - Commentary and guidance
- [L4 Language](https://github.com/smucclaw/l4-ide) - The L4 toolchain
- [ACTUS](https://www.actusfrf.org/) - Algorithmic Contract Types Unified Standards
- [ACTUS Technical Specification](https://www.actusfrf.org/algorithmic-standard) - Formal contract type definitions
- [awesome-actus-library](https://documentation.actusfrf.org/docs/awesome-actus-lib/awesome-actus-library) - Python interface to ACTUS simulation backend
- [FIBO](https://spec.edmcouncil.org/fibo/) - Financial Industry Business Ontology
- [Mesa](https://mesa.readthedocs.io/) - Agent-based modeling in Python
- [NetworkX](https://networkx.org/) - Network analysis in Python

## License

[TBD]
