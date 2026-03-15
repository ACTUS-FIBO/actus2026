# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This repo contains L4 formalizations of financial master agreements (starting with IFEMA 1997) and Python tooling for a multi-component interbank FX stress-test simulation. The L4 encoding serves as the **Legal API** in a four-component architecture: Mesa (orchestrator), NetworkX (structural), ACTUS (cash flows), FIBO (regulatory), and L4 (legal consequences).

## Architecture

```
actus2026/
  ifema/*.l4              -- IFEMA 1997 formalization in L4 (state machine, deontic rules)
  ifema/find-cross-defaults.l4 -- Cross-default API (@export, imports ifema-definitions)
  ifema/close-out-netting.l4 -- Netting API (@export, imports ifema-section5-closeout)
  src/py/fxnet.py         -- NetworkX interbank network generator (Barabasi-Albert core + periphery)
  src/py/fx_contracts.py  -- Contract term constructors (ACTUS, FIBO JSON-LD, L4/IFEMA schedule)
  doc/specs/              -- Language design specs (homoiconicity, first-class obligations)
  shock-simulation-spec/  -- Stress test design documents
  source docs and templates/ -- Source IFEMA PDF and trade confirmation examples
  simulation/             -- (planned) Python/Mesa/NetworkX simulation harness
```

### Key Integration Points

- **ACTUS CE (Credit Event) → IFEMA EventOfDefault**: When ACTUS transitions a contract to Default state, IFEMA legal logic takes over (close-out rights, netting, cherry-picking detection)
- **ACTUS STD payoff ↔ IFEMA §5.1(b) liquidation**: Cross-validatable — same arithmetic from two perspectives
- **L4 HENCE/LEST branching**: Models strategic choice (comply vs. breach) as a game tree, not just rule enforcement

### Related Repositories (added as working directories)

#### L4 Standard Libraries (`/Users/mengwong/src/smucclaw/l4-ide/main/jl4-core/libraries/`)

20 L4 library files including 7 ACTUS files. Built with Haskell/Cabal (`jl4-core.cabal`).

| File | Purpose |
|------|---------|
| `actus.l4` | Main entry — re-exports all ACTUS modules, POF/STF functions, FXOUT evaluation |
| `actus-core.l4` | Type taxonomy: ~32 contract types (PAM, ANN, FXOUT, etc.), roles, performance status, currencies |
| `actus-terms.l4` | Contract term records including `FXOUT Terms` |
| `actus-events.l4` | 15 event types (IED, PR, MD, IP, CE, STD, TD, etc.) with ordering and predicates |
| `actus-state.l4` | Contract state variables, performance predicates (`is in default`, `outstanding balance`) |
| `actus-daycount.l4` | Year fraction calculations (A360, A365) for interest accrual |
| `actus-schedule.l4` | Schedule generation (monthly payments, date arithmetic) |

Support libraries: `prelude.l4` (list ops), `daydate.l4` (date arithmetic), `currency.l4`, `legal-persons.l4`, `jurisdiction.l4`, `math.l4`, `llm.l4`.

```bash
# Run L4 library tests
cd /Users/mengwong/src/smucclaw/l4-ide/main/jl4-core
cabal test jl4:test:jl4-test
```

#### ACTUS Reference Implementation (`/Users/mengwong/src/actusfrf/`)

11 repositories implementing the ACTUS standard. Java 17, Gradle 8.4+, Spring Boot.

| Directory | Purpose | Key Files |
|-----------|---------|-----------|
| `actus-tests/tests/` | Reference test cases (19 contract types) | `actus-tests-fxout.json` — 12 FXOUT test cases |
| `actus-dictionary/` | JSON schema: terms, taxonomy, applicability | `actus-dictionary.json` (176KB master), v1.4 |
| `actus-service/` | Contract simulation REST service (port 8083) | `data/demos/json/demo_fxout*.json` |
| `actus-riskservice/` | Risk factor API (port 8082, needs MongoDB) | |
| `actus-techspecs/` | Formal specification (LaTeX→PDF) | `actus-techspecs.pdf` |
| `actus-webapp/` | React demo app (backend 8080, frontend 3000) | |
| `actus-docker-networks/` | Docker Compose for full stack | `quickstart-docker-actus-rf20.yml` |
| `actus-userguides/` | Docusaurus documentation site | Includes FXOUT docs |

