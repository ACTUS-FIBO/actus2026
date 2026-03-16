#!/usr/bin/env python3
"""
cherry_picking_demo.py — Demonstrates how IFEMA §5.1(a) defeats cherry-picking.

Cherry-picking: a defaulting party selectively performs on profitable contracts
while walking away from unprofitable ones. IFEMA's "all but not less than all"
close-out netting provision prevents this by allowing the non-defaulting party
to close out ALL outstanding obligations and net them into a single amount.

This script sets up a realistic 4-contract scenario between two banks, shows
what the defaulting party would prefer (cherry-picking), and then shows what
IFEMA actually enforces (full close-out netting via §5.1(a)).

References:
  - IFEMA §5.1(a): "all but not less than all"
  - IFEMA §5.1(b)(iii): aggregation into single liquidated amount
  - close-out-netting.l4: L4 formalization of the netting API
"""

import argparse
import json
import os
import sys
from urllib.request import Request, urlopen
from urllib.error import URLError

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

JL4_SERVICE_URL = os.environ.get(
    "JL4_SERVICE_URL", "https://dev.jl4.legalese.com/service"
)
JL4_NETTING_URL = (
    f"{JL4_SERVICE_URL}/deployments/ifema-close-out-netting"
    f"/functions/computeCloseOutNetting/evaluation"
)

# LEIs from fxnet.py banks_shortlist
BANK_X_LEI = "G5GSEF7VJP5I7OUK5573"   # Barclays Bank Plc (defaulting party)
BANK_X_NAME = "Barclays Bank Plc"
BANK_A_LEI = "BFXS5XCH7N0Y05NIXW11"   # ABN AMRO Bank NV (non-defaulting party)
BANK_A_NAME = "ABN AMRO Bank NV"

# ---------------------------------------------------------------------------
# Contract definitions
# ---------------------------------------------------------------------------

def build_contracts():
    """
    Build the 4 FX contracts between Bank_X (DP) and Bank_A (NDP).

    Each contract has:
      - pair: currency pair description
      - direction: what Bank_X does (buys or sells the base currency)
      - notional: base currency notional amount
      - contract_rate: agreed FX rate
      - market_rate: current market rate at time of default
      - contract_usd: USD amount at contract rate
      - market_usd: USD amount at market rate
      - payoff_dp: signed payoff from DP perspective (+ = DP receives, - = DP pays)
      - favorable_for_dp: whether DP would prefer to keep this contract
    """
    contracts = []

    # Contract #1: GBP/USD — Bank_X sells GBP 3M @ 1.25, market now 1.30
    # Bank_X delivers GBP 3M, receives USD 3.75M (at contract rate)
    # Market value of GBP 3M = USD 3.9M, so Bank_X is selling cheap
    # Loss for DP: 3.75M - 3.9M = -0.15M
    contracts.append({
        "id": "FX-001",
        "pair": "GBP/USD",
        "direction": "Bank_X sells GBP",
        "notional": "GBP 3,000,000",
        "contract_rate": 1.25,
        "market_rate": 1.30,
        "contract_usd": 3_750_000,
        "market_usd": 3_900_000,
        "payoff_dp": -150_000,  # DP loses 150K (sold GBP too cheap)
        "favorable_for_dp": False,
    })

    # Contract #2: EUR/USD — Bank_X buys EUR 2M @ 1.10, market now 1.05
    # Bank_X pays USD 2.2M, receives EUR 2M
    # Market value of EUR 2M = USD 2.1M, so Bank_X bought cheap
    # Gain for DP: 2.2M - 2.1M = +0.1M (locked in a better rate)
    contracts.append({
        "id": "FX-002",
        "pair": "EUR/USD",
        "direction": "Bank_X buys EUR",
        "notional": "EUR 2,000,000",
        "contract_rate": 1.10,
        "market_rate": 1.05,
        "contract_usd": 2_200_000,
        "market_usd": 2_100_000,
        "payoff_dp": 100_000,  # DP gains 100K (bought EUR cheap)
        "favorable_for_dp": True,
    })

    # Contract #3: JPY/USD — Bank_X sells JPY 500M @ 0.0067, market now 0.0071
    # Bank_X delivers JPY 500M, receives USD 3.35M
    # Market value of JPY 500M = USD 3.55M, so Bank_X is selling cheap
    # Loss for DP: 3.35M - 3.55M = -0.2M
    contracts.append({
        "id": "FX-003",
        "pair": "JPY/USD",
        "direction": "Bank_X sells JPY",
        "notional": "JPY 500,000,000",
        "contract_rate": 0.0067,
        "market_rate": 0.0071,
        "contract_usd": 3_350_000,
        "market_usd": 3_550_000,
        "payoff_dp": -200_000,  # DP loses 200K (sold JPY too cheap)
        "favorable_for_dp": False,
    })

    # Contract #4: CHF/USD — Bank_X buys CHF 1M @ 1.08, market now 1.02
    # Bank_X pays USD 1.08M, receives CHF 1M
    # Market value of CHF 1M = USD 1.02M, so Bank_X bought cheap
    # Gain for DP: 1.08M - 1.02M = +0.06M
    contracts.append({
        "id": "FX-004",
        "pair": "CHF/USD",
        "direction": "Bank_X buys CHF",
        "notional": "CHF 1,000,000",
        "contract_rate": 1.08,
        "market_rate": 1.02,
        "contract_usd": 1_080_000,
        "market_usd": 1_020_000,
        "payoff_dp": 60_000,  # DP gains 60K (bought CHF cheap)
        "favorable_for_dp": True,
    })

    return contracts


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def fmt_usd(amount):
    """Format a number as USD with sign."""
    if amount >= 0:
        return f"+${amount:>12,.0f}"
    else:
        return f"-${abs(amount):>12,.0f}"


