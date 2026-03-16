# L4 Content for Technical Report

*Draft content for insertion into FloodETAL_ACTUSContractRepresentation_TechReport.docx.
Sections below correspond to where they should be placed or expanded in the report.
Deliberately verbose so editors can cut down to taste.*

---

## For Section 2 (end of "Context" / "Description"): L4's Role in the Stress Test

The legal component of the stress test is implemented in L4, a domain-specific programming language for formalizing contracts and legislation developed at the Centre for Computational Law at Singapore Management University. L4 encodes the provisions of IFEMA 1997 as executable specifications: each party obligation is modeled with `MUST`/`MAY`/`SHANT` deontic modality, and each decision point branches into `HENCE` (comply) and `LEST` (violate) consequences, forming a game tree of strategic choices. This captures something the other three components cannot: the distinction between what a party *should* do under the contract and what they *actually* do, and the legal consequences that follow from each choice.

Where ACTUS computes cash flows assuming performance, and FIBO classifies entities and instruments, L4 models the legal reasoning that connects a default event to its downstream consequences: which other contracts are implicated by cross-default clauses, what obligations are subject to close-out netting, and whether a party's selective performance constitutes impermissible cherry-picking under the master agreement.

The ACTUS payoff calculation (the `STD` state transition function that computes the settlement amount when a contract terminates early) and IFEMA §5.1(b) liquidation arithmetic are two views of the same operation. The proof-of-concept uses both: ACTUS computes the cash flow per contract, and L4 applies the legal aggregation and netting rules across the portfolio. This provides a cross-validation opportunity: the net settlement computed by L4 must be consistent with the sum of ACTUS payoffs, subject to the netting rules.

---

## For Section 3: Legal API [L4]

### Legal API [L4] -- contractual terms, conditions, and consequences

The Legal API is implemented in L4, a typed functional programming language for computational law. L4 provides a purpose-built syntax for expressing legal rules: obligations and permissions are first-class constructs (`PARTY X MUST do Y WITHIN n days`), and the consequence of compliance or violation is explicit (`HENCE ... LEST ...`). Type declarations model the legal vocabulary (`DECLARE EventOfDefault HAS ...`), and constitutive rules define how legal concepts are computed from facts (`GIVEN ... GIVETH ... MEANS ...`).

L4 formalizes the IFEMA 1997 master agreement as a set of modules, each corresponding to a section of the agreement:

| L4 Module | IFEMA Section | Lines | Content |
|-----------|--------------|-------|---------|
| `ifema-definitions.l4` | Preamble, Schedule | ~350 | Type system: parties, currencies, designated offices, currency obligations, events of default (8 categories), thresholds, credit support, amendments, termination notices |
| `ifema-section2-fx-transactions.l4` | §2 | ~80 | FX transaction lifecycle, novation, netting by novation |
| `ifema-section3-settlement-netting.l4` | §3 | ~120 | Settlement netting: aggregation, offset, net delivery |
| `ifema-section4-representations.l4` | §4 | ~60 | Representations and warranties (pragma: deemed true on execution) |
| `ifema-section5-closeout.l4` | §5 | ~300 | Close-out and liquidation: close-out amounts with LIBOR interest, closing gains/losses per value date, present value discounting, netting into single liquidated amount, settlement payment, set-off against credit support, suspension rights, late interest, general set-off |
| `ifema-section6-force-majeure.l4` | §6 | ~80 | Force majeure: notice, transfer to alternate office, close-out of affected obligations |
| `ifema-section7-expertise.l4` | §7 | ~40 | Expertise representations (pragma) |
| `ifema-section8-miscellaneous.l4` | §8 | ~80 | Currency indemnity, assignment, amendments, severability, termination |
| `ifema-section9-jurisdiction.l4` | §9 | ~40 | Governing law, jurisdiction, immunity waiver |
| `ifema-regulative.l4` | §5, §8 | ~100 | Deontic rules: `MUST`/`MAY`/`SHANT` obligations and permissions |
| `ifema-main.l4` | All | ~500 | Entry point, contract lifecycle states, event router, state machine (FX transaction → delivery default → event of default → close-out → settlement → termination) |

