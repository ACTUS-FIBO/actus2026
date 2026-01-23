# ACTUS 2026 - Computational Law for Financial Contracts

This repository contains L4 formalizations of financial master agreements, starting with IFEMA 1997 (International Foreign Exchange Master Agreement).

## What Useful Work Can We Do With This Encoding?

Encoding legal contracts in a formal language like L4 enables several powerful applications:

### 1. Visualization of Contract Logic

**See the contract's structure at a glance.**

L4's existing tooling (wrapping Graphviz) can render the contract's state transitions as a visual graph. Instead of reading 30 pages of legal prose, stakeholders can see:

- All possible states the contract can be in
- What events trigger transitions between states
- Which paths lead to FULFILLED vs BREACH
- Where obligations, permissions, and prohibitions apply

```
┌─────────────┐    Execute    ┌────────────┐   FX Txn    ┌───────────────┐
│ Negotiating │──────────────▶│   Active   │────────────▶│ Awaiting      │
└─────────────┘               └────────────┘             │ Delivery      │
                                    │                    └───────┬───────┘
                                    │ Terminate                  │
                                    ▼                    Deliver │ Fail
                              ┌────────────┐                     ▼
                              │ Wind Down  │             ┌───────────────┐
                              └────────────┘             │ Default/Cure  │
                                                         └───────────────┘
```

This is invaluable for:
- **Legal review**: Lawyers can verify the encoding matches intent
- **Training**: New staff can understand contract mechanics quickly
- **Compliance**: Auditors can trace regulatory requirements through the logic

### 2. Systemic Risk Simulation

**Model a global financial system and stress-test it.**

Using external tools like Python's NetworkX, we can:

1. **Construct a portfolio graph** of hundreds of thousands of IFEMA agreements between counterparties
2. **Instantiate each contract** with the L4 encoding providing the behavioral rules
3. **Simulate market conditions** over time (exchange rate movements, interest rate changes)
4. **Introduce shocks** (counterparty defaults, force majeure events, currency crises)
5. **Observe cascading effects** as defaults propagate through the network

```python
import networkx as nx
from l4_runtime import IFEMAContract

# Build the counterparty network
G = nx.DiGraph()
for agreement in load_agreements():
    contract = IFEMAContract(
        party_a=agreement.party_a,
        party_b=agreement.party_b,
        obligations=agreement.obligations
    )
    G.add_edge(agreement.party_a, agreement.party_b, contract=contract)

# Simulate a shock: major bank defaults
def simulate_default(G, defaulting_party):
    affected = []
    for neighbor in G.neighbors(defaulting_party):
        contract = G[defaulting_party][neighbor]['contract']
        # L4 logic determines: does this trigger close-out?
        if contract.triggers_event_of_default():
            close_out_amount = contract.calculate_close_out()
            affected.append((neighbor, close_out_amount))
    return affected

# Cascade analysis
cascade = simulate_default(G, "Lehman Brothers")
```

The L4 encoding provides the **behavioral kernel** for each contract node:
- When does a default in one contract trigger rights in another?
- How are close-out amounts calculated?
- What's the timing of cure periods and notice requirements?

### 3. Automated Compliance Checking

**Verify that contract execution follows the rules.**

Given a log of actual events (trades, payments, notices), the L4 encoding can:
- Validate that each action was permitted at the time it occurred
- Detect breaches or missed obligations
- Calculate damages or penalties per the contract terms
- Generate audit trails for regulators

### 4. Smart Contract Generation

**Compile L4 to executable code.**

The formal encoding can be compiled to:
- **Solidity** for blockchain-based derivatives
- **Python/Java** for traditional settlement systems
- **SQL triggers** for database-enforced constraints

The same L4 source ensures consistent semantics across platforms.

### 5. What-If Analysis

**Answer counterfactual questions.**

- "If PartyA had delivered 2 days late instead of 3, would it still be an Event of Default?"
- "Under what exchange rate would the close-out amount flip from PartyA paying to PartyB paying?"
- "If we had novation netting enabled, how would our exposure change?"

The formal model can be queried to explore scenarios without executing real transactions.

### 6. Contract Comparison and Diff

**Compare different agreement versions.**

When IFEMA is updated (e.g., 1997 → 2024 version), the L4 encodings can be diffed to show:
- Which states were added/removed
- How transition conditions changed
- Where obligations were strengthened or relaxed

This is far more precise than comparing prose documents.

### 7. Interoperability with ACTUS and FIBO

**Bridge bottom-up automata with top-down ontologies.**

L4 represents contracts as **automata** — state machines with transitions driven by events and conditions. This is a bottom-up, behavioral approach: we encode *what the contract does*.

