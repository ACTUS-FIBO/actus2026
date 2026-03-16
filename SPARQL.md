# FIBO SPARQL Endpoint for Regulatory Data

A lightweight SPARQL endpoint that serves Elisa's FIBO regulatory data (SEC-215 branch) over HTTP. Given a bank's LEI, you can query which regulators oversee it — FCA, PRA, EBA, ECB, etc.

## Quick Start

### Prerequisites

```bash
pip install rdflib flask
```

You need a local clone of the FIBO repository with the SEC-215 branch checked out:

```bash
cd ~/src/edmcouncil/fibo
git fetch upstream
git checkout upstream/SEC-215 -- \
  FBC/FunctionalEntities/EuropeanEntities/EuropeanFinancialServicesEntitiesIndividuals.rdf \
  FBC/FunctionalEntities/EuropeanEntities/EURegulatoryAgencies.rdf
```

### Start the server

```bash
cd ~/src/actus-fibo/actus2026
python3 src/py/fibo_sparql.py --fibo-dir ~/src/edmcouncil/fibo --port 7878
```

You should see:

```
Loading FIBO data from /Users/you/src/edmcouncil/fibo...
  Loaded EuropeanFinancialServicesEntitiesIndividuals.rdf (xml)
  Loaded EURegulatoryAgencies.rdf (xml)
  Loaded USFinancialServicesEntitiesIndividuals.rdf (xml)
  Loaded USRegulatoryAgencies.rdf (xml)
  Loaded ACTUS-examples.ttl (turtle)
  Total: 3500 triples

Starting SPARQL endpoint on http://localhost:7878/sparql
```

### Check it's working

Visit http://localhost:7878/ in a browser, or:

```bash
curl -s http://localhost:7878/ | python3 -m json.tool
```

Returns a JSON summary of loaded triples, entity count, and all LEIs in the graph.

## Querying

### Endpoint

```
GET  http://localhost:7878/sparql?query=<URL-encoded SPARQL>
POST http://localhost:7878/sparql  (Content-Type: application/sparql-query)
POST http://localhost:7878/sparql  (Content-Type: application/x-www-form-urlencoded, field: query)
```

Response format: `application/sparql-results+json` (standard SPARQL JSON results).

### The key query: LEI → Regulators

This is the query Mark needs for the stress test simulation. Given a set of LEIs, find all regulators that oversee each bank:

```bash
curl -s -G 'http://localhost:7878/sparql' --data-urlencode 'query=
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
'
```

Expected output (32 results, 10 EU/GB banks):

```
LEI                     Bank                                               Regulator
──────────────────────  ─────────────────────────────────────────────────  ──────────────────────────────────────────
BFXS5XCH7N0Y05NIXW11   ABN AMRO Bank                                     European Banking Authority (EBA) Regulator
BFXS5XCH7N0Y05NIXW11   ABN AMRO Bank                                     European banking regulatory agency and central bank
BFXS5XCH7N0Y05NIXW11   ABN AMRO Bank                                     Financial Conduct Authority
BFXS5XCH7N0Y05NIXW11   ABN AMRO Bank                                     Prudential Regulatory Authority
G5GSEF7VJP5I7OUK5573   Barclays Bank                                     European Banking Authority (EBA) Regulator
G5GSEF7VJP5I7OUK5573   Barclays Bank                                     European banking regulatory agency and central bank
G5GSEF7VJP5I7OUK5573   Barclays Bank                                     Financial Conduct Authority
G5GSEF7VJP5I7OUK5573   Barclays Bank                                     Prudential Regulatory Authority
851WYGNLUQLFZBSYGB56   Commerzbank                                       European Banking Authority (EBA) Regulator
...
213800O66553ESU7RD35   Société Générale                                  Prudential Regulatory Authority
```

### Query for a specific LEI

To find regulators for a single bank (e.g., Société Générale, LEI `213800O66553ESU7RD35`):

```bash
curl -s -G 'http://localhost:7878/sparql' --data-urlencode 'query=
PREFIX fibo-fnd-rel-rel: <https://spec.edmcouncil.org/fibo/ontology/FND/Relations/Relations/>
PREFIX cmns-id: <https://www.omg.org/spec/Commons/Identifiers/>
PREFIX cmns-rlcmp: <https://www.omg.org/spec/Commons/RolesAndCompositions/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?regulator WHERE {
    ?leiIRI fibo-fnd-rel-rel:hasTag "213800O66553ESU7RD35" .
    ?leiIRI cmns-id:identifies ?entity .
    ?funcEntity cmns-rlcmp:isPlayedBy ?entity .
    ?funcEntity cmns-rlcmp:isRegulatedBy ?reg .
    ?reg rdfs:label ?regulator .
}
'
```

