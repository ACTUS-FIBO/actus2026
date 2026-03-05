# ACTUS 2026 - Computational Law for Financial Contracts

This repository contains L4 formalizations of financial master agreements, starting with IFEMA 1997 (International Foreign Exchange Master Agreement). The L4 encoding serves as the **Legal API** in a multi-component stress-testing simulation of interbank FX networks.

## Project Context

This work is part of a collaboration (Flood, Kendall, Rivett, Wilson, Wong) to demonstrate feasibility of parsing and modeling financial contracts in machine-readable format, capturing: (a) promised cash flows, (b) legal commitments and contingencies, and (c) descriptive metadata for accounting and reporting. The proof of concept focuses on spot and forward FX contracts governed by IFEMA.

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

| Component | Question | Example |
|-----------|----------|---------|
| **NetworkX** | What's the topology? | "Bank_0 has 7 counterparties" |
| **ACTUS** | What are the cash flows? | "Bank_3's VaR is $45M" |
| **FIBO** | Who regulates this? | "SEC and FCA are implicated" |
| **L4** | What are the legal consequences? | "Cherry-picking violates §5.1; close-out netting yields $3.7M" |

### Competency Questions

The simulation aims to answer one key question per facet:

1. **Legal (L4):** Can we itemize all counterparties' contractually defined options in the event of counterparty default, and can we do this at system scale?
2. **Cash flows (ACTUS):** Can we estimate (pre-default) the value at risk for each bank's FX portfolio, and visualize exposures at system scale?
3. **Regulatory (FIBO):** Can we identify all global regulators implicated in a default event, including bank-regulator mappings and aggregate exposure amounts?

## The Stress Test: Left of Boom, Boom, Right of Boom

### Act 1: Left of Boom -- Network Formation

Generate a simulated network of banks connected by IFEMA-governed FX contracts:

```
Generating interbank FX network...
  Bank_0 (capital: $2.4B, jurisdiction: New York)
  Bank_1 (capital: $1.8B, jurisdiction: London)
  ...
  Bank_7 (capital: $0.9B, jurisdiction: Tokyo)

Generated 20 IFEMA agreements with 47 FX transactions
Network: 8 nodes, 20 edges, avg degree 5.0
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

| Contract | Counterparty | Bank_X owes | Bank_X receives | Net to Bank_X |
|----------|-------------|------------|----------------|---------------|
| #1 | Bank_A | $5M USD | EUR 4.2M (=$4.6M) | -$400K |
| #2 | Bank_B | EUR 3M (=$3.3M) | $3.8M USD | +$500K |
| #3 | Bank_A | $2M USD | JPY 220M (=$1.9M) | -$100K |
| #4 | Bank_C | EUR 1M (=$1.1M) | $1.5M USD | +$400K |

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

## Transpilation: L4 to Python/Mesa

The L4 encoding transpiles to Python for direct integration with Mesa:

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

### Layer 2: Constitutive functions --> Pure Python functions

L4 `GIVEN ... GIVETH ... MEANS` blocks become calculation functions. These translate nearly 1:1 because L4's constitutive logic is already functional -- no state mutation, no deontic modality.

```
L4:  `calculate close out amount`       Python:  def calculate_close_out_amount(
       obligation closeOutDate                     obligation, close_out_date,
       liborRate fxRate                             libor_rate, fx_rate):
     GIVETH A CloseOutAmount                       ...
```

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

### Transpilation output structure

```
ifema_contract/
  __init__.py
  types.py           <-- Layer 1: from DECLARE blocks
  calculations.py    <-- Layer 2: from constitutive GIVEN/GIVETH
  state_machine.py   <-- Layer 3: from regulative PARTY/MUST/MAY/HENCE/LEST
  mesa_agent.py      <-- Mesa BankAgent wrapping the above
  simulation.py      <-- Mesa Model + NetworkX graph
