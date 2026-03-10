#!/usr/bin/env python3

import json
from typing import Dict, List, Union, Any


def make_actus_terms(
    contract_id: str,
    status_date: str,
    termination_date: str,
    notional_principal: float,
    futures_price: float,
    contract_deal_date: str,
    legal_entity_id: str = "LEI-123",
    contract_role: str = "RPA",
    currency: str = "USD",
    currency_2: str = "EUR",
    calendar: str = "NC",
    bdc: str = "SCF"
) -> Dict[str, Any]:
    """
    Creates a flat dictionary representation of an ACTUS FXOUT contract.

    Args:
        contract_id: Unique identifier for the contract.
        status_date: ISO 8601 string for the current status date.
        termination_date: ISO 8601 string for the maturity/termination.
        notional_principal: The primary principal amount.
        futures_price: The agreed exchange rate for the forward.
        contract_deal_date: ISO 8601 string for the date the deal was made.
        legal_entity_id: The identifier for the reporting entity.
        contract_role: The role of the counterparty (e.g., 'RPA').
        currency: The base currency code.
        currency_2: The quote currency code.
        calendar: Holiday calendar setting (default 'NC').
        bdc: Business Day Convention (default 'SCF').

    Returns:
        A dictionary containing the flattened ACTUS field mappings.
    """
    rv = {
        "contractId": contract_id,
        "contractType": "FXOUT",
        "statusDate": status_date,
        "contractRole": contract_role,
        "legalEntityId": legal_entity_id,
        "currency": currency,
        "currency2": currency_2,
        "notionalPrincipal": notional_principal,
        "futuresPrice": futures_price,
        "terminationDate": termination_date,
        "calendar": calendar,
        "businessDayConvention": bdc,
        "contractDealDate": contract_deal_date
    }
    return rv



def make_fibo_terms(
    uuid: str,
    contract_id: str,
    status_date: str,
    maturity_date: str,
    notional_1: float,
    currency_1: str = "ISO4217:EUR",
    notional_2: float = 0.0,
    currency_2: str = "ISO4217:USD",
    contract_role: str = "actus:RPA",
    calendar: str = "NC",
    bdc: str = "SCF"
) -> Dict[str, Any]:
    """
    Constructs an ACTUS-compliant Python dictionary for an FXOUT contract.

    Args:
        uuid: Unique identifier for the contract instance (e.g., 'fxout-001').
        contract_id: The specific ACTUS contract ID string.
        status_date: ISO 8601 string for the contract status date.
        maturity_date: ISO 8601 string for the settlement/maturity date.
        notional_1: The principal amount for the first currency.
        currency_1: The ISO currency code for principal 1.
        notional_2: The principal amount for the second currency.
        currency_2: The ISO currency code for principal 2.
        contract_role: The ACTUS role (e.g., 'actus:RPA' or 'actus:RPL').
        calendar: The holiday calendar code (e.g., 'NC' for No Calendar).
        bdc: Business Day Convention (e.g., 'SCF' for Shift Convention Following).

    Returns:
        A dictionary structured to match the ACTUS JSON-LD format.
    """
    return {
        "@context": [
            "https://spec.edmcouncil.org",
            {
                "actus": "https://www.actusfrf.org",
                "fibo-fnd-acc-cur": "https://spec.edmcouncil.org",
                "fibo-der-sfp-fx": "https://spec.edmcouncil.org"
            }
        ],
        "@id": f"urn:uuid:{uuid}",
        "@type": ["fibo-der-sfp-fx:ForeignExchangeForward", "actus:FXOUT"],
        "actus:contractID": contract_id,
        "actus:contractRole": contract_role,
        "actus:statusDate": status_date,
        "actus:maturityDate": maturity_date,
        "actus:currency": currency_1,
        "actus:notionalPrincipal": notional_1,
        "actus:currency2": currency_2,
        "actus:notionalPrincipal2": notional_2,
        "actus:calendar": calendar,
        "actus:businessDayConvention": bdc
    }



