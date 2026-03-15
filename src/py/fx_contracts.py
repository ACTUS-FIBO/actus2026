#!/usr/bin/env python3

import json
import uuid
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


def make_fibo_entity(entityname, regjur, lei) -> Dict[str, Any]:
    return {
        "legalName": entityname,
        "isIncorporatedIn": regjur,
        "lei": lei,
    }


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



def make_l4_terms(l4_cfg) -> Dict[str, Any]:
    """
    Constructs a strutured Python dictionary for IFEMA schedule terms, from an unstructured dict

    Dictionary keys are organized by schedule parts:

        "part00_schedule":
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

    Returns:
        A dictionary.
    """
    return {
        "part00_schedule":
             {
              "mastsgmt_date": l4_cfg["mastsgmt_date"],
              "party_A": l4_cfg["party_A"],
              "party_B": l4_cfg["party_B"],
             },
         "part01_scope":
             {
              "spec_trans": l4_cfg["spec_trans"],
             },
         "part02_offices":
             {
              "desg_offc_A": l4_cfg["desg_offc_A"],
              "desg_offc_B": l4_cfg["desg_offc_B"],
             },
         "part03_notices":
             {
              "address_A": l4_cfg["address_A"],
              "phone_A": l4_cfg["phone_A"],
              "telex_A": l4_cfg["telex_A"],
              "fax_A": l4_cfg["fax_A"],
              "poc_A": l4_cfg["poc_A"],
              "address_B": l4_cfg["address_B"],
              "phone_B": l4_cfg["phone_B"],
              "telex_B": l4_cfg["telex_B"],
              "fax_B": l4_cfg["fax_B"],
              "poc_B": l4_cfg["poc_B"],
             },
         "part04_payment":
             {
             "curr01":
                {
                  "isocode": l4_cfg["isocode01"],
                  "bank_A": l4_cfg["bank_A_01"],
                  "offc_A": l4_cfg["offc_A_01"],
                  "acct_A": l4_cfg["acct_A_01"],
                  "ref_A": l4_cfg["ref_A_01"],
                  "use_std_instr_A": l4_cfg["use_std_instr_A_01"],
                  "bank_B": l4_cfg["bank_B_01"],
                  "offc_B": l4_cfg["offc_B_01"],
                  "acct_B": l4_cfg["acct_B_01"],
                  "ref_B": l4_cfg["ref_B_01"],
                  "use_std_instr_B": l4_cfg["use_std_instr_B_01"],
                },
             "curr02":
                {
                  "isocode": l4_cfg["isocode02"],
                  "bank_A": l4_cfg["bank_A_02"],
                  "offc_A": l4_cfg["offc_A_02"],
                  "acct_A": l4_cfg["acct_A_02"],
                  "ref_A": l4_cfg["ref_A_02"],
                  "use_std_instr_A": l4_cfg["use_std_instr_A_02"],
                  "bank_B": l4_cfg["bank_B_02"],
                  "offc_B": l4_cfg["offc_B_02"],
                  "acct_B": l4_cfg["acct_B_02"],
                  "ref_B": l4_cfg["ref_B_02"],
                  "use_std_instr_B": l4_cfg["use_std_instr_B_02"],
                },
             },
         "part05_netting":
             {
              "settlement_offc_A": l4_cfg["settlement_offc_A"],
              "novation_offc_A": l4_cfg["novation_offc_A"],
              "matchedpair_offc_A": l4_cfg["matchedpair_offc_A"],
              "settlement_offc_B": l4_cfg["settlement_offc_B"],
              "novation_offc_B": l4_cfg["novation_offc_B"],
              "matchedpair_offc_B": l4_cfg["matchedpair_offc_B"],
             },
         "part06_cashsettle":
             {
              "cashsettle_applies": l4_cfg["cashsettle_applies"],
             },
         "part07_basecurr":
             {
              "basecurr_A": l4_cfg["basecurr_A"],
              "basecurr_B": l4_cfg["basecurr_B"],
             },
         "part08_defaultthreshold":
             {
              "threshold_A": l4_cfg["threshold_A"],
              "threshold_B": l4_cfg["threshold_B"],
             },
         "part09_addldefaults":
             {
              "garnishment": l4_cfg["garnishment"],
              "suspension": l4_cfg["suspension"],
              "disqualification": l4_cfg["disqualification"],
             },
         "part10_autoterm":
             {
              "autoterm_A": l4_cfg["autoterm_A"],
              "autoterm_B": l4_cfg["autoterm_B"],
             },
         "part11_adeqassure":
             {
              "adeqassure_applies": l4_cfg["adeqassure_applies"],
             },
         "part12_govlaw":
             {
              "govlaw": l4_cfg["govlaw"],
             },
         "part13_jurisdiction":
             {
              "jurisdiction": l4_cfg["jurisdiction"],
             },
         "part14_serviceprocess":
             {
              "applicable": l4_cfg["agent_applicable"],
              "agent_A": l4_cfg["agent_A"],
              "agent_B": l4_cfg["agent_B"],
             },
         "part15_regreqts":
             {
              "fdicia_applies": l4_cfg["fdicia_applies"],
              "fdicia_broker_A": l4_cfg["fdicia_broker_A"],
              "fdicia_depinst_A": l4_cfg["fdicia_depinst_A"],
              "fdicia_fcm_A": l4_cfg["fdicia_fcm_A"],
              "fdicia_regee_A": l4_cfg["fdicia_regee_A"],
              "fdicia_broker_B": l4_cfg["fdicia_broker_B"],
              "fdicia_depinst_B": l4_cfg["fdicia_depinst_B"],
              "fdicia_fcm_B": l4_cfg["fdicia_fcm_B"],
              "fdicia_regee_B": l4_cfg["fdicia_regee_B"],
              "erisa_applies": l4_cfg["erisa_applies"],
              "cftceligible_applies": l4_cfg["cftceligible_applies"],
             },
         "part16_addlcovenants":
             {
              "covenant01": l4_cfg["covenant01"],
              "covenant02": l4_cfg["covenant02"],
              "covenant03": l4_cfg["covenant03"],
             },
    }

