#!/usr/bin/env python3
"""
Demo: NetworkX interbank network → L4 cross-default detection

Generates Mark's interbank FX network using fxnet.py, assigns IFEMA
threshold amounts to each master agreement edge, simulates a bank
default, and calls the L4 cross-default API to identify the cascade.

This shows the full pipeline: NetworkX → Python → L4 REST API → result.
"""

import sys
import os
import random
import json

# Add src/py to path so we can import siblings
sys.path.insert(0, os.path.dirname(__file__))

import fxnet
import find_cross_defaults as fcd


def run_demo():
    # -------------------------------------------------------------------------
    # Step 1: Generate Mark's interbank network
    # -------------------------------------------------------------------------
    print("=" * 70)
    print("Step 1: Generating interbank FX network (fxnet.py)")
    print("=" * 70)

    CFG = dict(fxnet.CFG)  # copy Mark's config
    CFG['barabalb_n'] = 8  # smaller network for demo clarity
    CFG['mstagmt_peri_n'] = 5
    CFG['trade_count'] = 20
    CFG['rand_seed'] = 42

    random.seed(CFG['rand_seed'])
    import numpy as np
    np.random.seed(CFG['rand_seed'])

    mast = fxnet.gen_master_agreements(CFG)
    tran = fxnet.gen_transaction_network(CFG, mast)

    print(f"  Banks (nodes): {mast.number_of_nodes()}")
    print(f"  Master agreements (edges): {mast.number_of_edges()}")
    print(f"  FX transactions: {tran.number_of_edges()}")
    print()

    # -------------------------------------------------------------------------
    # Step 2: Assign IFEMA threshold amounts to master agreements
    # -------------------------------------------------------------------------
    # In Mark's full simulation, these come from fx_contracts.make_l4_terms().
    # Here we assign random thresholds for demonstration.
    print("Step 2: Assigning IFEMA Schedule Part VIII threshold amounts")
    print("-" * 70)

    rng = random.Random(CFG['rand_seed'])
    threshold_choices = [50, 100, 200, 500, 1000]  # in thousands

    for u, v in mast.edges():
        threshold = rng.choice(threshold_choices)
        mast[u][v]['threshold'] = threshold
        print(f"  MA {u:>3}↔{v:<3}  threshold: ${threshold:,}K")

    print()

    # -------------------------------------------------------------------------
    # Step 3: Pick a bank to default
    # -------------------------------------------------------------------------
    # Choose a well-connected core bank for maximum cascade potential
    core_nodes = [n for n, d in mast.nodes(data=True) if d.get('iscore')]
    degrees = {n: mast.degree(n) for n in core_nodes}
    defaulting_bank = max(degrees, key=degrees.get)

    # Find a transaction this bank is involved in
    defaulting_txns = [(u, v, k, d) for u, v, k, d in tran.edges(keys=True, data=True)
                       if u == defaulting_bank or v == defaulting_bank]

    if not defaulting_txns:
        print(f"Bank {defaulting_bank} has no transactions — try a different seed")
        return

    du, dv, dk, dd = defaulting_txns[0]
    # Scale up the default amount to demonstrate cascade dynamics.
    # In Mark's full simulation, amounts would be realistic (millions).
    # Here fxnet generates small lognormal amounts, so we amplify.
    default_amt = max(dd['amt'], 200)

    print(f"Step 3: Simulating default")
    print("-" * 70)
    print(f"  Defaulting bank: {defaulting_bank} (degree {degrees[defaulting_bank]}, core={mast.nodes[defaulting_bank].get('iscore')})")
    print(f"  Defaulting transaction: TX-{du}-{dv}-{dk} (amount: ${default_amt:,}K)")
    print(f"  Counterparty in default: {dv if du == defaulting_bank else du}")
    print()

    # -------------------------------------------------------------------------
    # Step 4: Build cross-default API inputs from the NetworkX graph
    # -------------------------------------------------------------------------
    print("Step 4: Extracting data from NetworkX graph for L4 API")
    print("-" * 70)

    # Master agreements: one per edge in the undirected graph
    agreements = []
    for u, v, data in mast.edges(data=True):
        agreements.append({
            "agreementId": f"MA-{u}-{v}",
            "partyA": str(u),
            "partyB": str(v),
            "threshold": data['threshold'],
        })

    # Transactions: one per edge in the directed multigraph
    transactions = []
    for u, v, key, data in tran.edges(keys=True, data=True):
        # Map transaction to its governing master agreement
        # The master agreement is the undirected edge between min/max of the parties
        ma_u, ma_v = min(u, v), max(u, v)
        # Check this edge actually exists in the master agreement graph
        if mast.has_edge(ma_u, ma_v) or mast.has_edge(ma_v, ma_u):
            transactions.append({
                "transactionId": f"TX-{u}-{v}-{key}",
                "agreementId": f"MA-{ma_u}-{ma_v}",
                "amount": data['amt'],
            })

    dflt = {
        "transactionId": f"TX-{du}-{dv}-{dk}",
        "defaultingParty": str(defaulting_bank),
        "amount": default_amt,
    }

    print(f"  Agreements: {len(agreements)}")
    print(f"  Transactions: {len(transactions)}")
    print(f"  Default event: {json.dumps(dflt)}")
    print()

    # -------------------------------------------------------------------------
    # Step 5: Call the L4 cross-default API
    # -------------------------------------------------------------------------
    print("Step 5: Calling L4 cross-default detection API")
    print("-" * 70)

    # Show which agreements involve the defaulting bank and their thresholds
    print(f"  Agreements involving bank {defaulting_bank}:")
    for a in agreements:
        if str(defaulting_bank) in (a['partyA'], a['partyB']):
            other = a['partyB'] if a['partyA'] == str(defaulting_bank) else a['partyA']
            triggered = default_amt >= a['threshold']
            symbol = "TRIGGERED" if triggered else "not triggered"
            print(f"    {a['agreementId']:>10}  ↔ bank {other:<3}  "
                  f"threshold ${a['threshold']:,}K  "
                  f"vs default ${default_amt:,}K → {symbol}")
    print()

    result = fcd.find_cross_defaults(agreements, transactions, dflt)

    print(f"  Cross-defaulted transactions: {result}")
    print(f"  Count: {len(result)} out of {len(transactions)} total")
    print()

    # -------------------------------------------------------------------------
    # Step 6: Analyze the cascade
    # -------------------------------------------------------------------------
    print("Step 6: Cascade analysis")
    print("-" * 70)

    # Which counterparties are affected?
    affected_agreements = set()
    for txn_id in result:
        for t in transactions:
            if t['transactionId'] == txn_id:
                affected_agreements.add(t['agreementId'])

    affected_counterparties = set()
    for a in agreements:
        if a['agreementId'] in affected_agreements:
            if a['partyA'] != str(defaulting_bank):
                affected_counterparties.add(a['partyA'])
            if a['partyB'] != str(defaulting_bank):
                affected_counterparties.add(a['partyB'])

    print(f"  Defaulting bank: {defaulting_bank}")
    print(f"  Affected counterparties (may exercise close-out): {sorted(affected_counterparties)}")
    print(f"  Cross-defaulted master agreements: {sorted(affected_agreements)}")
    print(f"  Total transactions subject to close-out: {len(result)}")

    # Compute total notional exposure
    total_exposure = sum(
        t['amount'] for t in transactions if t['transactionId'] in result
    )
    print(f"  Total notional exposure in cross-defaulted transactions: ${total_exposure:,}K")
    print()
    print("=" * 70)
    print("Done. The L4 legal reasoning engine identified the cross-default")
    print("cascade from the IFEMA contractual provisions (§5(x)/§5(xiii)).")
    print("=" * 70)


if __name__ == "__main__":
    run_demo()
