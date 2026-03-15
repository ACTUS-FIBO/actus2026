#!/usr/bin/env python3
"""
actus_l4_bridge.py — Bridge between L4 legal reasoning and ACTUS cash flow engine.

Full pipeline:
  1. Generate interbank FX network (fxnet.py)
  2. Simulate a default event
  3. L4 detects cross-default cascade (find_cross_defaults)
  4. ACTUS computes cash flows for all affected transactions
  5. IFEMA §5.1(b) close-out netting calculates net settlement amounts

This demonstrates the four-component architecture:
  NetworkX (structure) → L4 (legal) → ACTUS (cash flows) → results
"""

import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import URLError
from typing import Any, Dict, List, Tuple

sys.path.insert(0, os.path.dirname(__file__))
import find_cross_defaults as fcd

# ACTUS server endpoint
ACTUS_URL = os.environ.get("ACTUS_URL", "http://localhost:8083")


def call_actus_events(contract: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Call the ACTUS server to compute events for a single contract."""
    payload = json.dumps({
        "contract": contract,
        "riskFactors": []
    }).encode("utf-8")

    req = Request(
        f"{ACTUS_URL}/events",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def transaction_to_actus_contract(txn_data: Dict[str, Any]) -> Dict[str, Any]:
    """Convert Mark's transaction edge data to ACTUS contract format."""
    notional2 = txn_data['notional_principal'] * txn_data.get('futures_price', 1.25)
    return {
        "contractType": "FXOUT",
        "contractID": txn_data['contract_id'],
        "contractRole": txn_data.get('contract_role', 'RPA'),
        "currency": txn_data.get('currency', 'GBP'),
        "currency2": txn_data.get('currency_2', 'USD'),
        "notionalPrincipal": txn_data['notional_principal'],
        "notionalPrincipal2": notional2,
        "statusDate": txn_data.get('status_date', '2026-01-05') + 'T00:00:00',
        "contractDealDate": txn_data.get('contract_deal_date', '2026-01-05') + 'T00:00:00',
        "maturityDate": txn_data.get('termination_date', '2026-01-07') + 'T00:00:00',
    }


def compute_close_out_netting(
    defaulting_party_lei: str,
    affected_txns: List[Dict[str, Any]],
    actus_results: Dict[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    """
    Compute IFEMA §5.1(b) close-out netting for affected transactions.

    For each currency, sum receivables and payables from the non-defaulting
    party's perspective, then net into a single settlement amount.
    """
    # Aggregate by currency
    receivable_by_ccy = {}  # amounts the non-defaulting party would receive
    payable_by_ccy = {}     # amounts the non-defaulting party would pay

    for txn in affected_txns:
        txn_id = txn['contract_id']
        events = actus_results.get(txn_id, [])
        lei = txn.get('legal_entity_id', '')

        for event in events:
            ccy = event['currency']
            payoff = event['payoff']

            # The ACTUS payoff is from the contract role's perspective.
            # If the legal_entity_id is the defaulting party, then
            # positive payoff = defaulting party receives = NDP payable
            # negative payoff = defaulting party pays = NDP receivable
            if lei == defaulting_party_lei:
                # This contract is from defaulting party's perspective
                if payoff > 0:
                    payable_by_ccy[ccy] = payable_by_ccy.get(ccy, 0) + payoff
                else:
                    receivable_by_ccy[ccy] = receivable_by_ccy.get(ccy, 0) + abs(payoff)
            else:
                # This contract is from non-defaulting party's perspective
                if payoff > 0:
                    receivable_by_ccy[ccy] = receivable_by_ccy.get(ccy, 0) + payoff
                else:
                    payable_by_ccy[ccy] = payable_by_ccy.get(ccy, 0) + abs(payoff)

    # Net per currency (§5.1(b)(iii))
    netting = {}
    for ccy in set(list(receivable_by_ccy.keys()) + list(payable_by_ccy.keys())):
        recv = receivable_by_ccy.get(ccy, 0)
        pay = payable_by_ccy.get(ccy, 0)
        net = recv - pay
        netting[ccy] = {
            "receivable": recv,
            "payable": pay,
            "net": net,
            "direction": "NDP receives" if net > 0 else "NDP pays" if net < 0 else "zero",
        }

    return netting


def run_full_pipeline():
    """Run the full L4 + ACTUS pipeline on Mark's network."""
    import fxnet

    print("=" * 70)
    print("ACTUS-L4 Bridge: Full Stress Test Pipeline")
    print("=" * 70)
    print()

    # --- Step 1: Generate network ---
    print("Step 1: Generating interbank FX network")
    print("-" * 70)
    mast = fxnet.gen_master_agreements(fxnet.CFG)
    mast = fxnet.augment_fibo(mast)
    mast = fxnet.augment_l4(mast)
    tran = fxnet.gen_transaction_network(fxnet.CFG, mast)
    tran = fxnet.augment_actus(mast, tran)
    print(f"  {mast.number_of_nodes()} banks, {mast.number_of_edges()} master agreements, {tran.number_of_edges()} transactions")
    print()

    # --- Step 2: Simulate default ---
    print("Step 2: Simulating default event")
    print("-" * 70)
    # Pick Société Générale (New York Branch) as the defaulting party
    target_lei = '254900J6B390XMPVLV82'
    (tid, lei, amt) = fxnet.random_default_by_lei(mast, tran, lei=target_lei)
    print(f"  Defaulting party: {target_lei} (Société Générale NY)")
    print(f"  Defaulting transaction: {tid}")
    print(f"  Default amount: ${amt:,.0f}")
    print()

    # --- Step 3: L4 cross-default detection ---
    print("Step 3: L4 cross-default detection (IFEMA §5(x))")
    print("-" * 70)

    # Build L4 API inputs from Mark's graph data
    masts_list = fxnet.get_masts_by_lei(mast, leiA=target_lei)
    agreements = []
    for m in masts_list:
        m_data = mast.get_edge_data(m[0], m[1])
        agreements.append({
            "agreementId": m_data['uid'],
            "partyA": mast.nodes[m[0]]["lei"],
            "partyB": mast.nodes[m[1]]["lei"],
            "threshold": int(m_data['ifema_sched']['part08_defaultthreshold']['threshold_A']),
        })

    mast_uids = [a['agreementId'] for a in agreements]
    transactions_l4 = []
    for u, v, k, d in tran.edges(data=True, keys=True):
        if d['mast_id'] in mast_uids:
            transactions_l4.append({
                "transactionId": d['contract_id'],
                "agreementId": d['mast_id'],
                "amount": d['notional_principal'],
            })

    dflt = {"transactionId": tid, "defaultingParty": lei, "amount": amt}

    cross_defaulted_ids = fcd.find_cross_defaults(agreements, transactions_l4, dflt)
    print(f"  Agreements checked: {len(agreements)}")
    print(f"  Transactions checked: {len(transactions_l4)}")
    print(f"  Cross-defaulted transactions: {len(cross_defaulted_ids)}")
    for txn_id in cross_defaulted_ids:
        print(f"    {txn_id}")
    print()

    # --- Step 4: ACTUS cash flow computation ---
    print("Step 4: ACTUS cash flow computation for affected transactions")
    print("-" * 70)

    # Collect the full transaction data for cross-defaulted transactions
    affected_txns = []
    for u, v, k, d in tran.edges(data=True, keys=True):
        if d['contract_id'] in cross_defaulted_ids:
            affected_txns.append(d)

    actus_results = {}
    for txn in affected_txns:
        contract = transaction_to_actus_contract(txn)
        try:
            events = call_actus_events(contract)
            actus_results[txn['contract_id']] = events
            for ev in events:
                print(f"  {txn['contract_id'][:40]:<40}  "
                      f"{ev['type']:>3}  {ev['currency']:>3}  "
                      f"payoff: {ev['payoff']:>14,.2f}")
        except (URLError, OSError) as e:
            print(f"  {txn['contract_id']}: ACTUS error ({e})")
            actus_results[txn['contract_id']] = []

    print()

    # --- Step 5: Close-out netting (IFEMA §5.1(b)) ---
    print("Step 5: Close-out netting (IFEMA §5.1(b))")
    print("-" * 70)

    netting = compute_close_out_netting(target_lei, affected_txns, actus_results)

    for ccy, amounts in sorted(netting.items()):
        print(f"  {ccy}:")
        print(f"    NDP receivable:  {amounts['receivable']:>14,.2f}")
        print(f"    NDP payable:     {amounts['payable']:>14,.2f}")
        print(f"    Net:             {amounts['net']:>14,.2f}  ({amounts['direction']})")

    print()
    print("=" * 70)
    print("Pipeline complete.")
    print()
    print("Components used:")
    print("  NetworkX  → interbank FX network generation (fxnet.py)")
    print("  L4        → cross-default detection, IFEMA §5(x)")
    print(f"             via {fcd.JL4_SERVICE_URL}")
    print(f"  ACTUS     → cash flow computation (FXOUT events)")
    print(f"             via {ACTUS_URL}")
    print("  Python    → close-out netting, IFEMA §5.1(b)")
    print("=" * 70)


if __name__ == "__main__":
    run_full_pipeline()