### From Python

```python
import json
from urllib.request import Request, urlopen
from urllib.parse import urlencode

SPARQL_URL = "http://localhost:7878/sparql"

query = """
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
"""

url = f"{SPARQL_URL}?{urlencode({'query': query})}"
with urlopen(url) as resp:
    results = json.loads(resp.read())

for row in results["results"]["bindings"]:
    lei = row["lei"]["value"]
    bank = row["bankName"]["value"]
    reg = row["regulator"]["value"]
    print(f"{lei}  {bank:<45} {reg}")
```

### From the Jupyter notebook

```python
import subprocess, json

query = """..."""  # same SPARQL as above

result = subprocess.run(
    ["curl", "-s", "-G", "http://localhost:7878/sparql",
     "--data-urlencode", f"query={query}"],
    capture_output=True, text=True
)
data = json.loads(result.stdout)
for row in data["results"]["bindings"]:
    print(row["lei"]["value"], row["bankName"]["value"], row["regulator"]["value"])
```

## FIBO Data Model: How the Pieces Fit Together

Understanding the FIBO ontology structure helps when writing queries. The path from an LEI to its regulators involves three hops:

```
                    cmns-id:identifies         cmns-rlcmp:isPlayedBy        cmns-rlcmp:isRegulatedBy
  LEI Individual  ───────────────────→  Legal Entity  ←────────────────  Functional Entity  ─────────────────→  Regulator
  (GLEIF L1 URI)                        (Corporation)                   (CommercialBank,                       (FCA, PRA,
                                                                         InvestmentBank,                        EBA, ECB)
                                                                         SwapDealer, etc.)

  hasTag: "213800O66553ESU7RD35"        hasLegalName:                   rdfs:label:                            rdfs:label:
                                        "Société Générale"              "Société Générale"                     "Financial Conduct Authority"
```

Key namespaces:

| Prefix | URI | Used for |
|--------|-----|----------|
| `fibo-fnd-rel-rel` | `https://spec.edmcouncil.org/fibo/ontology/FND/Relations/Relations/` | `hasTag` (LEI string value) |
| `cmns-id` | `https://www.omg.org/spec/Commons/Identifiers/` | `identifies` (LEI → Entity link) |
| `cmns-rlcmp` | `https://www.omg.org/spec/Commons/RolesAndCompositions/` | `isPlayedBy`, `isRegulatedBy` |

Note: `isRegulatedBy` is in the **Commons** namespace (`cmns-rlcmp`), not in the FIBO FBC namespace as you might expect. This is because FIBO recently migrated several predicates to the OMG Commons Ontology Library.

## Data Coverage

The endpoint loads data from Elisa's SEC-215 branch of the FIBO repository. Current coverage:

| Region | Banks with LEIs | Banks with regulators | Status |
|--------|----------------|----------------------|--------|
| EU/GB  | 10             | 10                   | Complete |
| US     | Partial        | In progress          | ABN AMRO Securities, JPMorgan Chase done |

EU banks each have 2-4 regulators (mix of UK and EU authorities). US regulatory relationships are being added by Elisa.

## RDF Files Loaded

| File | Triples | Content |
|------|---------|---------|
| `EuropeanFinancialServicesEntitiesIndividuals.rdf` | ~1000 | Bank entities, LEIs, addresses, functional roles |
| `EURegulatoryAgencies.rdf` | ~200 | FCA, PRA, EBA, ECB definitions |
| `USFinancialServicesEntitiesIndividuals.rdf` | ~1800 | US bank entities (pre-existing + new) |
| `USRegulatoryAgencies.rdf` | ~300 | SEC, OCC, FDIC, Fed definitions |
| `ACTUS-examples.ttl` | ~200 | HSBC/Infosonics FX master agreement example |

Total: ~3500 triples.

## Configuration

| Option | Default | Description |
|--------|---------|-------------|
| `--port` | 7878 | HTTP port |
| `--host` | 0.0.0.0 | Bind address |
| `--fibo-dir` | `$FIBO_DIR` or `../../edmcouncil/fibo` | Path to FIBO repo root |

Environment variable `FIBO_DIR` overrides the default FIBO path.

## Limitations

- **In-memory only** — all triples are loaded into RAM (~3500 triples, negligible). No persistence.
- **No OWL reasoning** — rdflib does not perform OWL inference. Queries must follow explicit triples, not inferred ones.
- **No FIBO import chain** — we load only the files listed above, not the full FIBO dependency tree (~300 ontologies). This means some FIBO classes referenced in the data won't have their definitions loaded, but the regulatory query works because the relevant predicates and individuals are in the loaded files.
- **Single-threaded** — Flask development server. Fine for demo use, not production.
