# Draft Content for Technical Report

*For insertion into the project write-up. Organized by component contribution.*

---

## L4 Legal API: Cross-Default Detection and Close-Out Netting

Having parsed the full text of the standard IFEMA 1997 master agreement into the L4 domain-specific language (DSL), we query the L4 legal API to discover which of the transaction obligations in our network would be implicated by cross-default clauses, conditional on an initial default event by one specific bank.

### What L4 encodes

The IFEMA master agreement was formalized as approximately 1,750 lines of L4 across 11 modules, each corresponding to a section of the agreement:

| L4 Module | IFEMA Section | Content |
|-----------|--------------|---------|
| `ifema-definitions.l4` | Preamble, Schedule | Parties, currencies, obligations, 8 categories of Events of Default, thresholds |
| `ifema-section5-closeout.l4` | §5 | Close-out, liquidation, set-off, suspension, late interest |
| `ifema-main.l4` | All | Contract lifecycle state machine, event routing |
| *(+ 8 more modules)* | §2–§9 | FX transactions, settlement netting, representations, force majeure, etc. |

L4's purpose-built syntax models legal obligations as first-class constructs. Each party obligation is expressed with `MUST`/`MAY`/`SHANT` deontic modality, and each decision point branches into `HENCE` (comply) and `LEST` (violate) consequences, forming a game tree of strategic choices. This captures the distinction between what a party *should* do under the contract and what they *actually* do — and the legal consequences that flow from each choice.

### Query 1: Cross-default detection

The `findCrossDefaults` endpoint implements IFEMA §5(x). Given the network's master agreements (with their cross-default thresholds from the IFEMA Schedule), outstanding transactions, and a default event, it returns the transaction IDs implicated by the cross-default cascade:

1. Identify all master agreements where the defaulting bank is a counterparty
2. Filter to agreements where the defaulted amount exceeds the Threshold Amount specified in the Schedule
3. Collect all transaction IDs governed by those triggered agreements

In the stress test scenario, a single default by one bank cascades across multiple master agreements and transactions with other counterparties.

### Query 2: Close-out netting

The `computeCloseOutNetting` endpoint implements IFEMA §5.1(b)(iii): "The Non-Defaulting Party shall aggregate [all Close-Out Amounts] so that all such amounts are netted into a single liquidated amount payable by one Party to the other."

Given ACTUS cash flow events from the cross-defaulted transactions, it computes net settlement amounts per currency. This is the mechanism by which IFEMA defeats cherry-picking — the practice where a defaulting bank selectively performs on profitable contracts while walking away from unprofitable ones. IFEMA §5.1(a) gives the non-defaulting party the right to close out "all, but not less than all" outstanding Currency Obligations. The netting function takes ALL obligations as input, not a subset.

### Cherry-picking demonstration

We demonstrate this with a concrete scenario: four FX contracts, two in-the-money and two out-of-the-money for the defaulting bank. Under cherry-picking, the defaulting bank would collect $160,000 in gains while avoiding $350,000 in losses — a net benefit of $510,000 at the non-defaulting party's expense. Under IFEMA close-out netting, all four contracts are aggregated into a single liquidation, yielding a net settlement of $190,000 payable by the defaulting party. The cherry-picking is defeated by $700,000.

### Deployment

Both L4 functions are deployed as live REST endpoints at `https://dev.jl4.legalese.com/service/deployments/`:

- `ifema-cross-defaults/functions/findCrossDefaults/evaluation` — cross-default detection
- `ifema-close-out-netting/functions/computeCloseOutNetting/evaluation` — close-out netting

The endpoints accept and return JSON. Deployment is done by uploading a ZIP bundle of L4 source files to the `jl4-service` runtime, which auto-discovers `@export` functions and generates REST schemas from the L4 type declarations.

---

## ACTUS Cash Flow API: Settlement Volumes at Maturity

Having exported the contractual terms of each transaction in our network to the ACTUS FXOUT format, we query the ACTUS cash flow API to discover what would be the aggregate settlement volumes in the network at the various maturities, both with and without the aforementioned default of a specific bank.

### What ACTUS computes