def make_l4_cfg(cfg_override={}):
    """
    Constructs an Python dictionary containing scheduled IFEMA master agreement terms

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
    cfg = dict()

    cfg["mastsgmt_date"] = cfg_override["mastsgmt_date"] if "mastsgmt_date" in cfg_override else "2024-03-01T00:00:00Z"
    cfg["party_A"] = cfg_override["party_A"] if "party_A" in cfg_override else "Bank of Meng"
    cfg["party_B"] = cfg_override["party_B"] if "party_B" in cfg_override else "Bank of Mark"
    cfg["spec_trans"] = cfg_override["spec_trans"] if "spec_trans" in cfg_override else "ALL"
    cfg["desg_offc_A"] = cfg_override["desg_offc_A"] if "desg_offc_A" in cfg_override else "Meng's Designated Office"
    cfg["desg_offc_B"] = cfg_override["desg_offc_B"] if "desg_offc_B" in cfg_override else "Mark's Designated Office"
    cfg["address_A"] = cfg_override["address_A"] if "address_A" in cfg_override else "Bank of Meng, ATTN: FX notices, 123 Main St, Singapore"
    cfg["phone_A"] = cfg_override["phone_A"] if "phone_A" in cfg_override else "6512346789"
    cfg["telex_A"] = cfg_override["telex_A"] if "telex_A" in cfg_override else "12345 MENG SG"
    cfg["fax_A"] = cfg_override["fax_A"] if "fax_A" in cfg_override else "6567891234"
    cfg["poc_A"] = cfg_override["poc_A"] if "poc_A" in cfg_override else "Meng Wong"
    cfg["address_B"] = cfg_override["address_B"] if "address_B" in cfg_override else "Bank of Mark, ATTN: FX notices, 123 Pine St, New York, NY, 10001, USA"
    cfg["phone_B"] = cfg_override["phone_B"] if "phone_B" in cfg_override else "12125551212"
    cfg["telex_B"] = cfg_override["telex_B"] if "telex_B" in cfg_override else "23456 MARK US"
    cfg["fax_B"] = cfg_override["fax_B"] if "fax_B" in cfg_override else "12125552222"
    cfg["poc_B"] = cfg_override["poc_B"] if "poc_B" in cfg_override else "Mark Flood"
    cfg["isocode01"] = cfg_override["isocode01"] if "isocode01" in cfg_override else "USD"
    cfg["bank_A_01"] = cfg_override["bank_A_01"] if "bank_A_01" in cfg_override else "Bank of USA"
    cfg["offc_A_01"] = cfg_override["offc_A_01"] if "offc_A_01" in cfg_override else "New York"
    cfg["acct_A_01"] = cfg_override["acct_A_01"] if "acct_A_01" in cfg_override else "123444789000"
    cfg["ref_A_01"] = cfg_override["ref_A_01"] if "ref_A_01" in cfg_override else "FX transaction under IFEMA master agreement "
    cfg["use_std_instr_A_01"] = cfg_override["use_std_instr_A_01"] if "use_std_instr_A_01" in cfg_override else False
    cfg["bank_B_01"] = cfg_override["bank_B_01"] if "bank_B_01" in cfg_override else "USA Bank"
    cfg["offc_B_01"] = cfg_override["offc_B_01"] if "offc_B_01" in cfg_override else "Los Angeles"
    cfg["acct_B_01"] = cfg_override["acct_B_01"] if "acct_B_01" in cfg_override else "987222432777"
    cfg["ref_B_01"] = cfg_override["ref_B_01"] if "ref_B_01" in cfg_override else "FX transaction under IFEMA master agreement "
    cfg["use_std_instr_B_01"] = cfg_override["use_std_instr_B_01"] if "use_std_instr_B_01" in cfg_override else False
    cfg["isocode02"] = cfg_override["isocode02"] if "isocode02" in cfg_override else "EUR"
    cfg["bank_A_02"] = cfg_override["bank_A_02"] if "bank_A_02" in cfg_override else "EuroBank"
    cfg["offc_A_02"] = cfg_override["offc_A_02"] if "offc_A_02" in cfg_override else "Frankfurt am Main"
    cfg["acct_A_02"] = cfg_override["acct_A_02"] if "acct_A_02" in cfg_override else "876111567444"
    cfg["ref_A_02"] = cfg_override["ref_A_02"] if "ref_A_02" in cfg_override else "FX transaction under IFEMA master agreement "
    cfg["use_std_instr_A_02"] = cfg_override["use_std_instr_A_02"] if "use_std_instr_A_02" in cfg_override else False
    cfg["bank_B_02"] = cfg_override["bank_B_02"] if "bank_B_02" in cfg_override else "Banque EURO"
    cfg["offc_B_02"] = cfg_override["offc_B_02"] if "offc_B_02" in cfg_override else "Paris"
    cfg["acct_B_02"] = cfg_override["acct_B_02"] if "acct_B_02" in cfg_override else "888654111567"
    cfg["ref_B_02"] = cfg_override["ref_B_02"] if "ref_B_02" in cfg_override else "FX transaction under IFEMA master agreement "
    cfg["use_std_instr_B_02"] = cfg_override["use_std_instr_B_02"] if "use_std_instr_B_02" in cfg_override else False
    cfg["settlement_offc_A"] = cfg_override["settlement_offc_A"] if "settlement_offc_A" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["novation_offc_A"] = cfg_override["novation_offc_A"] if "novation_offc_A" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["matchedpair_offc_A"] = cfg_override["matchedpair_offc_A"] if "matchedpair_offc_A" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["settlement_offc_B"] = cfg_override["settlement_offc_B"] if "settlement_offc_B" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["novation_offc_B"] = cfg_override["novation_offc_B"] if "novation_offc_B" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["matchedpair_offc_B"] = cfg_override["matchedpair_offc_B"] if "matchedpair_offc_B" in cfg_override else "SAME AS DESIGNATED OFFICE"
    cfg["cashsettle_applies"] = cfg_override["cashsettle_applies"] if "cashsettle_applies" in cfg_override else False
    cfg["basecurr_A"] = cfg_override["basecurr_A"] if "basecurr_A" in cfg_override else "USD"
    cfg["basecurr_B"] = cfg_override["basecurr_B"] if "basecurr_B" in cfg_override else "USD"
    cfg["threshold_A"] = cfg_override["threshold_A"] if "threshold_A" in cfg_override else "10000"
    cfg["threshold_B"] = cfg_override["threshold_B"] if "threshold_B" in cfg_override else "10000"
    cfg["garnishment"] = cfg_override["garnishment"] if "garnishment" in cfg_override else False
    cfg["suspension"] = cfg_override["suspension"] if "suspension" in cfg_override else False
    cfg["disqualification"] = cfg_override["disqualification"] if "disqualification" in cfg_override else False
    cfg["autoterm_A"] = cfg_override["autoterm_A"] if "autoterm_A" in cfg_override else True
    cfg["autoterm_B"] = cfg_override["autoterm_B"] if "autoterm_B" in cfg_override else True
    cfg["adeqassure_applies"] = cfg_override["adeqassure_applies"] if "adeqassure_applies" in cfg_override else True
    cfg["govlaw"] = cfg_override["govlaw"] if "govlaw" in cfg_override else "New York"
    cfg["jurisdiction"] = cfg_override["jurisdiction"] if "jurisdiction" in cfg_override else "New York"
    cfg["agent_applicable"] = cfg_override["agent_applicable"] if "agent_applicable" in cfg_override else False
    cfg["agent_A"] = cfg_override["agent_A"] if "agent_A" in cfg_override else ""
    cfg["agent_B"] = cfg_override["agent_B"] if "agent_B" in cfg_override else ""
    cfg["fdicia_applies"] = cfg_override["fdicia_applies"] if "fdicia_applies" in cfg_override else True
    cfg["fdicia_broker_A"] = cfg_override["fdicia_broker_A"] if "fdicia_broker_A" in cfg_override else False
    cfg["fdicia_depinst_A"] = cfg_override["fdicia_depinst_A"] if "fdicia_depinst_A" in cfg_override else True
    cfg["fdicia_fcm_A"] = cfg_override["fdicia_fcm_A"] if "fdicia_fcm_A" in cfg_override else False
    cfg["fdicia_regee_A"] = cfg_override["fdicia_regee_A"] if "fdicia_regee_A" in cfg_override else False
    cfg["fdicia_broker_B"] = cfg_override["fdicia_broker_B"] if "fdicia_broker_B" in cfg_override else False
    cfg["fdicia_depinst_B"] = cfg_override["fdicia_depinst_B"] if "fdicia_depinst_B" in cfg_override else True
    cfg["fdicia_fcm_B"] = cfg_override["fdicia_fcm_B"] if "fdicia_fcm_B" in cfg_override else False
    cfg["fdicia_regee_B"] = cfg_override["fdicia_regee_B"] if "fdicia_regee_B" in cfg_override else False
    cfg["erisa_applies"] = cfg_override["erisa_applies"] if "erisa_applies" in cfg_override else False
    cfg["cftceligible_applies"] = cfg_override["cftceligible_applies"] if "cftceligible_applies" in cfg_override else False
    cfg["covenant01"] = cfg_override["covenant01"] if "covenant01" in cfg_override else ""
    cfg["covenant02"] = cfg_override["covenant02"] if "covenant02" in cfg_override else ""
    cfg["covenant03"] = cfg_override["covenant03"] if "covenant03" in cfg_override else ""

    return cfg


# Example ACTUS
my_contract = make_actus_terms(
    contract_id="FX_USD_EUR_FWD_001",
    status_date="2024-01-01T00:00:00",
    termination_date="2024-06-01T00:00:00",
    notional_principal=1000000.0,
    futures_price=0.92,
    contract_deal_date="2024-01-01T00:00:00"
)
# print(json.dumps(my_contract, indent=4))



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
# print(json_data)


#
# # Example L4:
# my_contract = make_l4_terms(
#     mastsgmt_date="2024-03-01T00:00:00Z",
#     party_A="Bank of Meng",
#     party_B="Bank of Mark",
#     spec_trans="ALL",
#     desg_offc_A="Meng's Designated Office",
#     desg_offc_B="Mark's Designated Office",
#     address_A="Bank of Meng, ATTN: FX notices, 123 Main St, Singapore",
#     phone_A="6512346789",
#     telex_A="12345 MENG SG",
#     fax_A="6567891234",
#     poc_A="Meng Wong",
#     address_B="Bank of Mark, ATTN: FX notices, 123 Pine St, New York, NY, 10001, USA",
#     phone_B="12125551212",
#     telex_B="23456 MARK US",
#     fax_B="12125552222",
#     poc_B="Mark Flood",
#     isocode01="USD",
#     bank_A_01="Bank of USA",
#     offc_A_01="New York",
#     acct_A_01="123444789000",
#     ref_A_01="FX transaction under IFEMA master agreement ",
#     use_std_instr_A_01=False,
#     bank_B_01="USA Bank",
#     offc_B_01="Los Angeles",
#     acct_B_01="987222432777",
#     ref_B_01="FX transaction under IFEMA master agreement ",
#     use_std_instr_B_01=False,
#     isocode02="EUR",
#     bank_A_02="EuroBank",
#     offc_A_02="Frankfurt am Main",
#     acct_A_02="876111567444",
#     ref_A_02="FX transaction under IFEMA master agreement ",
#     use_std_instr_A_02=False,
#     bank_B_02="Banque EURO",
#     offc_B_02="Paris",
#     acct_B_02="888654111567",
#     ref_B_02="FX transaction under IFEMA master agreement ",
#     use_std_instr_B_02=False,
#     settlement_offc_A="SAME AS DESIGNATED OFFICE",
#     novation_offc_A="SAME AS DESIGNATED OFFICE",
#     matchedpair_offc_A="SAME AS DESIGNATED OFFICE",
#     settlement_offc_B="SAME AS DESIGNATED OFFICE",
#     novation_offc_B="SAME AS DESIGNATED OFFICE",
#     matchedpair_offc_B="SAME AS DESIGNATED OFFICE",
#     cashsettle_applies=False,
#     basecurr_A="USD",
#     basecurr_B="USD",
#     threshold_A="10000",
#     threshold_B="10000",
#     garnishment=False,
#     suspension=False,
#     disqualification=False,
#     autoterm_A=True,
#     autoterm_B=True,
#     adeqassure_applies=True,
#     govlaw="New York",
#     jurisdiction="New York",
#     agent_applicable=False,
#     agent_A="",
#     agent_B="",
#     fdicia_applies=True,
#     fdicia_broker_A=False,
#     fdicia_depinst_A=True,
#     fdicia_fcm_A=False,
#     fdicia_regee_A=False,
#     fdicia_broker_B=False,
#     fdicia_depinst_B=True,
#     fdicia_fcm_B=False,
#     fdicia_regee_B=False,
#     erisa_applies=False,
#     cftceligible_applies=False,
#     covenant01="",
#     covenant02="",
#     covenant03="",
# )
my_contract = make_l4_terms(make_l4_cfg())

# Convert to JSON string
json_data = json.dumps(my_contract, indent=2)
# print(json_data)