def print_header(title):
    print()
    print("=" * 74)
    print(f"  {title}")
    print("=" * 74)


def print_subheader(title):
    print()
    print(f"  {title}")
    print("-" * 74)


# ---------------------------------------------------------------------------
# Cherry-pick analysis
# ---------------------------------------------------------------------------

def show_scenario(contracts):
    """Print the contract portfolio."""
    print_header("SCENARIO: 4 FX Contracts between Bank_X and Bank_A")
    print()
    print(f"  Defaulting Party (DP):      {BANK_X_NAME} ({BANK_X_LEI})")
    print(f"  Non-Defaulting Party (NDP):  {BANK_A_NAME} ({BANK_A_LEI})")
    print()

    hdr = f"  {'ID':<8} {'Pair':<10} {'Direction':<22} {'Contract Rate':>14} {'Market Rate':>12} {'DP P&L (USD)':>14} {'DP View':>12}"
    print(hdr)
    print("  " + "-" * len(hdr.strip()))

    for c in contracts:
        tag = "Favorable" if c["favorable_for_dp"] else "Unfavorable"
        print(f"  {c['id']:<8} {c['pair']:<10} {c['direction']:<22} "
              f"{c['contract_rate']:>14.4f} {c['market_rate']:>12.4f} "
              f"{fmt_usd(c['payoff_dp']):>14} {tag:>12}")

    total = sum(c["payoff_dp"] for c in contracts)
    print()
    print(f"  Net portfolio P&L for DP (mark-to-market): {fmt_usd(total)}")


def show_cherry_pick(contracts):
    """Show what the DP would prefer: keep favorable, walk away from unfavorable."""
    print_header("CHERRY-PICK STRATEGY (what Bank_X would prefer)")
    print()
    print("  Bank_X defaults, then selectively performs on profitable contracts:")
    print()

    cherry_gain = 0
    cherry_avoided = 0

    for c in contracts:
        if c["favorable_for_dp"]:
            print(f"    {c['id']} ({c['pair']}): PERFORM  -> Bank_X collects {fmt_usd(c['payoff_dp'])}")
            cherry_gain += c["payoff_dp"]
        else:
            print(f"    {c['id']} ({c['pair']}): DEFAULT  -> Bank_X avoids   {fmt_usd(c['payoff_dp'])}")
            cherry_avoided += abs(c["payoff_dp"])

    print()
    print(f"  Cherry-pick result for DP:")
    print(f"    Gains collected:   {fmt_usd(cherry_gain)}")
    print(f"    Losses avoided:    ${cherry_avoided:>12,.0f}")
    print(f"    Net DP benefit:    {fmt_usd(cherry_gain + cherry_avoided)}")
    print()
    print(f"  The NDP (Bank_A) absorbs the losses that Bank_X walked away from.")

    return cherry_gain, cherry_avoided


