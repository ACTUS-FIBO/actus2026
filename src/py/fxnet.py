#!/usr/bin/env python3

import random as rd
import pandas as pd
import networkx as nx
import numpy as np
import math
import statistics as stat
import matplotlib.pyplot as plt
import _pickle as pik
import datetime
import logging
import uuid

import fx_contracts as fxc


CFG = dict()
CFG['rand_seed'] = 1111       # Set to an int value for repeatable results
CFG['barabalb_n'] = 15
CFG['barabalb_m'] = 2
CFG['mstagmt_peri_n'] = 5
CFG['mstagmt_peri_antipref'] = 2
CFG['deal_size_mu'] = 1.0
CFG['deal_size_sg'] = 1.0
CFG['trade_count'] = 80
CFG['trade_corefrac'] = 3
CFG['mastmerge_min_cc'] = 1
CFG['mastmerge_min_cp'] = 1
CFG['mastmerge_min_pp'] = 1
if CFG['rand_seed'] is not None:
    rd.seed(CFG['rand_seed'])
    np.random.seed(CFG['rand_seed'])


banks_shortlist = [
    {'LEI':'BFXS5XCH7N0Y05NIXW11', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'ABN AMRO Bank NV'},
    {'LEI':'EQYXK86SF381Q21S3020', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Bank of America Europe'},
    {'LEI':'G5GSEF7VJP5I7OUK5573', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Barclays Bank Plc'},
    {'LEI':'851WYGNLUQLFZBSYGB56', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Commerzbank AG'},
    {'LEI':'3TK20IVIUJ8J3ZU0QE75', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'ING Bank NV'},
    {'LEI':'K6Q0W1PS1L1O4IQL9C32', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'JP Morgan Securities'},
    {'LEI':'4PQUHN3JPF8RN41MR208', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Morgan Stanley & Co. International plc'},
    {'LEI':'RR3QWICWWIPCS8A4S074', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'NatWest Markets Plc '},
    {'LEI':'213800O66553ESU7RD35', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Société Générale'},
    {'LEI':'RILFO74KP1CM8P6PCT96', 'REGCTRY':'GB', 'VENUE':'London', 'NAME':'Standard Chartered Bank'},
    {'LEI':'5493005S38E4X4D03387', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'ABN AMRO Securities USA LLC'},
    {'LEI':'549300L55S215L3U5J23', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Bank of America, N.A.'},
    {'LEI':'549300QVEGJN81E8T563', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'BNP Paribas (New York Branch)'},
    {'LEI':'7LTWFZYICNSX8D621K86', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Deutsche Bank AG (New York Branch)'},
    {'LEI':'5493007174XW52X19E37', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Goldman Sachs & Co. LLC'},
    {'LEI':'7H6GLXDRUGQFU57RNE97', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'JPMorgan Chase Bank, N.A. (New York)'},
    {'LEI':'9R7GPTSO7KV3UQJZQ078', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Morgan Stanley & Co. LLC'},
    {'LEI':'RR3QWICWWIPCS8A4S074', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'NatWest Markets Plc '},
    {'LEI':'254900J6B390XMPVLV82', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Société Générale (New York Branch)'},
    {'LEI':'549300V9N8G6C69J5T06', 'REGCTRY':'US', 'VENUE':'New York', 'NAME':'Standard Chartered Securities North America LLC'},
]


def get_masts_by_lei(mast, leiA, leiB=None):
    masts = None
    if leiB is None:
        masts = [(u, v) for u, v in mast.edges() if mast.nodes[u]['lei']==leiA or mast.nodes[v]['lei']==leiA]
    else:
        masts = [(u, v) for u, v in mast.edges() if
                 (mast.nodes[u]['lei']==leiA and mast.nodes[v]['lei']==leiB) or
                 (mast.nodes[u]['lei']==leiB and mast.nodes[v]['lei']==leiA)]
    return masts


def random_default_by_lei(mast, tran, lei):
    masts_list = get_masts_by_lei(mast,leiA=lei)
    mast_uids = [mast.get_edge_data(m0,m1)['uid'] for (m0,m1) in masts_list]
    trans_list = [(u, v, k) for u, v, k, d in tran.edges(data=True, keys=True) if d['mast_id'] in mast_uids]
    (u, v, k) = rd.choice(trans_list)
    dflt_data = tran.get_edge_data(u, v, k)
    dflt_max = dflt_data['notionalPrincipal']
    dflt_amt = min(dflt_max, round(rd.randint(1000, 100000), -3))
    return (dflt_data['contractID'], lei, dflt_amt)

def gen_master_agreements(CFG, pfx=''):

    # Use Barabasi-Albert to create the core
    core_n = CFG['barabalb_n']
    core_m = CFG['barabalb_m']
    core = nx.barabasi_albert_graph(core_n, core_m)
    nx.set_node_attributes(core, True, name='iscore')
    corenodes = core.nodes()
    coreedges = [e for e in core.edges()]

    # Start the periphery as a separate graph, ensuring node labels don't overlap
    minid = core_n * 10
    peri_ids = range(minid, minid + CFG['mstagmt_peri_n'])
    peri = nx.Graph()
    peri.add_nodes_from(peri_ids)
    nx.set_node_attributes(peri, False, name='iscore')
    peri_wts = [1 for n in peri_ids]
    perinodes = peri.nodes()
    periedges = list()

    # Put core and peri together, and connect with edges
    mast = nx.compose(core, peri)
    mast.graph['prefix']=pfx
    while nx.number_connected_components(mast) > 1:
        p = rd.choices(peri_ids, weights=peri_wts)[0]
        c = rd.choices([n for n in corenodes])[0]
        w = peri_wts[p-minid]
        mast.add_edge(p, c)
        periedges.append((p,c))
        # Adjust weights anti-preferentially
        peri_wts[p-minid] = 1/(CFG['mstagmt_peri_antipref']+(1/w))

    # If pfx given, copy each node name to its idx attribute, then relabel w/pfx
    if len(pfx) > 0 and not(pfx.isalpha()):
        raise ValueError(f"Invalid pfx value (must be alpha): {pfx}")
    if len(pfx) > 0:
        idxmap = {n:n for n in core.nodes()}
        nx.set_node_attributes(core, idxmap, 'idx')
        nodemap = {n:pfx+str(n) for n in core.nodes()}
        nx.relabel_nodes(core, nodemap, copy=False)

    return mast


def augment_fibo(mast):
    "Augments a network of master agreement (mast) by adding node attributes for FIBO"
    if len(mast.nodes()) > len(banks_shortlist):
        raise ValueError("Network of master agreements (mast) has more nodes than the list of banks (banks_shortlist)")
    rd.shuffle(banks_shortlist)
    idx = 0
    for a,d in mast.nodes(data=True):
        d['lei'] = banks_shortlist[idx]["LEI"]
        d['name'] = banks_shortlist[idx]["NAME"]
        d['regctry'] = banks_shortlist[idx]["REGCTRY"]
        d['venue'] = banks_shortlist[idx]["VENUE"]
        idx = idx + 1
    return mast


def augment_l4(mast):
    "Augments a network of master agreement (mast) by adding edge attributes for L4"
    for a,b,d in mast.edges(data=True):
        l4_cfg_override = {
            "party_A":mast.nodes[a]["name"],
            "party_B":mast.nodes[b]["name"],
            "isocode02":"GBP",
            "isocode01":"USD",
            "desg_offc_A":mast.nodes[a]["venue"],
            "desg_offc_B":mast.nodes[b]["venue"],
            }
        l4_cfg = fxc.make_l4_cfg(l4_cfg_override)
        mast[a][b]['ifema_sched'] = fxc.make_l4_terms(l4_cfg)
        mast[a][b]['uid'] = f"mast:uuid:{uuid.uuid1()}"
    return mast


def augment_actus(mast, tran):
    "Augments a network (MultiDiGraph) of transactions (tran) by adding edge attributes for ACTUS"
    "Edges have the convention: src_node (a) delivers Base currency (GBP) to tgt_node (b)"

    # These are some constants, valid for all transactions
    spot_rate = 1.25000
    leads = [2,30,60,90]
    rates = [1.000,1.010,1.020,1.030]
    deal_date_str = "2026-01-05"
    deal_date = datetime.datetime.strptime(deal_date_str, "%Y-%m-%d")

    new_spot_legs = nx.MultiDiGraph()

    for a, b, k in tran.edges(keys=True):

        # Removing the existing edge weight (amt), to be replaced by notional_principal below
        del tran[a][b][k]['amt']

        # Concoct some transaction-specific details
        idx = rd.choice([0,1,2,3])
        lead_date = leads[idx]
        lead_rate = rates[idx] * spot_rate
        term_date = deal_date + datetime.timedelta(days=lead_date)
        term_date_str = term_date.strftime("%Y-%m-%d")
        # if mast.nodes[a]["lei"] == '254900J6B390XMPVLV82' or mast.nodes[b]["lei"] == '254900J6B390XMPVLV82':
        #     print(f"DATES: {deal_date_str=}, {lead_date=}, {term_date_str=}")
        notional = rd.choice([1000000, 2000000, 3000000, 4000000, 5000000])
        cal = "USNY" if mast.nodes[a]["regctry"]=="US" else "GBLO"
        uid = uuid.uuid1()

        # Add the basic ACTUS attributes to the tran edge
        # tran[a][b][k]['mast_id'] = mast[a][b]['uid']               # ID of the master agreement governing this transaction
        # tran[a][b][k]['contract_deal_date'] = deal_date_str        # Date when parties legally agreed to the deal
        # tran[a][b][k]['status_date'] = deal_date_str               # As-of date for valuation or state calculations (typically between status and termination dates, inclusive)
        # tran[a][b][k]['termination_date'] = term_date_str          # Final settlement/maturity date
        # tran[a][b][k]['notional_principal'] = notional             # Amount of first currency (currency) to deliver
        # tran[a][b][k]['futures_price'] = lead_rate                 # Agreed-upon exchange rate
        # tran[a][b][k]['legal_entity_id'] = mast.nodes[a]["lei"]    # Entity reporting the transaction
        # tran[a][b][k]['contract_role'] = "RPA"                     # Is reporting bank buyer (RPA=real per asset) or seller (RPL=real per liability) of the "Base" currency
        # tran[a][b][k]['currency'] = "GBP"                          # The "Base" currency (round-amount notional)
        # tran[a][b][k]['currency_2'] = "USD"                        # The "Quote" currency (derived amount)
        # tran[a][b][k]['calendar'] = cal                            # Financial calendar (NC, TARGET, USNY, GBLO, CHZH, etc.)
        # tran[a][b][k]['bdc'] = "SCF"                               # Business day convention: Following (F), Preceding (P), Modified Following (MF), Modified Preceding (MP), or "Shift-Calc" (SC) versions of these to adjust interest accruals too (SCF, SCP, SCMF, SCMP)
        tran[a][b][k]['mast_id'] = mast[a][b]['uid']
        tran[a][b][k]['contractType'] = "FXOUT"
        tran[a][b][k]['statusDate'] = deal_date_str
        tran[a][b][k]['contractRole'] = "RPA"
        tran[a][b][k]['creatorID'] = mast.nodes[a]["lei"]
        tran[a][b][k]['legalEntityId'] = mast.nodes[a]["lei"]
        tran[a][b][k]['counterpartyID'] = mast.nodes[b]["lei"]
        tran[a][b][k]['currency'] = "GBP"
        tran[a][b][k]['currency2'] = "USD"
        tran[a][b][k]['notionalPrincipal'] = notional
        tran[a][b][k]['notionalPrincipal2'] = notional * lead_rate
        tran[a][b][k]['maturityDate'] = term_date_str
        tran[a][b][k]['calendar'] = cal
        tran[a][b][k]['businessDayConvention'] = "SCF"
        tran[a][b][k]['contractDealDate'] = deal_date_str


        if (idx > 0):
            # If this is a forward transaction (idx>0), then we will create an offsetting spot trade to turn it into a FX swap
            term_date = deal_date + datetime.timedelta(days=leads[0])
            term_date_str = term_date.strftime("%Y-%m-%d")
            # if mast.nodes[a]["lei"] == '254900J6B390XMPVLV82' or mast.nodes[b]["lei"] == '254900J6B390XMPVLV82':
            #     print(f"DATEx: {deal_date_str=}, {lead_date=}, {leads[0]=}, {term_date_str=}")
            lead_rate = rates[0] * spot_rate
            cal = "USNY" if mast.nodes[b]["regctry"]=="US" else "GBLO"
            k0 = new_spot_legs.add_edge(b,a)

            # new_spot_legs[b][a][k0]['mast_id'] = mast[a][b]['uid']             # ID of the master agreement governing this transaction
            # new_spot_legs[b][a][k0]['contract_deal_date'] = deal_date_str      # Date when parties legally agreed to the deal
            # new_spot_legs[b][a][k0]['status_date'] = deal_date_str             # As-of date for valuation or state calculations (typically between status and termination dates, inclusive)
            # new_spot_legs[b][a][k0]['termination_date'] = term_date_str        # Final settlement/maturity date
            # new_spot_legs[b][a][k0]['notional_principal'] = notional           # Amount of first currency (currency) to deliver
            # new_spot_legs[b][a][k0]['futures_price'] = lead_rate               # Agreed-upon exchange rate
            # new_spot_legs[b][a][k0]['legal_entity_id'] = mast.nodes[b]["lei"]  # Entity reporting the transaction
            # new_spot_legs[b][a][k0]['contract_role'] = "RPA"                   # Is reporting bank buyer (RPA=real per asset) or seller (RPL=real per liability) of the "Base" currency
            # new_spot_legs[b][a][k0]['currency'] = "GBP"                        # The "Base" currency (round-amount notional)
            # new_spot_legs[b][a][k0]['currency_2'] = "USD"                      # The "Quote" currency (derived amount)
            # new_spot_legs[b][a][k0]['calendar'] = cal                          # Financial calendar (NC, TARGET, USNY, GBLO, CHZH, etc.)
            # new_spot_legs[b][a][k0]['bdc'] = "SCF"                             # Business day convention: Following (F), Preceding (P), Modified Following (MF), Modified Preceding (MP), or "Shift-Calc" (SC) versions of these to adjust interest accruals too (SCF, SCP, SCMF, SCMP)
            new_spot_legs[b][a][k0]['contractID'] = f"spot:uuid:{uid}"        # Unique ID for the spot leg instance
            new_spot_legs[b][a][k0]['mast_id'] = mast[a][b]['uid']
            new_spot_legs[b][a][k0]['contractType'] = "FXOUT"
            new_spot_legs[b][a][k0]['statusDate'] = deal_date_str
            new_spot_legs[b][a][k0]['contractRole'] = "RPA"
            new_spot_legs[b][a][k0]['creatorID'] = mast.nodes[a]["lei"]
            new_spot_legs[b][a][k0]['legalEntityId'] = mast.nodes[b]["lei"]
            new_spot_legs[b][a][k0]['counterpartyID'] = mast.nodes[a]["lei"]
            new_spot_legs[b][a][k0]['currency'] = "GBP"
            new_spot_legs[b][a][k0]['currency2'] = "USD"
            new_spot_legs[b][a][k0]['notionalPrincipal'] = notional
            new_spot_legs[b][a][k0]['notionalPrincipal2'] = notional * lead_rate
            new_spot_legs[b][a][k0]['maturityDate'] = term_date_str
            new_spot_legs[b][a][k0]['calendar'] = cal
            new_spot_legs[b][a][k0]['businessDayConvention'] = "SCF"
            new_spot_legs[b][a][k0]['contractDealDate'] = deal_date_str

            tran[a][b][k]['contractID'] = f"fwd{idx}:uuid:{uid}" # Unique ID for the contract instance
        else:
            # This is just a spot FX contract, with no forward swap leg
            tran[a][b][k]['contractID'] = f"spot:uuid:{uid}" # Unique ID for the contract instance

    # Copy the new spot legs into the main transaction network (tran)
    tran.add_edges_from(new_spot_legs.edges(data=True))

    return tran



def gen_transaction_network(CFG, mast):

    # Split out the core edges and peri edges
    cnodes = {n for n,d in mast.nodes(data=True) if d['iscore']}
    pnodes = {n for n,d in mast.nodes(data=True) if not(d['iscore'])}
    cedges = [e for e in mast.edges() if e[0] in cnodes and e[1] in cnodes]
    pedges = [e for e in mast.edges() if e[0] in pnodes  or e[1] in pnodes]

    # Add some transactions
    tran = nx.MultiDiGraph()
    tran.add_nodes_from(mast.nodes(data=True))
    rng = np.random.default_rng(CFG['rand_seed'])
    mu = CFG['deal_size_mu']
    sg = CFG['deal_size_sg']
    trdct = CFG['trade_count']
    amts = [max(1,int(np.round(x))) for x in rng.lognormal(mu, sg, trdct)]
    ctr = 0
    frac = CFG['trade_corefrac']
    for t in range(trdct):
        ctr = ctr + 1
        if ctr % frac == 0:
            (u,v) = rd.choices(pedges)[0]
        else:
            (u,v) = rd.choices(cedges)[0]
        if rd.randint(0, 1) == 0:
            tran.add_edge(u,v, amt=amts.pop())
        else:
            tran.add_edge(v,u, amt=amts.pop())
    return tran



def saveplt(fnam, g, titl):
    fig, ax = plt.subplots()
    pos = nx.circular_layout(g)
    # print(g.edges(data=True))
    # print(fnam)
    ax.set(title=titl)
    # ncolors = ["yellow","yellow","yellow","yellow","yellow","yellow","yellow","yellow","yellow","yellow","yellow","pink","green",]
    # nx.draw_networkx(g, pos=pos, arrows=True, width=0.6, with_labels=True, node_size=300, node_color=ncolors)
    nx.draw_networkx(g, pos=pos, arrows=True, width=0.6, with_labels=True, node_size=300)
    plt.savefig(fnam, format="svg")
    plt.close()


def rotate(x, y, theta):
    x_p = (x * np.cos(theta)) - (y * np.sin(theta))
    y_p = (y * np.cos(theta)) + (x * np.sin(theta))
    return [x_p, y_p]


def saveplt_tikz_mast(CFG, fnam, mast):
    # Make coordinates for core nodes
    corenodes = [u for u,d in mast.nodes(data=True) if d['iscore'] == True]
    core_ct = len(corenodes)
    Xcore = list()
    Ycore = list()
    for i in range(core_ct):
        [xp,yp] = rotate(2.5, 0, i*np.pi*2/core_ct)
        Xcore.append(xp)
        Ycore.append(yp)
    # Make coordinates for peri nodes
    perinodes = [u for u,d in mast.nodes(data=True) if d['iscore'] == False]
    peri_ct = len(perinodes)
    Xperi = list()
    Yperi = list()
    for i in range(peri_ct):
        [xp,yp] = rotate(4.5, 0, i*np.pi*2/peri_ct)
        Xperi.append(xp)
        Yperi.append(yp)
    B0 = "{"
    B1 = "}"
    with open(fnam, "w") as f:
        print("\\begin{tikzpicture}", file=f)
        print("   \\SetVertexStyle[MinSize=20pt, FillColor=FST0]", file=f)
        for n in corenodes:
            n_int = int(n)
            print(f"   \\Vertex[label=$D_{B0}{n}{B1}$, x={Xcore[n_int-1]}, y={Ycore[n_int-1]},   shape=circle, fontscale=1.0, color=FST1]{B0}{n}{B1}", file=f)
        for n in perinodes:
            n_int = int(n)
            print(f"   \\Vertex[label=$D_{B0}{n}{B1}$, x={Xperi[n_int-core_ct*10]}, y={Yperi[n_int-core_ct*10]},   shape=circle, fontscale=1.0]{B0}{n}{B1}", file=f)
        for (e1,e2) in mast.edges():
            if e1 < core_ct*10 and e2 < core_ct*10:
                print(f"   \\Edge[color=FST2, lw=2]({e1})({e2})", file=f)
            else:
                print(f"   \\Edge({e1})({e2})", file=f)
        print("\\end{tikzpicture}", file=f)


def saveplt_tikz_tran(CFG, fnam, tran):
    # Make coordinates for core nodes
    corenodes = [u for u,d in tran.nodes(data=True) if d['iscore'] == True]
    core_ct = len(corenodes)
    Xcore = list()
    Ycore = list()
    for i in range(core_ct):
        [xp,yp] = rotate(2.5, 0, i*np.pi*2/core_ct)
        Xcore.append(xp)
        Ycore.append(yp)
    # Make coordinates for peri nodes
    perinodes = [u for u,d in tran.nodes(data=True) if d['iscore'] == False]
    peri_ct = len(perinodes)
    Xperi = list()
    Yperi = list()
    for i in range(peri_ct):
        [xp,yp] = rotate(4.5, 0, i*np.pi*2/peri_ct)
        Xperi.append(xp)
        Yperi.append(yp)
    B0 = "{"
    B1 = "}"
    with open(fnam, "w") as f:
        print("\\begin{tikzpicture}", file=f)
        print("   \\SetVertexStyle[MinSize=20pt, FillColor=FST0]", file=f)
        # print("   \\SetEdgeStyle[Direct=true]", file=f)
        for n in corenodes:
            n_int = int(n)
            print(f"   \\Vertex[label=$D_{B0}{n}{B1}$, x={Xcore[n_int-1]}, y={Ycore[n_int-1]},   shape=circle, fontscale=1.0, color=FST1]{B0}{n}{B1}", file=f)
        for n in perinodes:
            n_int = int(n)
            print(f"   \\Vertex[label=$D_{B0}{n}{B1}$, x={Xperi[n_int-core_ct*10]}, y={Yperi[n_int-core_ct*10]},   shape=circle, fontscale=1.0]{B0}{n}{B1}", file=f)
        for (e1,e2,d) in tran.edges(data=True):
            if e1 < core_ct*10 and e2 < core_ct*10:
                print(f"   \\Edge[Direct=true, bend=10, lw={math.log(d['amt']+1)}, color=FST2]({e1})({e2})", file=f)
            else:
                print(f"   \\Edge[Direct=true, bend=20, lw={math.log(d['amt']+1)}]({e1})({e2})", file=f)
        print("\\end{tikzpicture}", file=f)


def bilateral_net(tran):
    """ Bilateral net of a full tran (MultiDiGraph)

    The tran tracks multiple transactions between counterparty pairs.
    The bilateral_net collapses this to a simple DiGraph, with at most a single
    edge between any two counterparties, A and B. Edges in the resulting net
    graph have attributes: amt = the net volume flowing from A to B, oriented
    so that amt is always nonnegative; absamt = the total amount flowing (in
    either direction) between A and B; and prc = the weighted average price of
    transactions conducted between A and B.

    Parameters
    ----------
    tran : MultiDiGraph
        Full transaction graph for the market, with one edge per transaction
        and edges attributes amt and prc for each transaction

    Returns
    -------
    net_tran : DiGraph
        The bilateral net projection of the full transaction graph, with
        edge attributes amt, absamt, and prc for each counterparty pair
    """
    has_prc = False
    for (n1,n2) in tran.edges():
        has_prc = 'prc' in tran[n1][n2]
        break

    net_tran = nx.DiGraph()
    net_tran.add_nodes_from(tran.nodes(data=True))
    for e in tran.edges():
        n1, n2 = e
        totedges12 = tran.number_of_edges(n1, n2)
        totedges21 = tran.number_of_edges(n2, n1)
        totedges = totedges12 + totedges21
        if totedges > 1:
            absamt = 0
            netamt = 0
            avgprc = 0
            for i in range(totedges12):
                amt = tran[n1][n2][i]['amt']
                absamt = absamt + amt
                netamt = netamt + amt
                if has_prc:
                    prc = tran[n1][n2][i]['prc']
                    avgprc = avgprc + amt*prc
            for i in range(totedges21):
                amt = tran[n2][n1][i]['amt']
                absamt = absamt + amt
                netamt = netamt - amt
                if has_prc:
                    prc = tran[n2][n1][i]['prc']
                    avgprc = avgprc + amt*prc
            avgprc = avgprc / absamt
            if has_prc:
                if netamt >= 0:
                    net_tran.add_edge(n1, n2, prc=avgprc, amt=netamt,  absamt=absamt)
                else:
                    net_tran.add_edge(n2, n1, prc=avgprc, amt=-netamt, absamt=absamt)
            else:
                if netamt >= 0:
                    net_tran.add_edge(n1, n2, amt=netamt,  absamt=absamt)
                else:
                    net_tran.add_edge(n2, n1, amt=-netamt, absamt=absamt)
    return net_tran


mast1 = gen_master_agreements(CFG)
saveplt_tikz_mast(CFG, 'mast1.tex', mast1)
nx.write_edgelist(mast1, 'mast1.csv', data=True, delimiter=',')
f = open('mast1.pik', 'wb')
pik.dump(mast1, f)
f.close()

tran1 = gen_transaction_network(CFG, mast1)
saveplt_tikz_tran(CFG, 'tran1.tex', tran1)
nx.write_edgelist(tran1, 'tran1.csv', data=True, delimiter=',')
f = open('tran1.pik', 'wb')
pik.dump(tran1, f)
f.close()

nettran1 = bilateral_net(tran1)
saveplt_tikz_tran(CFG, 'nettran1.tex', nettran1)
nx.write_edgelist(tran1, 'nettran1.csv', data=True, delimiter=',')
f = open('nettran1.pik', 'wb')
pik.dump(nettran1, f)
f.close()






