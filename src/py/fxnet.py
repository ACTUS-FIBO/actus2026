#!/usr/bin/env python3

# ------------------------------------------------------------------------------
# This file is part of the Netting and Clearing Toolkit.
#
# The Netting and Clearing Toolkit is free software: you can redistribute it
# and/ormodify it under the terms of the GNU General Public License as
# published by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# The Netting and Clearing Toolkit is distributed in the hope that it will be
# useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with the Netting and Clearing Toolkit.  If not,
# see <https://www.gnu.org/licenses/>.
# ------------------------------------------------------------------------------
# Copyright 2025, Mark D. Flood
#
# Author: Mark D. Flood
# Last revision: 3-Jan-2025
# ------------------------------------------------------------------------------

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

CFG = dict()
CFG['rand_seed'] = 1111       # Set to an int value for repeatable results
CFG['barabalb_n'] = 15
CFG['barabalb_m'] = 2
CFG['mstagmt_peri_n'] = 20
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