```bash
# Build & run contract simulation service
cd /Users/mengwong/src/actusfrf/actus-service
./gradlew clean build && ./gradlew bootRun  # port 8083

# Build & run risk service
cd /Users/mengwong/src/actusfrf/actus-riskservice
./gradlew clean build && ./gradlew bootRun  # port 8082 (needs MongoDB)

# Build tech spec PDF
cd /Users/mengwong/src/actusfrf/actus-techspecs && ./build.sh

# Regenerate dictionary JSON from Excel
cd /Users/mengwong/src/actusfrf/actus-dictionary/scripts && Rscript create-dictionary.R
```

Note: `actus-core` library (Maven dependency) requires auth token from https://www.actusfrf.org/developers.

#### FIBO Ontology (`/Users/mengwong/src/edmcouncil/fibo/`)

Financial Industry Business Ontology (OWL/RDF). 298 ontology files across 11 domains. MIT-licensed, OMG-standardized.

Key directories for this project:

| Path | Relevance |
|------|-----------|
| `ACTUS/ACTUSTaxonomy.rdf` | ACTUS contract types mapped to FIBO classes |
| `ACTUS/ACTUSContractTerms.rdf` | Data dictionary in OWL |
| `ACTUS/ACTUS-examples.ttl` | Real HSBC/Infosonics FX master agreement from SEC EDGAR; references IFEMA template |
| `DER/DerivativesContracts/CurrencyContracts.rdf` | `ForeignExchangeMasterAgreement`, `CurrencyForwardOutright`, `ForeignExchangeSettlementNettingProvision` |
| `FND/Agreements/Contracts.rdf` | Base contract model (parties, terms, payment provisions) |
| `FBC/DebtAndEquities/CreditEvents/` | `FailureToPay` — maps to ACTUS CE and IFEMA EventOfDefault |
| `IND/ForeignExchange/` | `CurrencySpotRate`, `CurrencyForwardRate` |

```bash
# Regenerate ontology metadata
cd /Users/mengwong/src/edmcouncil/fibo/etc/dev_toolkit && ./build-about.sh
```

## Commands

### L4 Formalization

```bash
# Typecheck the IFEMA encoding
jl4-cli ifema/ifema-main.l4

# Generate state diagram visualization
jl4-cli --visualize ifema/ifema-main.l4 -o ifema-states.svg
```

### Python Scripts

```bash
# Run the network generator (outputs .tex, .csv, .pik files in cwd)
python3 src/py/fxnet.py

# Run the contract term constructors (prints JSON examples)
python3 src/py/fx_contracts.py
```

### ACTUS Docker Stack (for cross-validation)

```bash
cd ../actus-docker-networks  # sibling repo
docker compose -f quickstart-docker-actus-rf20.yml -p quickstart-docker-actus-rf20 up
# ACTUS server on :8083, risk server on :8082, MongoDB on :27018
```

### Python Dependencies

```bash
python3 -m venv .venv && source .venv/bin/activate
pip3 install networkx numpy pandas matplotlib awesome-actus-lib mesa
```

## L4 Language Conventions in This Repo

- **Section headings**: `§` and `§§` markers with backtick-quoted names
- **Imports**: `IMPORT \`ifema-definitions\`` — each IFEMA section is a separate .l4 file
- **Type declarations**: `DECLARE ... IS ONE OF` (sum types) or `DECLARE ... HAS` (product types)
- **Regulative rules**: `PARTY p MUST/MAY/SHANT action WITHIN n HENCE ... LEST ...`
- **Constitutive rules**: `GIVEN ... GIVETH ... MEANS` (pure functions)
- **Tests**: `#TRACE` directives at the bottom of ifema-main.l4
- **Comments**: `--` for line comments

## IFEMA Encoding Structure

`ifema-main.l4` is the entry point — it imports all sections and defines the contract state machine. Provisions are parameterized by party roles (obligor/obligee, defaulting/non-defaulting) rather than hardcoding PartyA/PartyB. The state machine is a game tree where HENCE = comply and LEST = violate.

The encoding covers: FX transactions (§2), settlement netting (§3), representations (§4, pragma), close-out/liquidation (§5), force majeure (§6), expertise (§7, pragma), miscellaneous (§8, pragma), jurisdiction (§9, pragma), and deontic rules.

## Python Network Generator (fxnet.py)

Generates a two-tier interbank network: Barabasi-Albert core (15 nodes, scale-free) + anti-preferential periphery (20 nodes). Outputs TikZ (.tex), edge lists (.csv), and pickle (.pik) files. Configuration via the `CFG` dict at the top of the file. `bilateral_net()` collapses MultiDiGraph transactions into net bilateral exposures.

## Build Status

The IFEMA L4 encoding is complete. The Python simulation harness (Mesa agents, ACTUS bridge, IFEMA-to-Python transpilation) is planned but not yet implemented. See the Build Status table in README.md for detailed status.
