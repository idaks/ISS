#!/usr/bin/env python3
"""Data for the interactive specimen zoo: per specimen, a plain ISS
lattice SVG (Fig. 2 style, no baked-in highlight) and a JSON of
phenomenon witnesses (nodes / cover edges to highlight client-side).
All numbers via the clingo kernels.

Run from repo root: PYTHONPATH=. python3 asp/make_zoo_data.py [outdir]
Writes <outdir>/<specimen>-iss.svg and <outdir>/zoo-data.json.
"""
import json
import os
import subprocess
import sys
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iss_clingo
import iss_explore

iss_clingo.patch()

PASTELS = ["#D8E9F8", "#DFF0D8", "#FAE7C1", "#E2CFF0", "#F8CFC7"]

# structural specimen names (concepts keep the creature names)
SPECIMENS = [
    ("chain",   ("a", "b", "c"), (("a", "b"), ("b", "c"))),
    ("mirror",  ("a", "b"),      (("a", "b"), ("b", "a"))),
    ("cycle3",  ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "a"))),
    ("tadpole", ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "b"))),
    ("pincer",  ("a", "b", "c"), (("a", "b"), ("c", "b"))),
    ("thorn",   ("a", "b"),      (("a", "a"), ("b", "a"))),
    ("thorned-mirror", ("a", "b"), (("a", "a"), ("a", "b"), ("b", "a"))),
    # exhibits from the paper (illustration, not minimality)
    ("runex", ("a", "b", "c", "d"),
     (("a", "b"), ("b", "c"), ("c", "d"), ("d", "c"))),
]


def glyph_label(iss, D):
    """State label: each attack as x>y, suspended ones red."""
    parts = []
    for i, (x, y) in enumerate(iss.edge):
        col = "#C0392B" if i in D else "#333333"
        parts.append(f'<FONT COLOR="{col}">{x}&#8250;{y}</FONT>')
    return "&#8201;".join(parts)