Two major financial standards take a complementary top-down approach:

- **[ACTUS](https://www.actusfrf.org/)** (Algorithmic Contract Types Unified Standards) defines a taxonomy of contract types (PAM, ANN, NAM, etc.) with standardized cash flow patterns and risk factors
- **[FIBO](https://spec.edmcouncil.org/fibo/)** (Financial Industry Business Ontology) provides an OWL ontology classifying financial instruments, parties, and relationships

These frameworks answer *what kind of contract is this?* while L4 answers *how does this contract behave?*

```
         Top-Down (Taxonomic)                    Bottom-Up (Behavioral)
    ┌─────────────────────────────┐         ┌─────────────────────────────┐
    │         FIBO Ontology       │         │      L4 State Machine       │
    │  ┌───────────────────────┐  │         │                             │
    │  │ DerivativeContract    │  │         │  ┌─────┐  event  ┌─────┐   │
    │  │   └── FXForward       │  │   ←→    │  │ S1  │────────▶│ S2  │   │
    │  │        └── IFEMA      │  │         │  └─────┘         └─────┘   │
    │  └───────────────────────┘  │         │     │    MUST/MAY    │     │
    │                             │         │     ▼                ▼     │
    │         ACTUS Types         │         │  FULFILLED        BREACH   │
    │  ┌───────────────────────┐  │         │                             │
    │  │ PAM, ANN, NAM, STK... │  │         │  Provisions, obligations,   │
    │  │ Cash flow patterns    │  │         │  state transitions          │
    │  └───────────────────────┘  │         └─────────────────────────────┘
    └─────────────────────────────┘

                    "Meet in the Middle"
```

**Interpretation pathways:**

1. **L4 → ACTUS**: Map L4 contract states and cash flows to ACTUS contract types
   - Identify which ACTUS archetype (PAM, ANN, etc.) best matches the L4 behavior
   - Extract ACTUS-compatible attributes (notional, currency, day count, etc.)
   - Generate ACTUS JSON for integration with ACTUS-compatible systems

2. **L4 → FIBO**: Annotate L4 types with FIBO ontology classes
   - `Party` → `fibo-fnd-pty:Party`
   - `CurrencyObligation` → `fibo-der-drc:DerivativesCashflow`
   - `EventOfDefault` → `fibo-fnd-arr:Event`
   - Enable SPARQL queries across contract portfolios

3. **ACTUS/FIBO → L4**: Use taxonomic classification to select L4 templates
   - Given "this is an FX Forward under IFEMA", instantiate the L4 IFEMA encoding
   - Validate that the contract instance conforms to both the type and the behavior

This bidirectional mapping enables:
- **Regulatory reporting** in ACTUS/FIBO formats while preserving behavioral precision
- **Portfolio analytics** using FIBO's ontological reasoning
- **Risk calculations** using ACTUS's standardized cash flow projections
- **Behavioral verification** ensuring classified contracts actually behave as expected

## Repository Structure

```
actus2026/
├── README.md                 # This file
├── ifema/                    # IFEMA 1997 formalization
│   ├── README.md             # IFEMA-specific documentation
│   ├── ifema-main.l4         # Entry point and state machine
│   ├── ifema-definitions.l4  # Type definitions (§1)
│   ├── ifema-section*.l4     # Section-by-section encoding
│   └── ifema-regulative.l4   # Deontic rules (MUST/MAY/SHANT)
└── doc/
    └── specs/                # Design specifications
        └── HOMOICONICITY-SPEC.md
```

## Getting Started

### Prerequisites

- L4 toolchain (`jl4-cli`)
- Optional: Graphviz for visualization
- Optional: Python with NetworkX for simulation

### Running the Formalization

```bash
# Typecheck and evaluate
jl4-cli ifema/ifema-main.l4

# Generate state diagram (if visualization tools installed)
jl4-cli --visualize ifema/ifema-main.l4 -o ifema-states.svg
```

### Running Simulations

See the `examples/` directory (coming soon) for:
- Single contract execution traces
- Multi-contract portfolio simulation
- Stress testing scenarios

## Contributing

We welcome contributions of:
- Additional master agreement formalizations (ISDA, GMSLA, etc.)
- Simulation frameworks and examples
- Visualization improvements
- Documentation and tutorials

## References

- [IFEMA 1997](https://www.newyorkfed.org/fxc/annualreports/ar1997/ifema.html) - Source document
- [L4 Language](https://github.com/smucclaw/l4-ide) - The L4 toolchain
- [ACTUS](https://www.actusfrf.org/) - Algorithmic Contract Types Unified Standards

## License

[TBD]