Each FX transaction in the network is represented as an ACTUS FXOUT contract with terms including notional principals in both currencies, contract and settlement dates, and the agreed exchange rate. The ACTUS contract engine computes the maturity (MD) events with signed payoffs per currency leg.

### Integration with the legal layer

The ACTUS payoff calculation and IFEMA §5.1(b) liquidation arithmetic are two views of the same operation. The proof-of-concept uses both: ACTUS computes the cash flow per contract, and L4 applies the legal aggregation and netting rules across the portfolio. This provides a cross-validation opportunity — the net settlement computed by L4 must be consistent with the sum of ACTUS payoffs, subject to the netting rules.

The pipeline is:

```
NetworkX (topology)
  → L4 findCrossDefaults (which contracts are implicated?)
    → ACTUS /events (what are the cash flows per contract?)
      → L4 computeCloseOutNetting (what is the net settlement?)
        → Result: net settlement amounts per currency
```

### Deployment

The ACTUS contract simulation service runs at `localhost:8083` (Docker: `actus-server-rf20`). For the proof-of-concept, it runs locally alongside the simulation; the L4 endpoints run on the public staging server.

---

## FIBO Regulatory API: Implicated Regulators

Conditional on an initial default event by one specific bank, we query the FIBO ontology to obtain a list of all the regulators in the U.S. and Great Britain that would assist in handling the default event.

### What FIBO provides

Recent additions to FIBO, available at https://github.com/edmcouncil/fibo/, to support ACTUS include: (1) complete coverage for the ACTUS Taxonomy with mapping from ACTUS to the FIBO-equivalent contracts at a high level in ACTUSTaxonomy.rdf, (2) complete representation of the ACTUS data dictionary, in ACTUSContractTerms.rdf, and (3) a preliminary mapping from some of the data dictionary elements to their equivalent terms in FIBO, in ACTUSTermApplicabilityMapping.rdf. Test queries for various examples are planned for an upcoming release of FIBO, but these 3 ontologies will be published in the 2026Q1 release, planned for the week of 30 March 2026. Additional work planned includes completion of the mapping for applicability rules, the addition of mappings for contractual events needed to drive ACTUS simulations, and additional examples to show FIBO users how to take advantage of the combined capabilities.

For the purposes of this demonstration, the FIBO ontology also maps each bank's Legal Entity Identifier (LEI) to its regulatory relationships. The example banks and relationships used for demostration purposes have been added to the FIBO Financial Business and Commerce (FBC) module, under FunctionalEntities, to (1) EURegulatoryAgencies.rdf and EUFinancialServicesEntitiesIndividuals.rdf, under EuropeanEntities for UK/EU entities, and to (2) to USRegulatoryAgencies.rdf and USExampleIndividuals.rdf, under NorthAmericanEntities, for the US. The path through the ontology involves three hops:

```
LEI Individual → identifies → Legal Entity ← isPlayedBy ← Functional Entity → isRegulatedBy → Regulator
```

For example, Barclays Bank (LEI `G5GSEF7VJP5I7OUK5573`) is regulated by the Financial Conduct Authority, Prudential Regulatory Authority, European Banking Authority, and the ECB.

### SPARQL endpoint

The regulatory query is served via a lightweight SPARQL endpoint deployed at:

**`https://dev.jl4.legalese.com/sparql/`**

This loads FIBO data (~3,500 triples from 5 RDF files) into an in-memory rdflib graph and serves standard SPARQL queries over HTTPS. The endpoint accepts queries via URL parameter:

```
GET https://dev.jl4.legalese.com/sparql/?query=
  PREFIX fibo-fnd-rel-rel: <https://spec.edmcouncil.org/fibo/ontology/FND/Relations/Relations/>
  PREFIX cmns-id: <https://www.omg.org/spec/Commons/Identifiers/>
  PREFIX cmns-rlcmp: <https://www.omg.org/spec/Commons/RolesAndCompositions/>
  PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
  SELECT ?lei ?bankName ?regulator WHERE {
      ?leiIRI fibo-fnd-rel-rel:hasTag ?lei .
      ?leiIRI cmns-id:identifies ?entity .
      ?funcEntity cmns-rlcmp:isPlayedBy ?entity .
      ?funcEntity cmns-rlcmp:isRegulatedBy ?reg .
      ?funcEntity rdfs:label ?bankName .
      ?reg rdfs:label ?regulator .
  } ORDER BY ?bankName ?regulator
```