# ---------------------------------------------------------------------------
# L4 netting call
# ---------------------------------------------------------------------------

def build_payoffs_for_l4(contracts):
    """
    Convert contract payoffs to L4 PayoffEvent format.

    Each contract's mark-to-market P&L becomes a single USD payoff event
    from the defaulting party's perspective.
    """
    payoffs = []
    for c in contracts:
        payoffs.append({
            "contractId": c["id"],
            "currency": "USD",
            "payoff": c["payoff_dp"],
            "isFromDefaultingPerspective": True,
        })
    return payoffs


def call_l4_netting(payoffs):
    """Call the live L4 computeCloseOutNetting endpoint."""
    currencies = list({p["currency"] for p in payoffs})

    payload = json.dumps({
        "fnArguments": {
            "input": {
                "defaultingPartyId": BANK_X_LEI,
                "currencies": currencies,
                "payoffs": payoffs,
            }
        }
    }).encode("utf-8")

    req = Request(JL4_NETTING_URL, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())

    if result.get("tag") == "ErrorResponse":
        raise RuntimeError(f"L4 netting error: {json.dumps(result.get('contents', result))}")

    try:
        return result["contents"]["fnResult"]["value"]
    except (KeyError, TypeError) as e:
        raise RuntimeError(f"Unexpected response format: {e}\n{json.dumps(result, indent=2)[:500]}")


def compute_netting_local(payoffs):
    """
    Local fallback: compute close-out netting with simple arithmetic.

    Same logic as L4 endpoint and actus_l4_bridge._compute_close_out_netting_local:
    - From DP perspective: positive payoff = DP receives = NDP payable
    - From DP perspective: negative payoff = DP pays = NDP receivable
    """
    receivable_by_ccy = {}
    payable_by_ccy = {}

    for p in payoffs:
        ccy = p["currency"]
        amount = p["payoff"]
        is_dp = p["isFromDefaultingPerspective"]

        if is_dp:
            if amount > 0:
                # DP receives -> NDP pays
                payable_by_ccy[ccy] = payable_by_ccy.get(ccy, 0) + amount
            else:
                # DP pays -> NDP receives
                receivable_by_ccy[ccy] = receivable_by_ccy.get(ccy, 0) + abs(amount)
        else:
            if amount > 0:
                receivable_by_ccy[ccy] = receivable_by_ccy.get(ccy, 0) + amount
            else:
                payable_by_ccy[ccy] = payable_by_ccy.get(ccy, 0) + abs(amount)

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


def show_ifema_response(contracts):
    """
    Show the IFEMA §5.1(a) response: close out ALL contracts, net everything.
    Calls the live L4 endpoint; falls back to local computation if unreachable.
    """
    print_header('IFEMA §5.1(a) RESPONSE: "all but not less than all"')
    print()
    print("  Bank_A (NDP) invokes IFEMA §5.1(a) close-out netting.")
    print("  ALL contracts are terminated and netted — no cherry-picking allowed.")
    print()

    payoffs = build_payoffs_for_l4(contracts)
    source = "L4 endpoint"

    try:
        l4_result = call_l4_netting(payoffs)
        netting = {}
        for item in l4_result:
            cn = item.get("CurrencyNetting", item)
            ccy = cn["currency"]
            netting[ccy] = {
                "receivable": cn["receivable"],
                "payable": cn["payable"],
                "net": cn["net"],
                "direction": "NDP receives" if cn["net"] > 0 else "NDP pays" if cn["net"] < 0 else "zero",
            }
        print(f"  [Computed via live L4 service at {JL4_NETTING_URL}]")
    except (URLError, OSError, RuntimeError) as e:
        print(f"  [L4 endpoint unreachable ({type(e).__name__}), using local fallback]")
        netting = compute_netting_local(payoffs)
        source = "local fallback"

    print()
    print("  Close-out netting breakdown (NDP perspective):")
    print()

    for ccy, amounts in sorted(netting.items()):
        print(f"    {ccy}:")
        print(f"      NDP receivable (DP owes):  ${amounts['receivable']:>12,.0f}")
        print(f"      NDP payable (DP owed):     ${amounts['payable']:>12,.0f}")
        print(f"      Net:                       {fmt_usd(amounts['net']):>14}  ({amounts['direction']})")

    return netting, source


