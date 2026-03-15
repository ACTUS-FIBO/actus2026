#!/usr/bin/env python3
"""
find_cross_defaults.py — Python wrapper for the L4 cross-default detection engine.

This module implements the API that Mark proposed:

    find_cross_defaults(masts_json, tran_json, dflt_json)

It calls the L4 IFEMA cross-default logic (find-cross-defaults.l4) deployed as
a jl4-service function, providing a Python-native interface to formal legal
reasoning encoded in L4.

The L4 function implements IFEMA §5(x) cross-default detection:
  - Given a default event on one transaction
  - Find all master agreements where the defaulting party is a counterparty
  - Check if the default amount exceeds each agreement's threshold
  - Return all transaction IDs under cross-defaulted agreements

Usage:
    from find_cross_defaults import find_cross_defaults

    result = find_cross_defaults(
        masts_json=[
            {"agreementId": "MA-1", "partyA": "BankA", "partyB": "BankB", "threshold": 100000},
            {"agreementId": "MA-2", "partyA": "BankA", "partyB": "BankC", "threshold": 50000},
        ],
        tran_json=[
            {"transactionId": "TX-1", "agreementId": "MA-1", "amount": 500000},
            {"transactionId": "TX-3", "agreementId": "MA-2", "amount": 400000},
        ],
        dflt_json={"transactionId": "TX-1", "defaultingParty": "BankA", "amount": 75000}
    )
    # result == ["TX-3"]
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List
from urllib.request import Request, urlopen
from urllib.error import URLError


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# jl4-service endpoint — set JL4_SERVICE_URL to override
JL4_SERVICE_URL = os.environ.get(
    "JL4_SERVICE_URL", "https://dev.jl4.legalese.com/service"
)

# Deployment ID on the jl4-service
JL4_DEPLOYMENT_ID = os.environ.get("JL4_DEPLOYMENT_ID", "ifema-cross-defaults")

# Function name (must match the @export name in the L4 file)
JL4_FUNCTION_NAME = "findCrossDefaults"

# Fallback: path to L4 file and jl4-cli for local batch mode
L4_FILE = Path(__file__).parent.parent.parent / "ifema" / "find-cross-defaults.l4"
JL4_CLI = os.environ.get("JL4_CLI", "jl4-cli")


# ---------------------------------------------------------------------------
# Primary: jl4-service REST API
# ---------------------------------------------------------------------------

def _call_service(
    masts_json: List[Dict[str, Any]],
    tran_json: List[Dict[str, Any]],
    dflt_json: Dict[str, Any],
) -> List[str]:
    """Call the deployed L4 function via jl4-service REST API."""
    url = (
        f"{JL4_SERVICE_URL}/deployments/{JL4_DEPLOYMENT_ID}"
        f"/functions/{JL4_FUNCTION_NAME}/evaluation"
    )
    payload = json.dumps({
        "fnArguments": {
            "input": {
                "agreements": masts_json,
                "transactions": tran_json,
                "dflt": dflt_json,
            }
        }
    }).encode("utf-8")

    req = Request(url, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())

    # jl4-service returns: {"tag": "SimpleResponse", "contents": {"fnResult": {"value": [...]}}}
    # On error it may return: {"tag": "ErrorResponse", "contents": ...}
    if result.get("tag") == "ErrorResponse":
        raise RuntimeError(f"L4 service error: {json.dumps(result.get('contents', result))}")
    try:
        return result["contents"]["fnResult"]["value"]
    except (KeyError, TypeError) as e:
        raise RuntimeError(
            f"Unexpected service response format: {e}\n"
            f"Response: {json.dumps(result, indent=2)[:500]}"
        )


# ---------------------------------------------------------------------------
# Fallback: jl4-cli batch mode (local)
# ---------------------------------------------------------------------------

def _call_cli(
    masts_json: List[Dict[str, Any]],
    tran_json: List[Dict[str, Any]],
    dflt_json: Dict[str, Any],
) -> List[str]:
    """Call the L4 function via jl4-cli --batch (local fallback)."""
    batch_input = json.dumps([{
        "input": {
            "agreements": masts_json,
            "transactions": tran_json,
            "dflt": dflt_json,
        }
    }])

    result = subprocess.run(
        [JL4_CLI, str(L4_FILE), "--batch", "-", "--format", "json"],
        input=batch_input,
        capture_output=True,
        text=True,
        timeout=30,
    )

    if result.returncode != 0 and not result.stdout:
        raise RuntimeError(f"jl4-cli failed (exit {result.returncode}):\n{result.stderr}")

    output = json.loads(result.stdout)
    if not output or output[0]["status"] != "success":
        diagnostics = output[0].get("diagnostics", []) if output else []
        raise RuntimeError("L4 evaluation failed:\n" + "\n".join(str(d) for d in diagnostics))

    # Extract string values from the Haskell Show output (batch mode doesn't yet return clean JSON)
    output_str = str(output[0]["output"])
    return re.findall(r'ValString "([^"]+)"', output_str)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def find_cross_defaults(
    masts_json: List[Dict[str, Any]],
    tran_json: List[Dict[str, Any]],
    dflt_json: Dict[str, Any],
) -> List[str]:
    """
    Find transaction IDs implicated by cross-defaults under IFEMA §5(x).

    Calls the L4 cross-default engine via jl4-service REST API. Falls back
    to local jl4-cli batch mode if the service is unreachable.

    Args:
        masts_json: List of master agreement dicts, each with:
            - agreementId: str
            - partyA: str (LEI or bank identifier)
            - partyB: str (LEI or bank identifier)
            - threshold: float (Threshold Amount from IFEMA Schedule Part VIII)

        tran_json: List of transaction dicts, each with:
            - transactionId: str
            - agreementId: str (ID of governing master agreement)
            - amount: float (notional amount)

        dflt_json: Default event dict with:
            - transactionId: str (which transaction defaulted)
            - defaultingParty: str (LEI or bank identifier)
            - amount: float (amount in default)

    Returns:
        List of transaction IDs (strings) implicated by cross-defaults.
    """
    try:
        return _call_service(masts_json, tran_json, dflt_json)
    except (URLError, OSError, RuntimeError) as e:
        print(f"jl4-service unavailable ({e}), falling back to jl4-cli", file=sys.stderr)
        try:
            return _call_cli(masts_json, tran_json, dflt_json)
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Both jl4-service and jl4-cli unavailable. "
                f"Service error: {e}\n"
                f"jl4-cli not found at '{JL4_CLI}'. "
                f"Set JL4_CLI env var or install jl4-cli."
            )


def find_cross_defaults_from_networkx(mast_graph, tran_graph, default_node, default_txn_key):
    """
    Convenience wrapper that extracts data from Mark's NetworkX graphs.

    Args:
        mast_graph: NetworkX Graph of master agreements (from fxnet.gen_master_agreements)
        tran_graph: NetworkX MultiDiGraph of transactions (from fxnet.gen_transaction_network)
        default_node: The node ID of the defaulting bank
        default_txn_key: Tuple (u, v, key) identifying the defaulting transaction

    Returns:
        List of transaction IDs implicated by cross-defaults.
    """
    masts = []
    for u, v, data in mast_graph.edges(data=True):
        masts.append({
            "agreementId": f"MA-{u}-{v}",
            "partyA": str(u),
            "partyB": str(v),
            "threshold": data.get("threshold", 0),
        })

    trans = []
    for u, v, key, data in tran_graph.edges(data=True, keys=True):
        trans.append({
            "transactionId": f"TX-{u}-{v}-{key}",
            "agreementId": f"MA-{min(u,v)}-{max(u,v)}",
            "amount": data.get("amt", 0),
        })

    du, dv, dk = default_txn_key
    default_amt = tran_graph[du][dv][dk].get("amt", 0)
    dflt = {
        "transactionId": f"TX-{du}-{dv}-{dk}",
        "defaultingParty": str(default_node),
        "amount": default_amt,
    }

    return find_cross_defaults(masts, trans, dflt)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        masts = [
            {"agreementId": "MA-1", "partyA": "BankA", "partyB": "BankB", "threshold": 100000},
            {"agreementId": "MA-2", "partyA": "BankA", "partyB": "BankC", "threshold": 50000},
            {"agreementId": "MA-3", "partyA": "BankB", "partyB": "BankC", "threshold": 200000},
        ]
        trans = [
            {"transactionId": "TX-1", "agreementId": "MA-1", "amount": 500000},
            {"transactionId": "TX-2", "agreementId": "MA-1", "amount": 300000},
            {"transactionId": "TX-3", "agreementId": "MA-2", "amount": 400000},
            {"transactionId": "TX-4", "agreementId": "MA-2", "amount": 200000},
            {"transactionId": "TX-5", "agreementId": "MA-3", "amount": 600000},
        ]

        print("=== Scenario 1: BankA defaults, amount 75,000 ===")
        print("MA-1 threshold 100,000 → NOT triggered (75K < 100K)")
        print("MA-2 threshold  50,000 → TRIGGERED (75K >= 50K)")
        print("MA-3: BankA not a party → not involved")
        dflt = {"transactionId": "TX-1", "defaultingParty": "BankA", "amount": 75000}
        result = find_cross_defaults(masts, trans, dflt)
        print(f"Cross-defaulted transactions: {result}")
        print()

        print("=== Scenario 2: BankA defaults, amount 150,000 ===")
        print("MA-1 threshold 100,000 → TRIGGERED (150K >= 100K)")
        print("MA-2 threshold  50,000 → TRIGGERED (150K >= 50K)")
        dflt_high = {"transactionId": "TX-1", "defaultingParty": "BankA", "amount": 150000}
        result_high = find_cross_defaults(masts, trans, dflt_high)
        print(f"Cross-defaulted transactions: {result_high}")

    elif len(sys.argv) > 1:
        input_file = sys.argv[1]
        if input_file == "-":
            data = json.load(sys.stdin)
        else:
            with open(input_file) as f:
                data = json.load(f)
        result = find_cross_defaults(
            data["agreements"], data["transactions"], data["dflt"]
        )
        print(json.dumps(result))
    else:
        print("Usage:")
        print("  python find_cross_defaults.py --demo")
        print("  python find_cross_defaults.py input.json")
        print("  echo '{...}' | python find_cross_defaults.py -")
        print()
        print("Environment variables:")
        print(f"  JL4_SERVICE_URL     = {JL4_SERVICE_URL}")
        print(f"  JL4_DEPLOYMENT_ID   = {JL4_DEPLOYMENT_ID}")
        print(f"  JL4_CLI             = {JL4_CLI} (fallback)")