Total: approximately 1,750 lines of L4 across 11 modules, plus two API endpoint modules described below.

### The Encoding Process

The formalization proceeded by close reading of the IFEMA source text (available at https://www.newyorkfed.org/medialibrary/microsites/fmlg/files/ifema.pdf), identifying each provision's logical structure, and translating it into L4's type system and rule language.

**Types.** IFEMA's vocabulary was modeled as algebraic data types. For example, the agreement defines eight categories of Events of Default, each with different triggering conditions. In L4:

```
DECLARE EventOfDefaultType IS ONE OF
    PaymentDefault HAS
        currencyObligation IS A CurrencyObligation
        daysPastDue IS A NUMBER
    BreachOfRepresentation HAS
        representation IS A RepresentationType
        discoveryDate IS A DATE
    VoluntaryInsolvencyProceeding
    GovernmentInsolvencyAction HAS
        authority IS A STRING
        actionType IS A STRING
    InvoluntaryInsolvencyProceeding HAS
        petition IS A STRING
        daysToDischarge IS A NUMBER
    CrossDefault HAS
        specifiedIndebtedness IS A SpecifiedIndebtedness
        thresholdAmount IS A ThresholdAmount
    MergerWithoutAssumption
    ForceMajeureDefault HAS
        impediment IS A ImpedimentEvent
```

Each variant captures the specific parameters that IFEMA requires for that category. The `CrossDefault` variant, for instance, requires both a reference to the indebtedness that triggered the cross-default and the threshold amount from the Schedule. The L4 type checker enforces that any function handling Events of Default must account for all eight variants.

**State machine.** The contract lifecycle was modeled as a state machine with explicit branching. Each state represents a point in the contract where a party must make a decision or take an action. The main flow is:

```
Negotiating → Active → (FX Transaction lifecycle)
                    → Delivery Default → (cure period) → HENCE: Default Cured
                                                       → LEST: Event of Default
                    → Event of Default → (NDP choice)  → Close-Out Obligations
                    → Close-Out        → Liquidation   → Settlement Payment
                    → Settlement       → (payment)     → HENCE: Contract Wound Down
                                                       → LEST: Settlement Payment Default
```

This is rendered as a game tree by L4's visualization tools (`jl4-cli --state-graph`), producing SVG diagrams that show each party's decision points. The HENCE branches represent compliance; the LEST branches represent violation. The simulation's Mesa agents choose which branch to take at each node, and L4 computes the consequences.

**Deontic logic.** IFEMA's obligations are modeled with L4's deontic operators. For example, §2 requires that on the value date, each party must deliver the agreed currency amount:

```
PARTY firstObligor
MUST DeliverCurrency firstCcy firstAmt
WITHIN 0  -- Due on value date
HENCE `Counterparty Delivery` secondObligor secondCcy secondAmt firstObligor
LEST `Delivery Default` firstObligor firstCcy firstAmt secondObligor
```

If the obligor performs (HENCE), the counterparty's delivery obligation becomes due. If the obligor fails (LEST), the Delivery Default handler is invoked, which gives a 2 Business Day cure period before escalating to a full Event of Default. This HENCE/LEST branching at every obligation creates the game tree structure.

**Close-out and liquidation.** IFEMA §5's close-out and liquidation rules were encoded in full detail, including:

- §5.1(a): Close-out right ("all, but not less than all" outstanding Currency Obligations), with automatic close-out for insolvency Events of Default
- §5.1(b)(i): Close-Out Amount calculation, including LIBOR interest accrual for obligations whose value date precedes the close-out date
- §5.1(b)(ii): Present value discounting for obligations whose value date falls after the close-out date
- §5.1(b)(iii): Aggregation and netting into a single liquidated amount
- §5.1(b)(iv): Settlement payment determination (who pays whom)
- §5.2: Set-off against credit support
- §5.4: Late payment interest
- §5.5: Suspension of obligations
- §5.7: Reasonable pre-estimate of loss (contractual characterization, not a penalty)
- §5.8: General right of set-off

Each subsection is a separately testable L4 function. The test suite includes `#EVAL` directives that exercise each function with sample data and verify the results.

### Deployed Endpoints

Two L4 functions are deployed as REST endpoints at `dev.jl4.legalese.com`, served by `jl4-service` (the L4 runtime's deployment platform). Deployment is done by uploading a ZIP bundle of L4 source files:

```bash
zip /tmp/ifema-cross-defaults.zip \
    ifema/find-cross-defaults.l4 ifema/ifema-definitions.l4
curl -X POST https://dev.jl4.legalese.com/service/deployments \
    -F "id=ifema-cross-defaults" \
    -F "sources=@/tmp/ifema-cross-defaults.zip"
```

The service auto-discovers functions annotated with `@export`, extracts JSON schemas from the L4 type declarations, and serves each function as a REST endpoint that accepts and returns JSON. The deployment is immediate (sub-second) and requires no compilation step beyond the L4 type checker.

**1. Cross-Default Detection** (`findCrossDefaults`) -- IFEMA §5(x)

Given a set of master agreements (with their cross-default thresholds from the IFEMA Schedule), a set of outstanding transactions, and a default event, this function returns the transaction IDs that are implicated by the cross-default cascade. The input types, expressed in L4:

```
DECLARE CrossDefaultInput HAS
    agreements   IS A LIST OF AgreementSummary
    transactions IS A LIST OF TransactionSummary
    dflt         IS A DefaultEventSummary

DECLARE AgreementSummary HAS
    agreementId IS A STRING    -- IFEMA master agreement ID
    partyA      IS A STRING    -- LEI of Party A
    partyB      IS A STRING    -- LEI of Party B
    threshold   IS A NUMBER    -- IFEMA Schedule Part VIII threshold

DECLARE TransactionSummary HAS
    transactionId IS A STRING  -- Individual FX transaction ID
    agreementId   IS A STRING  -- Governing master agreement
    amount        IS A NUMBER  -- Notional amount

DECLARE DefaultEventSummary HAS
    transactionId   IS A STRING  -- Transaction where default occurred
    defaultingParty IS A STRING  -- LEI of the defaulting party
    amount          IS A NUMBER  -- Amount in default
```

The algorithm:

1. Identify all master agreements where the defaulting party is Party A or Party B
2. Filter to agreements where the defaulted amount exceeds the Schedule's Threshold Amount (§5(x): "the aggregate principal amount of all such [Specified Indebtedness] which has been accelerated or is capable of being accelerated exceeds the Threshold Amount")
3. Collect all transaction IDs governed by those triggered agreements
4. Return the list of implicated transaction IDs

This is the function that bridges the structural component (NetworkX provides the agreements and transactions from the simulated network) to the legal component (L4 applies IFEMA's cross-default logic). In the stress test scenario, Société Générale NY's default on one transaction triggers cross-defaults across 3 master agreements and 12 transactions with other counterparties.

**2. Close-Out Netting** (`computeCloseOutNetting`) -- IFEMA §5.1(b)

Given a set of ACTUS cash flow events from the cross-defaulted transactions, this function computes the net settlement amount per currency. It implements IFEMA §5.1(b)(iii): "The Non-Defaulting Party shall aggregate [all Close-Out Amounts] so that all such amounts are netted into a single liquidated amount payable by one Party to the other."

The input type:

```
DECLARE NettingInput HAS
    defaultingPartyId IS A STRING           -- LEI of defaulting party
    currencies        IS A LIST OF STRING   -- Currency codes to net over
    payoffs           IS A LIST OF PayoffEvent

DECLARE PayoffEvent HAS
    contractId                  IS A STRING   -- ACTUS contract ID
    currency                    IS A STRING   -- ISO currency code
    payoff                      IS A NUMBER   -- Signed payoff (+ = receives, - = pays)
    isFromDefaultingPerspective IS A BOOLEAN  -- Whose contract role generated this
```

The output type:

```
DECLARE CurrencyNetting HAS
    currency    IS A STRING
    receivable  IS A NUMBER   -- Total NDP would receive in this currency
    payable     IS A NUMBER   -- Total NDP would pay in this currency
    net         IS A NUMBER   -- receivable - payable (+ = NDP receives)
    ndpReceives IS A BOOLEAN  -- TRUE if net > 0
```

The perspective flag is crucial: ACTUS computes payoffs from the contract holder's perspective, but close-out netting must be computed from the non-defaulting party's perspective. When `isFromDefaultingPerspective` is true, the signs are inverted: a positive ACTUS payoff (DP receives) becomes an NDP payable, and a negative ACTUS payoff (DP pays) becomes an NDP receivable.

### Cherry-Picking: The Legal Scenario That Only L4 Can Model

The stress test's "Right of Boom" scenario (Act 3) demonstrates how L4 captures legal reasoning that the other three components cannot model. When Bank X defaults, it may attempt cherry-picking: selectively performing on contracts where exchange rates have moved in its favor, while walking away from unfavorable contracts.

Cherry-picking is a well-known problem in derivatives law. A defaulting party has an economic incentive to perform only on in-the-money contracts (where market movement has made the contract profitable for them) while abandoning out-of-the-money contracts (where they would have to pay more than they receive). Without netting, the non-defaulting party would lose on both sides: they keep paying on contracts the DP selects, while bearing the losses on contracts the DP walks away from.

IFEMA's §5.1(a) is specifically designed to prevent this. It gives the non-defaulting party the right to close out "all, but not less than all" outstanding Currency Obligations. The "not less than all" language is the critical legal mechanism: it prevents the DP from keeping favorable contracts alive while defaulting on unfavorable ones.

**Concrete demonstration.** We construct a scenario with four FX contracts between Barclays (defaulting) and ABN AMRO (non-defaulting):

| Contract | Pair | Direction | Contract Rate | Market Rate | DP P&L |
|----------|------|-----------|--------------|-------------|--------|
| FX-001 | GBP/USD | Bank X sells GBP | 1.2500 | 1.3000 | -$150,000 |
| FX-002 | EUR/USD | Bank X buys EUR | 1.1000 | 1.0500 | +$100,000 |
| FX-003 | JPY/USD | Bank X sells JPY | 0.0067 | 0.0071 | -$200,000 |
| FX-004 | CHF/USD | Bank X buys CHF | 1.0800 | 1.0200 | +$60,000 |

The net portfolio mark-to-market for Bank X is -$190,000.

**Cherry-pick strategy.** Bank X would prefer to perform on FX-002 and FX-004 (collecting $160,000 in gains) while defaulting on FX-001 and FX-003 (avoiding $350,000 in losses). Net benefit to Bank X: +$510,000. Net loss to ABN AMRO: -$510,000.

**IFEMA response.** ABN AMRO invokes §5.1(a), closing out all four contracts. The `computeCloseOutNetting` endpoint receives all payoff events and aggregates them:

```
USD netting:
  NDP receivable (DP owes):  $350,000
  NDP payable (DP owed):     $160,000
  Net:                       +$190,000 (NDP receives)
```

**Result.** The cherry-picking is defeated by $700,000: Bank X goes from +$510,000 (cherry-pick) to -$190,000 (IFEMA netting). The non-defaulting party is protected.

This comparison is computed by `cherry_picking_demo.py`, which constructs the four-contract scenario, calls the live L4 endpoint for the netting calculation, and prints a side-by-side comparison of the two outcomes. The script validates that the L4 endpoint returns the same result as a local Python calculation, providing a cross-check of the L4 netting logic.

### Integration with the Simulation Pipeline

The L4 endpoints are integrated into the stress test pipeline via Python wrapper modules. The full data flow:

```
1. NetworkX (fxnet.py)
   Generates 35-bank interbank FX network (Barabasi-Albert core + periphery).
   Each edge has: IFEMA schedule terms (threshold, cure periods),
   ACTUS FXOUT contract terms (notionals, rates, dates), FIBO metadata (LEIs).
        |
        v
2. L4 findCrossDefaults (find_cross_defaults.py)
   Input: agreements (from master agreement edges), transactions (from
   transaction edges), default event (the shock scenario).
   Output: list of implicated transaction IDs.
   Legal question answered: "Which contracts are implicated by the default?"
        |
        v
3. ACTUS /events (actus_l4_bridge.py)
   Input: FXOUT contract terms for each implicated transaction.
   Output: maturity events with signed payoffs per currency leg.
   Financial question answered: "What are the cash flows?"
        |
        v
4. L4 computeCloseOutNetting (actus_l4_bridge.py)
   Input: all payoff events, tagged with perspective (DP or NDP).
   Output: net settlement per currency.
   Legal question answered: "What is the net amount owed after netting?"
        |
        v
5. Result
   Net settlement amounts per currency, with payer/payee determination.
   e.g., "NDP receives $1,437,500 USD, owes GBP 1,000,000"
```

The Python bridge calls the L4 REST endpoints with automatic fallback to local computation if the L4 service is unreachable. Each L4 function accepts JSON input shaped to match the upstream component's data structures, so integration is mechanical: extract the relevant fields from the NetworkX graph or ACTUS response, POST to the L4 endpoint, parse the JSON result.

This architecture achieves a clean separation of concerns:

| Component | Knows About | Does Not Know About |
|-----------|------------|---------------------|
| NetworkX | Network topology, counterparty relationships | Cash flows, legal rules, regulatory status |
| ACTUS | Cash flow mechanics, contract terms, risk factors | Network topology, legal consequences, regulatory status |
| FIBO | Entity classification, regulatory jurisdiction, LEIs | Cash flows, network topology, legal consequences |
| L4 | Contractual obligations, default consequences, netting rules | Cash flow computation, network generation, entity classification |

Each component is queried through its own API, and the pipeline orchestrator (currently Python scripts, eventually Mesa agents) coordinates the sequence. The components communicate through well-defined data structures: LEIs (from FIBO) identify parties across all components, ACTUS contract IDs link financial and legal representations, and IFEMA agreement IDs group transactions under netting sets.

### What the Formalization Revealed

Formalizing IFEMA in L4 revealed several properties of the agreement that are difficult to see in the natural language text:

1. **The type system is richer than expected.** IFEMA defines 8 categories of Events of Default, each with different parameters (cure periods, threshold amounts, governmental authorities). The `CurrencyObligation` type alone has 9 fields (obligor, obligee, currency, amount, value date, both parties' designated offices, source transaction, novation flag). L4's algebraic data types make this taxonomy explicit and machine-checkable, catching inconsistencies that would be invisible in natural language.

2. **The state machine has strategic depth.** Each party faces choices at multiple points: deliver or default, cure within the grace period or not, exercise close-out rights or suspend. The L4 encoding identifies 16 distinct provisions (states/transitions) in the main contract lifecycle, with 7 terminal states. L4's HENCE/LEST branching models this as a game tree: compliance and violation are both modeled outcomes, not just the happy path.

3. **Cross-contract interactions are the hard part.** An Event of Default on one transaction can trigger close-out rights across all transactions under the same master agreement, and cross-default clauses can cascade across master agreements with different counterparties. This portfolio-level reasoning -- across contracts, across counterparties -- is where L4 adds value that a single-contract analysis tool cannot provide. The simulation's cross-default detection found that a single default by Société Générale NY cascaded across 3 master agreements and 12 transactions.

4. **Netting is the key defensive mechanism.** IFEMA's "all but not less than all" close-out netting is specifically designed to prevent cherry-picking. The formalization makes this explicit: the netting function takes ALL obligations as input, not a subset, and the type system prevents partial application. The cherry-picking demo quantifies this: without netting, a defaulting party could extract $510,000 in value; with netting, it owes $190,000 -- a $700,000 difference that represents the protective value of the master agreement's netting provision.

5. **The ACTUS-IFEMA boundary is clean but non-trivial.** ACTUS computes per-contract cash flows assuming the contract terms are honored; IFEMA's legal logic takes over when they are not. The mapping requires careful handling of perspective (whose contract role generated the payoff?) and sign conventions (positive = receives in ACTUS, but receivable/payable classification depends on which party defaulted). The `isFromDefaultingPerspective` flag in the netting API encodes this mapping.

### L4 Language Design Considerations

Several aspects of L4's design proved particularly well-suited to this formalization:

**Isomorphic encoding.** L4's syntax was designed to read like legal language, making it possible to maintain a one-to-one correspondence between IFEMA clauses and L4 rules. Comments cite the specific IFEMA section being encoded, and the L4 rule structure mirrors the legal structure (conditions, obligations, consequences). This makes the formalization auditable by legal professionals, not just programmers.

**Deontic modality.** L4 distinguishes between what a party MUST do (obligation), MAY do (permission), and SHANT do (prohibition). These are first-class constructs, not encoded as Boolean flags. This distinction is critical for modeling strategic behavior: in the simulation, an agent that violates a MUST obligation enters the LEST branch, which has different legal consequences than following the HENCE branch.

**Game tree semantics.** The HENCE/LEST branching naturally models the contract as a two-player game. Each node in the tree is a party's turn to act; compliance (HENCE) and violation (LEST) are both modeled outcomes. The simulation's Mesa agents traverse this tree, making strategic decisions at each node. This is fundamentally different from a compliance-checking approach that only models the happy path.

**Typed JSON serialization.** L4 types (DECLARE ... HAS) are automatically serialized to and from JSON by the jl4-service runtime. This means the L4 API types serve as both the internal computation types and the external API schema, ensuring consistency. The JSON field names in the REST API match the L4 field names exactly, eliminating a class of integration bugs.

---

## For the "Stress test sequence" section: IFEMA State Machine

The L4 encoding of IFEMA defines a contract lifecycle as a sequence of states and transitions, depicted below. The state machine is auto-generated from the L4 source using `jl4-cli --state-graph`:

```
                         ExecuteAgreement
    [Negotiating] ────────────────────────────> [Active]
                                                   |
                                          FX Transaction
                                                   |
                                              ┌────┴────┐
                                         DeliverCcy  (timeout)
                                              |         |
                                         [Complete]  [Delivery Default]
                                                        |
                                                   ┌────┴────┐
                                              DeliverCcy  (cure period expires)
                                              (cure)       |
                                                |      [Event of Default]
                                          [Cured]          |
                                                    IssueCloseOutNotice
                                                           |
                                                    [Close-Out]
                                                           |
                                                    PerformLiquidation
                                                           |
                                                    [Settlement]
                                                           |
                                                   ┌───────┴───────┐
                                              PayNetSettlement  (timeout)
                                                   |                |
                                             [Wound Down]    [Payment Default]
```

Each box is a contract state; each arrow is an action taken by a party. The HENCE/LEST branching at each obligation creates the two-path structure: the left path represents compliance, the right path represents violation. In the stress test simulation, Mesa agents choose which path to take at each decision point.

---

## For References (additional)

Wong, M., et al. (2025), "L4: A Domain-Specific Language for Computational Law," Singapore Management University. https://github.com/smucclaw/l4-ide

ACTUS Financial Research Foundation (2024), "ACTUS Data Dictionary," Version 1.4. https://www.actusfrf.org

Enterprise Data Management Council (2024), "Financial Industry Business Ontology (FIBO)," Object Management Group. https://spec.edmcouncil.org/fibo/

The Foreign Exchange Committee (1997), "International Foreign Exchange Master Agreement (IFEMA)," Federal Reserve Bank of New York. https://www.newyorkfed.org/medialibrary/microsites/fmlg/files/ifema.pdf
