# IFEMA 1997 L4 Formalization

This directory contains an L4 formalization of the International Foreign Exchange Master Agreement (IFEMA) 1997.

## Architecture

The formalization distinguishes between two categories of legal provisions:

### Executable Logic (Contract Runtime)

These files define the **state machine** that governs contract execution - the provisions that create, modify, and discharge obligations:

| File | Section | Purpose |
|------|---------|---------|
| `ifema-main.l4` | Entry point | Unified contract router, like `main()` |
| `ifema-definitions.l4` | §1 | Type definitions (the contract's type system) |
| `ifema-section2-fx-transactions.l4` | §2 | Transaction creation and confirmation |
| `ifema-section3-settlement-netting.l4` | §3 | Settlement and novation netting |
| `ifema-section5-closeout.l4` | §5 | Close-out and liquidation on default |
| `ifema-regulative.l4` | Various | Deontic rules (MUST/MAY/SHANT obligations) |

### Legal Pragmas (Meta-Interpreter Configuration)

These files define **pragmas** - directives that configure how the legal system (courts, arbitrators) should interpret and enforce the contract. They don't generate state transitions during normal execution:

| File | Section | Pragma Type | Programming Analogy |
|------|---------|-------------|---------------------|
| `ifema-section4-representations.l4` | §4 | Preconditions | `assert()` / `require()` |
| `ifema-section6-force-majeure.l4` | §6 | Exception handling | `try/catch`, circuit breakers |
| `ifema-section7-expertise.l4` | §7 | Liability shields | `#![allow(unused)]` |
| `ifema-section8-miscellaneous.l4` | §8 | Runtime config | Various pragmas |
| `ifema-section9-jurisdiction.l4` | §9 | Interpreter selection | `#![target_os]` |

## The Pragma/Runtime Distinction

```
┌─────────────────────────────────────────────────────────────────┐
│                      LEGAL RUNTIME (Courts)                      │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  PRAGMAS - Configure the meta-interpreter:                 │ │
│  │                                                            │ │
│  │  §9.1 Governing Law ──────► Which jurisdiction's rules     │ │
│  │  §9.2 Jurisdiction ───────► Which courts have authority    │ │
│  │  §9.3 Jury Waiver ────────► Disable jury trial feature     │ │
│  │  §9.4 Immunity Waiver ────► Enable sovereign enforcement   │ │
│  │  §7   Expertise ──────────► Disable fiduciary inference    │ │
│  │  §8.6 Severability ───────► Partial invalidity handling    │ │
│  │  §8.7 Entire Agreement ───► Disable parol evidence         │ │
│  │  §4   Representations ────► Runtime assertions             │ │
│  └────────────────────────────────────────────────────────────┘ │
│                              ↓                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  EXECUTABLE LOGIC - The contract state machine:            │ │
│  │                                                            │ │
│  │  §2 Transactions ─────────► Create obligations             │ │
│  │  §3 Settlement ───────────► Net and discharge obligations  │ │
│  │  §5 Close-Out ────────────► Terminate on default           │ │
│  │  §6 Force Majeure ────────► Exception/interrupt handling   │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

### Pragma Details

| Pragma | Effect | When Invoked |
|--------|--------|--------------|
| **Governing Law** | Selects which jurisdiction's contract law applies | Dispute resolution |
| **Jurisdiction Consent** | Determines which courts can hear disputes | Filing lawsuit |
| **Jury Trial Waiver** | Bench trial only | Trial scheduling |
| **Immunity Waiver** | Sovereign parties can be sued | Enforcement |
| **Expertise (§7)** | Bars claims of bad advice, misunderstanding, fiduciary breach | Defense to claims |
| **Severability** | Invalid provisions don't void entire contract | Partial invalidity |
| **Entire Agreement** | Prior negotiations don't modify contract | Interpretation disputes |
| **Representations** | Assertions that trigger default if false | Ongoing monitoring |

### Why Pragmas Aren't "Dead Code"

From a pure execution perspective, these provisions may never be "called" in the happy path. A contract that executes perfectly - parties transact, deliver, settle - never invokes jurisdiction or immunity provisions.

But they're not dead code because:

1. **They shape behavior through deterrence** - Parties perform because they know the enforcement machinery exists
2. **They're conditionally reachable** - Disputes activate these provisions
3. **They configure the interpreter** - Courts read these when resolving ambiguity

This is like how a program's error handling code may never execute in testing but is essential for production robustness.

## Entry Point and Reachability

`ifema-main.l4` provides the unified entry point:

```
`IFEMA Contract`
       │
       ├── `Await Agreement Execution`
       │         │
       │         └── `Agreement Becomes Active`
       │                   │
       │                   └── `Active Contract Loop`  ← main event loop
       │                             │
       │         ┌──────────────────┼──────────────────┐
       │         ▼                  ▼                  ▼
       │   `Process FX        `Event of          `Force Majeure
       │    Transaction`       Default`           Occurred`
       │         │                  │                  │
       │         ▼                  ▼                  ▼
       │   `Transaction       `Close Out          `Transfer
       │    Complete`          Obligations`        Successful`
       │         │                  │                  │
       │         └──────────────────┴──────────────────┘
       │                            │
       │                            ▼
       │                     FULFILLED / BREACH
       │
       └── Pragmas (§4, §7, §8, §9) ← invoked by legal runtime on dispute
```

## File Dependencies

```
ifema-main.l4
    ├── ifema-definitions.l4 (types)
    ├── ifema-section2-fx-transactions.l4
    ├── ifema-section3-settlement-netting.l4
    ├── ifema-section4-representations.l4 [pragma]
    ├── ifema-section5-closeout.l4
    ├── ifema-section6-force-majeure.l4 [hybrid: executable + pragma]
    ├── ifema-section7-expertise.l4 [pragma]
    ├── ifema-section8-miscellaneous.l4 [pragma]
    ├── ifema-section9-jurisdiction.l4 [pragma]
    └── ifema-regulative.l4 (deontic rules)
```

## Testing

Each file includes `#EVAL` statements for constitutive logic and `#TRACE` statements for regulative provisions. Run with:

```bash
jl4 typecheck ifema/*.l4
jl4 eval ifema/ifema-main.l4
```

## Source Document

Based on IFEMA 1997 (International Foreign Exchange Master Agreement), published by the British Bankers' Association, Foreign Exchange Committee (NY Fed), Canadian Foreign Exchange Committee, and Tokyo Foreign Exchange Market Committee.