def show_comparison(contracts, cherry_gain, cherry_avoided, netting):
    """Print a side-by-side comparison of cherry-pick vs IFEMA netting."""
    print_header("COMPARISON: Cherry-Picking vs IFEMA Close-Out Netting")
    print()

    # Under cherry-picking, DP nets: gains collected, losses avoided
    cherry_dp_result = cherry_gain + cherry_avoided
    # Under IFEMA netting, the net amount is from NDP perspective
    # DP result is the negative of NDP's net
    net_usd = netting.get("USD", {})
    ifema_ndp_net = net_usd.get("net", 0)
    ifema_dp_result = -ifema_ndp_net  # DP's view is opposite of NDP's

    portfolio_total = sum(c["payoff_dp"] for c in contracts)

    hdr = f"  {'Metric':<42} {'Cherry-Pick':>14} {'IFEMA Netting':>14}"
    print(hdr)
    print("  " + "-" * len(hdr.strip()))

    # Per-contract breakdown
    for c in contracts:
        tag_cp = "perform" if c["favorable_for_dp"] else "walk away"
        tag_if = "closed out"
        cp_val = c["payoff_dp"] if c["favorable_for_dp"] else 0
        if_val = c["payoff_dp"]
        print(f"  {c['id']} ({c['pair']}) P&L for DP{'':<15} "
              f"{fmt_usd(cp_val):>14} {fmt_usd(if_val):>14}   ({tag_cp} / {tag_if})")

    print("  " + "-" * len(hdr.strip()))
    print(f"  {'Net result for DP':<42} {fmt_usd(cherry_dp_result):>14} {fmt_usd(ifema_dp_result):>14}")
    print(f"  {'Net result for NDP':<42} {fmt_usd(-cherry_dp_result):>14} {fmt_usd(ifema_ndp_net):>14}")
    print()
    defeat_amount = cherry_dp_result - ifema_dp_result
    print(f"  Cherry-picking defeated by: {fmt_usd(defeat_amount)}")
    print(f"  (DP is ${abs(defeat_amount):,.0f} worse off under IFEMA than under cherry-picking)")
    print()
    print('  IFEMA §5.1(a) ensures the NDP can close out ALL transactions,')
    print('  preventing the DP from selectively performing only on favorable ones.')
    print('  The "all but not less than all" principle converts what would be')
    print(f'  a ${cherry_dp_result:,.0f} gain for the DP into a ${abs(ifema_dp_result):,.0f} loss.')


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Demonstrate how IFEMA §5.1(a) defeats cherry-picking in FX master agreements.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 cherry_picking_demo.py
  python3 cherry_picking_demo.py --local-only
  JL4_SERVICE_URL=http://localhost:8080/service python3 cherry_picking_demo.py
        """,
    )
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Skip the L4 endpoint call and use local computation only",
    )
    args = parser.parse_args()

    contracts = build_contracts()

    # Act 1: Show the scenario
    show_scenario(contracts)

    # Act 2: Show cherry-pick strategy
    cherry_gain, cherry_avoided = show_cherry_pick(contracts)

    # Act 3: Show IFEMA response
    if args.local_only:
        # Force local fallback
        print_header('IFEMA §5.1(a) RESPONSE: "all but not less than all"')
        print()
        print("  Bank_A (NDP) invokes IFEMA §5.1(a) close-out netting.")
        print("  ALL contracts are terminated and netted — no cherry-picking allowed.")
        print()
        payoffs = build_payoffs_for_l4(contracts)
        netting = compute_netting_local(payoffs)
        print("  [Computed locally (--local-only flag)]")
        print()
        print("  Close-out netting breakdown (NDP perspective):")
        print()
        for ccy, amounts in sorted(netting.items()):
            print(f"    {ccy}:")
            print(f"      NDP receivable (DP owes):  ${amounts['receivable']:>12,.0f}")
            print(f"      NDP payable (DP owed):     ${amounts['payable']:>12,.0f}")
            print(f"      Net:                       {fmt_usd(amounts['net']):>14}  ({amounts['direction']})")
        source = "local"
    else:
        netting, source = show_ifema_response(contracts)

    # Act 4: Comparison
    show_comparison(contracts, cherry_gain, cherry_avoided, netting)

    print()
    print(f"  [Netting computed via: {source}]")
    print()


if __name__ == "__main__":
    main()