This returns 32 results covering all 10 EU/GB banks with their regulators (FCA, PRA, EBA, ECB). US regulatory relationships (SEC, OCC, FDIC, Federal Reserve) for the 10 example US banks are in work, with several available now. 

### Data coverage

| Region | Banks with LEIs | Banks with regulators | Regulators |
|--------|----------------|----------------------|------------|
| EU/GB  | 10             | 10                   | FCA, PRA, EBA, ECB |
| US     | Partial        | In progress          | SEC, OCC, FDIC, FRS, NYDFS, FINRA, CFTC |

### Deployment

The SPARQL service runs as a NixOS systemd unit on `dev.jl4.legalese.com`, behind the same nginx reverse proxy as the L4 endpoints. The FIBO RDF data files are bundled in the deployment package for reproducibility.

---

## FIBO-ACTUS Integration

The integration of ACTUS contract models into FIBO provides the ontological grounding for the entire system. Key mappings:

| ACTUS Concept | FIBO Representation |
|---------------|-------------------|
| FXOUT contract type | `fibo-der-drc-cur:CurrencyForwardOutright` |
| Contract parties (by LEI) | `fibo-fbc-fct-fse:FinancialServiceProvider`  is identified by `fibo-be-le-lei:LegalEntityIdentifier` |
| Master agreement | `fibo-der-drc-cur:ForeignExchangeMasterAgreement` (references IFEMA template) |
| Settlement netting | `fibo-der-drc-cur:ForeignExchangeSettlementNettingProvision` |
| Credit event / default | `fibo-fbc-dae-cre:FailureToPay` |

The example data adds individual bank entities with their LEIs, designated offices, functional roles (commercial bank, investment bank, swap dealer), and regulatory relationships. This allows the system to resolve a bank's LEI to its regulators — the query that drives the FIBO component of the stress test.

The ACTUS-examples.ttl file in the FIBO repository contains a real FX master agreement example (HSBC/Infosonics, sourced from SEC EDGAR filings), demonstrating that the FIBO ontology can represent actual financial contracts with ACTUS terms attached.

---

## Architecture Summary

The four components are queried through separate APIs, each answering a different class of question:

| Component | Question | Example Answer |
|-----------|----------|---------------|
| **NetworkX** | What's the topology? | "Bank_0 has 7 counterparties across 12 transactions" |
| **L4** | What are the legal consequences? | "Cross-default implicates 12 transactions; netting yields $190K" |
| **ACTUS** | What are the cash flows? | "Aggregate settlement volume is $45M across 3 maturities" |
| **FIBO** | Who regulates this? | "FCA, PRA, and EBA are implicated" |

All L4 and FIBO endpoints are publicly accessible:

| Endpoint | URL |
|----------|-----|
| L4 cross-default detection | `https://dev.jl4.legalese.com/service/deployments/ifema-cross-defaults/functions/findCrossDefaults/evaluation` |
| L4 close-out netting | `https://dev.jl4.legalese.com/service/deployments/ifema-close-out-netting/functions/computeCloseOutNetting/evaluation` |
| FIBO SPARQL | `https://dev.jl4.legalese.com/sparql/` |

Python wrapper modules (`find_cross_defaults.py`, `actus_l4_bridge.py`, `cherry_picking_demo.py`) orchestrate the pipeline and provide fallback computation if any remote service is unreachable.

---

## References

Wong, M., et al. (2025), "L4: A Domain-Specific Language for Computational Law," Singapore Management University. https://github.com/smucclaw/l4-ide

ACTUS Financial Research Foundation (2024), "ACTUS Data Dictionary," Version 1.4. https://www.actusfrf.org

Enterprise Data Management Council (2024), "Financial Industry Business Ontology (FIBO)," Object Management Group. https://spec.edmcouncil.org/fibo/

The Foreign Exchange Committee (1997), "International Foreign Exchange Master Agreement (IFEMA)," Federal Reserve Bank of New York. https://www.newyorkfed.org/medialibrary/microsites/fmlg/files/ifema.pdf