def make_l4_terms(
              mastsgmt_date,
              party_A,
              party_B,
              spec_trans,
              desg_offc_A,
              desg_offc_B,
              address_A,
              phone_A,
              telex_A,
              fax_A,
              poc_A,
              address_B,
              phone_B,
              telex_B,
              fax_B,
              poc_B,
              isocode01,
              bank_A_01,
              offc_A_01,
              acct_A_01,
              ref_A_01,
              use_std_instr_A_01,
              bank_B_01,
              offc_B_01,
              acct_B_01,
              ref_B_01,
              use_std_instr_B_01,
              isocode02,
              bank_A_02,
              offc_A_02,
              acct_A_02,
              ref_A_02,
              use_std_instr_A_02,
              bank_B_02,
              offc_B_02,
              acct_B_02,
              ref_B_02,
              use_std_instr_B_02,
              settlement_offc_A,
              novation_offc_A,
              matchedpair_offc_A,
              settlement_offc_B,
              novation_offc_B,
              matchedpair_offc_B,
              cashsettle_applies,
              basecurr_A,
              basecurr_B,
              threshold_A,
              threshold_B,
              garnishment,
              suspension,
              disqualification,
              autoterm_A,
              autoterm_B,
              adeqassure_applies,
              govlaw,
              jurisdiction,
              agent_applicable,
              agent_A,
              agent_B,
              fdicia_applies,
              fdicia_broker_A,
              fdicia_depinst_A,
              fdicia_fcm_A,
              fdicia_regee_A,
              fdicia_broker_B,
              fdicia_depinst_B,
              fdicia_fcm_B,
              fdicia_regee_B,
              erisa_applies,
              cftceligible_applies,
              covenant01,
              covenant02,
              covenant03,
) -> Dict[str, Any]:
    """
    Constructs a Python dictionary for IFEMA schedule terms.

    Returns:
        A dictionary.
    """
    return {"part00_schedule":
             {
              "mastsgmt_date": mastsgmt_date,
              "party_A": party_A,
              "party_B": party_B,
             },
         "part01_scope":
             {
              "spec_trans": spec_trans,
             },
         "part02_offices":
             {
              "desg_offc_A": desg_offc_A,
              "desg_offc_B": desg_offc_B,
             },
         "part03_notices":
             {
              "address_A": address_A,
              "phone_A": phone_A,
              "telex_A": telex_A,
              "fax_A": fax_A,
              "poc_A": poc_A,
              "address_B": address_B,
              "phone_B": phone_B,
              "telex_B": telex_B,
              "fax_B": fax_B,
              "poc_B": poc_B,
             },
         "part04_payment":
             {
             "curr01":
                {
                  "isocode":isocode01,
                  "bank_A": bank_A_01,
                  "offc_A": offc_A_01,
                  "acct_A": acct_A_01,
                  "ref_A": ref_A_01,
                  "use_std_instr_A": use_std_instr_A_01,
                  "bank_B": bank_B_01,
                  "offc_B": offc_B_01,
                  "acct_B": acct_B_01,
                  "ref_B": ref_B_01,
                  "use_std_instr_B": use_std_instr_B_01,
                },
             "curr02":
                {
                  "isocode":isocode02,
                  "bank_A": bank_A_02,
                  "offc_A": offc_A_02,
                  "acct_A": acct_A_02,
                  "ref_A": ref_A_02,
                  "use_std_instr_A": use_std_instr_A_02,
                  "bank_B": bank_B_02,
                  "offc_B": offc_B_02,
                  "acct_B": acct_B_02,
                  "ref_B": ref_B_02,
                  "use_std_instr_B": use_std_instr_B_02,
                },
             },
         "part05_netting":
             {
              "settlement_offc_A": settlement_offc_A,
              "novation_offc_A": novation_offc_A,
              "matchedpair_offc_A": matchedpair_offc_A,
              "settlement_offc_B": settlement_offc_B,
              "novation_offc_B": novation_offc_B,
              "matchedpair_offc_B": matchedpair_offc_B,
             },
         "part06_cashsettle":
             {
              "cashsettle_applies": cashsettle_applies,
             },
         "part07_basecurr":
             {
              "basecurr_A": basecurr_A,
              "basecurr_B": basecurr_B,
             },
         "part08_defaultthreshold":
             {
              "threshold_A": threshold_A,
              "threshold_B": threshold_B,
             },
         "part09_addldefaults":
             {
              "garnishment": garnishment,
              "suspension": suspension,
              "disqualification": disqualification,
             },
         "part10_autoterm":
             {
              "autoterm_A": autoterm_A,
              "autoterm_B": autoterm_B,
             },
         "part11_adeqassure":
             {
              "adeqassure_applies": adeqassure_applies,
             },
         "part12_govlaw":
             {
              "govlaw": govlaw,
             },
         "part13_jurisdiction":
             {
              "jurisdiction": jurisdiction,
             },
         "part14_serviceprocess":
             {
              "applicable": agent_applicable,
              "agent_A": agent_A,
              "agent_B": agent_B,
             },
         "part15_regreqts":
             {
              "fdicia_applies": fdicia_applies,
              "fdicia_broker_A": fdicia_broker_A,
              "fdicia_depinst_A": fdicia_depinst_A,
              "fdicia_fcm_A": fdicia_fcm_A,
              "fdicia_regee_A": fdicia_regee_A,
              "fdicia_broker_B": fdicia_broker_B,
              "fdicia_depinst_B": fdicia_depinst_B,
              "fdicia_fcm_B": fdicia_fcm_B,
              "fdicia_regee_B": fdicia_regee_B,
              "erisa_applies": erisa_applies,
              "cftceligible_applies": cftceligible_applies,
             },
         "part16_addlcovenants":
             {
              "covenant01": covenant01,
              "covenant02": covenant02,
              "covenant03": covenant03,
             },
    }