```

## What Useful Work Can We Do With This Encoding?

Beyond the stress test simulation, the L4 encoding enables:

### Visualization of Contract Logic

L4's tooling renders contract state transitions as visual graphs:

```
+-----------+    Execute    +----------+   FX Txn    +-------------+
| Negotiat- |------------->|  Active  |------------>| Awaiting    |
| ing       |              +----------+             | Delivery    |
+-----------+                    |                  +------+------+
                                 | Terminate               |
                                 v                  Deliver | Fail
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
  |  PAM, ANN, NAM, STK...   |         |                           |
  +---------------------------+         +---------------------------+
```

## Build Status

| Component | Status | Notes |
|-----------|--------|-------|
| Individual contract state machine | Done | `ifema-main.l4` -- HENCE/LEST game tree |
| Type definitions (§1) | Done | `ifema-definitions.l4` |
| FX Transactions (§2) | Done | `ifema-section2-fx-transactions.l4` |
| Settlement netting (§3) | Done | `ifema-section3-settlement-netting.l4` |
| Representations (§4) | Done | `ifema-section4-representations.l4` [pragma] |
| Close-out and liquidation (§5) | Done | `ifema-section5-closeout.l4` |
| Force majeure (§6) | Done | `ifema-section6-force-majeure.l4` |
| Expertise (§7) | Done | `ifema-section7-expertise.l4` [pragma] |
| Miscellaneous (§8) | Done | `ifema-section8-miscellaneous.l4` [pragma] |
| Jurisdiction (§9) | Done | `ifema-section9-jurisdiction.l4` [pragma] |
| Deontic rules | Done | `ifema-regulative.l4` |
| Portfolio-level netting rules | Planned | Anti-cherry-picking sweep across contracts |
| L4 to Python transpilation | Planned | Types + functions + state machine |
| Mesa BankAgent | Planned | Agent strategies (comply/default/cherry-pick) |
| NetworkX graph construction | Planned | Synthetic portfolio generation |
| Demo harness | Planned | Three-act stress test narrative |

## Repository Structure

```
actus2026/
+-- README.md                 # This file
+-- ifema/                    # IFEMA 1997 formalization
|   +-- README.md             # IFEMA-specific documentation
|   +-- ifema-main.l4         # Entry point and state machine
|   +-- ifema-definitions.l4  # Type definitions (§1)
|   +-- ifema-section*.l4     # Section-by-section encoding
|   +-- ifema-regulative.l4   # Deontic rules (MUST/MAY/SHANT)
+-- doc/
|   +-- specs/                # Design specifications
|       +-- HOMOICONICITY-SPEC.md
+-- shock-simulation-spec/    # Stress test design documents
```

## Getting Started

### Prerequisites

- L4 toolchain (`jl4-cli`)
- Python 3.10+ with Mesa and NetworkX (for simulation)
- Optional: Graphviz for visualization

### Running the Formalization

```bash
# Typecheck and evaluate
jl4-cli ifema/ifema-main.l4

# Generate state diagram (if visualization tools installed)
jl4-cli --visualize ifema/ifema-main.l4 -o ifema-states.svg
```

### Running the Stress Test Simulation

```bash
# (coming soon)
python simulation/simulate.py --banks 8 --contracts-per-bank 5 --seed 42
```

## References

- [IFEMA 1997](https://www.newyorkfed.org/fxc/annualreports/ar1997/ifema.html) - Source document
- [IFEMA Guide](https://www.newyorkfed.org/medialibrary/microsites/fmlg/files/ifemagui.pdf) - Commentary and guidance
- [L4 Language](https://github.com/smucclaw/l4-ide) - The L4 toolchain
- [ACTUS](https://www.actusfrf.org/) - Algorithmic Contract Types Unified Standards
- [FIBO](https://spec.edmcouncil.org/fibo/) - Financial Industry Business Ontology
- [Mesa](https://mesa.readthedocs.io/) - Agent-based modeling in Python
- [NetworkX](https://networkx.org/) - Network analysis in Python

## License

[TBD]