def build(name, args, attacks, outdir):
    iss = iss_explore.ISS(name, args, attacks)
    states = sorted(iss.states, key=lambda D: (len(D), sorted(D)))
    idx = {D: i for i, D in enumerate(states)}
    plateaus = sorted(iss.plateaus(), key=len, reverse=True)
    plat_of = {D: i for i, c in enumerate(plateaus) for D in c}
    fill_of = {p: PASTELS[k % len(PASTELS)]
               for k, p in enumerate(i for i, c in enumerate(plateaus)
                                     if len(c) > 1)}

    def slabel(D):
        return " | ".join("{" + ",".join(sorted(E)) + "}"
                          for E in sorted(iss.pref(D), key=sorted)) or "&#8709;"

    lines = ['digraph iss {',
             '  rankdir=BT; bgcolor="transparent"; fontname="Helvetica";',
             '  node [shape=box, style="rounded,filled", fontname="Helvetica",'
             '        fontsize=11, color="#8A8A8A", penwidth=1];',
             '  edge [color="#B9B9B9", arrowsize=0.6, penwidth=1];']
    for D in states:
        g = "".join(iss._grd[D][a] for a in iss.args)
        style = "rounded,filled,dashed" if "U" in g else "rounded,filled"
        lines.append(
            f'  s{idx[D]} [label=<{glyph_label(iss, D)}<BR/>{slabel(D)}<BR/>'
            f'<FONT POINT-SIZE="9" COLOR="#666666" FACE="Courier">{g}</FONT>>, '
            f'fillcolor="{fill_of.get(plat_of[D], "#FFFFFF")}", style="{style}"];')
    for D in states:
        for j in range(iss.m):
            if j not in D:
                lines.append(f'  s{idx[D]} -> s{idx[D | {j}]};')
    lines.append("}")
    base = os.path.join(outdir, f"{name}-iss")
    open(base + ".gv", "w").write("\n".join(lines) + "\n")
    subprocess.run(["dot", "-Tsvg", base + ".gv", "-o", base + ".svg"],
                   check=True)

    def cover_path(lo, hi):
        """Cover edges of one chain lo -> hi (lo subset of hi)."""
        edges, cur = [], lo
        for j in sorted(hi - lo):
            edges.append(f"s{idx[cur]}->s{idx[cur | {j}]}")
            cur = cur | {j}
        return edges

    def reentrant_witness(prop):
        """(lo, mid, hi) chain with prop, not prop, prop — smallest mid."""
        P = {D: prop(D) for D in iss.states}
        for mid in sorted(iss.states, key=lambda D: (len(D), sorted(D))):
            if P[mid] or not mid:
                continue
            los = [L for L in iss.states if L < mid and P[L]]
            his = [H for H in iss.states if H > mid and P[H]]
            if los and his:
                lo = max(los, key=len)
                hi = min(his, key=len)
                return lo, mid, hi
        return None

    ph = {}
    hyd = iss.hydra_edges()
    if hyd:
        D, i = min(hyd, key=lambda t: len(t[0]))
        n1, n2 = len(iss.pref(D)), len(iss.pref(D | {i}))
        ph["Hydra"] = {
            "nodes": [f"s{idx[D]}", f"s{idx[D | {i}]}"],
            "edges": [f"s{idx[D]}->s{idx[D | {i}]}"],
            "caption": f"Suspending {iss.edge[i][0]}&rsaquo;{iss.edge[i][1]} grows "
                       f"the solution set: {n1} preferred extension{'s' if n1>1 else ''} "
                       f"&rarr; {n2}. Cut one head, grow two."}
    amp, D, i = iss.max_amplification()
    if amp and D is not None:
        ph["Domino"] = {
            "nodes": [f"s{idx[D]}", f"s{idx[D | {i}]}"],
            "edges": [f"s{idx[D]}->s{idx[D | {i}]}"],
            "caption": f"One suspension ({iss.edge[i][0]}&rsaquo;{iss.edge[i][1]}) "
                       f"changes the grounded label of {amp}/{len(iss.args)} "
                       f"arguments — the labels fall like dominoes."}
    sh = iss.shadow_pairs()
    if sh:
        D1, D2, i = min(sh, key=lambda t: (len(t[0]), len(t[1])))
        ph["Shadow"] = {
            "nodes": [f"s{idx[D1]}", f"s{idx[D2]}",
                      f"s{idx[D1 | {i}]}", f"s{idx[D2 | {i}]}"],
            "edges": [f"s{idx[D1]}->s{idx[D1 | {i}]}",
                      f"s{idx[D2]}->s{idx[D2 | {i}]}"],
            "caption": "Two states with identical solution sets whose futures "
                       f"diverge on the same suspension "
                       f"({iss.edge[i][0]}&rsaquo;{iss.edge[i][1]}): equal now, "
                       "different tomorrow — merging them is unsound for "
                       "reachability queries."}
    phx = iss.phoenix()
    if phx:
        E, _ = sorted(phx.items(), key=lambda kv: sorted(kv[0]))[0]
        wit = reentrant_witness(lambda D, E=E: E in iss.pref(D))
        if wit:
            lo, mid, hi = wit
            ph["Phoenix"] = {
                "nodes": [f"s{idx[lo]}", f"s{idx[mid]}", f"s{idx[hi]}"],
                "edges": cover_path(lo, mid) + cover_path(mid, hi),
                "caption": "Extension {" + ",".join(sorted(E)) + "} is alive, "
                           "dies, and is reborn along this chain — solutions "
                           "can return from the dead."}
    cham = iss.chameleon()
    for a, (s, c) in sorted(cham.items()):
        kind = "skeptically" if s else "credulously"
        if s:
            prop = (lambda D, a=a: bool(iss.pref(D))
                    and all(a in E for E in iss.pref(D)))
        else:
            prop = lambda D, a=a: any(a in E for E in iss.pref(D))
        wit = reentrant_witness(prop)
        if wit:
            lo, mid, hi = wit
            ph["Chameleon"] = {
                "nodes": [f"s{idx[lo]}", f"s{idx[mid]}", f"s{idx[hi]}"],
                "edges": cover_path(lo, mid) + cover_path(mid, hi),
                "caption": f"Argument {a} is {kind} accepted, loses it, and "
                           "wins it back along this chain — acceptance is "
                           "re-entrant, not monotone."}
            break
    return ph


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "gv"
    os.makedirs(outdir, exist_ok=True)
    data = {}
    for name, args, attacks in SPECIMENS:
        data[name] = build(name, args, attacks, outdir)
        print(name, "->", ", ".join(data[name]))
    json.dump(data, open(os.path.join(outdir, "zoo-data.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