# Example ACTUS
my_contract = make_actus_terms(
    contract_id="FX_USD_EUR_FWD_001",
    status_date="2024-01-01T00:00:00",
    termination_date="2024-06-01T00:00:00",
    notional_principal=1000000.0,
    futures_price=0.92,
    contract_deal_date="2024-01-01T00:00:00"
)
print(json.dumps(my_contract, indent=4))



# Example FIBO:
my_contract = make_fibo_terms(
    uuid="fxout-example-001",
    contract_id="FX-OUTRIGHT-2024-X",
    status_date="2024-03-01T00:00:00Z",
    maturity_date="2024-09-01T00:00:00Z",
    notional_1=1000000.0,
    notional_2=1085000.0
)
# Convert to JSON string
json_data = json.dumps(my_contract, indent=2)
print(json_data)



# Example L4:
my_contract = make_l4_terms(
    mastsgmt_date="2024-03-01T00:00:00Z",
    party_A="Bank of Meng",
    party_B="Bank of Mark",
    spec_trans="ALL",
    desg_offc_A="Meng's Designated Office",
    desg_offc_B="Mark's Designated Office",
    address_A="Bank of Meng, ATTN: FX notices, 123 Main St, Singapore",
    phone_A="6512346789",
    telex_A="12345 MENG SG",
    fax_A="6567891234",
    poc_A="Meng Wong",
    address_B="Bank of Mark, ATTN: FX notices, 123 Pine St, New York, NY, 10001, USA",
    phone_B="12125551212",
    telex_B="23456 MARK US",
    fax_B="12125552222",
    poc_B="Mark Flood",
    isocode01="USD",
    bank_A_01="Bank of USA",
    offc_A_01="New York",
    acct_A_01="123444789000",
    ref_A_01="FX transaction under IFEMA master agreement ",
    use_std_instr_A_01=False,
    bank_B_01="USA Bank",
    offc_B_01="Los Angeles",
    acct_B_01="987222432777",
    ref_B_01="FX transaction under IFEMA master agreement ",
    use_std_instr_B_01=False,
    isocode02="EUR",
    bank_A_02="EuroBank",
    offc_A_02="Frankfurt am Main",
    acct_A_02="876111567444",
    ref_A_02="FX transaction under IFEMA master agreement ",
    use_std_instr_A_02=False,
    bank_B_02="Banque EURO",
    offc_B_02="Paris",
    acct_B_02="888654111567",
    ref_B_02="FX transaction under IFEMA master agreement ",
    use_std_instr_B_02=False,
    settlement_offc_A="SAME AS DESIGNATED OFFICE",
    novation_offc_A="SAME AS DESIGNATED OFFICE",
    matchedpair_offc_A="SAME AS DESIGNATED OFFICE",
    settlement_offc_B="SAME AS DESIGNATED OFFICE",
    novation_offc_B="SAME AS DESIGNATED OFFICE",
    matchedpair_offc_B="SAME AS DESIGNATED OFFICE",
    cashsettle_applies=False,
    basecurr_A="USD",
    basecurr_B="USD",
    threshold_A="10000",
    threshold_B="10000",
    garnishment=False,
    suspension=False,
    disqualification=False,
    autoterm_A=True,
    autoterm_B=True,
    adeqassure_applies=True,
    govlaw="New York",
    jurisdiction="New York",
    agent_applicable=False,
    agent_A="",
    agent_B="",
    fdicia_applies=True,
    fdicia_broker_A=False,
    fdicia_depinst_A=True,
    fdicia_fcm_A=False,
    fdicia_regee_A=False,
    fdicia_broker_B=False,
    fdicia_depinst_B=True,
    fdicia_fcm_B=False,
    fdicia_regee_B=False,
    erisa_applies=False,
    cftceligible_applies=False,
    covenant01="",
    covenant02="",
    covenant03="",
)
# Convert to JSON string
json_data = json.dumps(my_contract, indent=2)
print(json_data)

