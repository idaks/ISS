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
EDGE_TYPE_COLOR = {"S": "#4a7cb8", "F": "#c9752c", "M": "#9a9a9a", "U": "#a89f10"}


def attack_type(lab, x, y):
    pair = lab[x] + lab[y]
    return {"IO": "S", "OI": "F", "UU": "U"}.get(pair, "M")

# structural specimen names (concepts keep the creature names)
SPECIMENS = [
    ("chain",   ("a", "b", "c"), (("a", "b"), ("b", "c"))),
    ("mirror",  ("a", "b"),      (("a", "b"), ("b", "a"))),
    ("cycle3",  ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "a"))),
    ("tadpole", ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "b"))),
    ("pincer",  ("a", "b", "c"), (("a", "b"), ("c", "b"))),
    ("thorn",   ("a", "b"),      (("a", "a"), ("b", "a"))),
    ("thorned-mirror", ("a", "b"), (("a", "a"), ("a", "b"), ("b", "a"))),
    # unique minimal enclave habitat (|A|=3): needs the full lattice —
    # every proper R_u restriction destroys the enclave (brute-forced)
    ("mirror-triangle", ("a", "b", "c"),
     (("a", "b"), ("a", "c"), ("b", "a"), ("b", "c"), ("c", "a"), ("c", "b"))),
    # exhibits from the paper (illustration, not minimality)
    ("runex", ("a", "b", "c", "d"),
     (("a", "b"), ("b", "c"), ("c", "d"), ("d", "c"))),
    # exhibits from the literature (see exhibits/literature/examples.org)
    # R_u restricted to the attacks the paper's argument turns on
    ("boella-floating", ("a", "b", "c", "d"),
     (("a", "b"), ("b", "a"), ("a", "c"), ("b", "c"), ("c", "d")),
     (("a", "b"), ("b", "a"), ("a", "c"))),
    ("boella-cascade", ("a", "b", "c", "d", "e"),
     (("a", "b"), ("b", "c"), ("c", "b"), ("c", "d"), ("d", "c"), ("b", "e")),
     (("a", "b"), ("b", "c"), ("c", "b"))),
    # Baumeister et al. 2021 IAF: suspend only the 4 uncertain attacks
    # (2^4 = 16 states, containing the paper's 8 completions)
    ("baum-iaf", ("a", "b", "c", "d", "e", "f", "g"),
     (("a", "b"), ("b", "c"), ("c", "b"), ("c", "e"), ("d", "c"),
      ("d", "f"), ("e", "d"), ("f", "d"), ("g", "e"), ("g", "g")),
     (("a", "b"), ("g", "e"), ("g", "g"), ("f", "d"))),
    # Alfano et al. KR'24 dinner menu (the CMNA'26 persuasion-incline AF):
    # mains F,M,P exclusive, wines W,R exclusive, white only with fish.
    # R_u = the wine side (M->W, P->W, W<->R): 16 states; the 4 menus sit at
    # the origin, suspending M->W is a Hydra right there (4 -> 5 menus)
    # (lowercase: uppercase names would be clingo variables)
    ("menu", ("f", "m", "p", "w", "r"),
     (("f", "m"), ("m", "f"), ("f", "p"), ("p", "f"), ("m", "p"), ("p", "m"),
      ("m", "w"), ("p", "w"), ("w", "r"), ("r", "w")),
     (("m", "w"), ("p", "w"), ("w", "r"), ("r", "w"))),
    # Caminada: a<->b -> c -> d -> b (full lattice, 32 states)
    ("caminada", ("a", "b", "c", "d"),
     (("a", "b"), ("b", "a"), ("b", "c"), ("c", "d"), ("d", "b"))),
    # Andrews-San Mauro-Spoerl KR'26 (tenability) running benchmarks:
    # S = self-defeating attacker, F = floating assignment,
    # U = disjunctive reinstatement ({a} defensible only non-uniformly;
    # the Miss Scarlett story: a=alibi, b1,b2=Mustard/Green, c1,c2=White/Plum)
    ("spoerl-self-defeat", ("a", "b"), (("b", "b"), ("b", "a"))),
    ("spoerl-floating", ("a", "b1", "b2"),
     (("b1", "a"), ("b2", "a"), ("b1", "b2"), ("b2", "b1"))),
    ("spoerl-disjunctive", ("a", "b1", "b2", "c1", "c2"),
     (("b1", "a"), ("b2", "a"), ("b1", "b2"), ("b2", "b1"),
      ("c1", "b1"), ("c2", "b2"), ("c1", "c2"), ("c2", "c1"))),
    # Baumann & Ulbricht, "If nothing is accepted": three cities in a
    # complete mirror triangle + three critics; R_u = the three
    # critic->city attacks + uns->dan (16 states, strict Domino 6/6)
    ("vacation", ("mac", "mel", "sto", "dan", "far", "uns"),
     (("dan", "mel"), ("dan", "uns"), ("far", "mac"), ("far", "uns"),
      ("mac", "mel"), ("mac", "sto"), ("mel", "mac"), ("mel", "sto"),
      ("sto", "mac"), ("sto", "mel"), ("uns", "dan"), ("uns", "far"),
      ("uns", "sto")),
     (("dan", "mel"), ("far", "mac"), ("uns", "sto"), ("uns", "dan"))),
]


def glyph_label(iss, D):
    """State label a&rarr;b&rarr;c&larr;&rarr;d (Fig. 2 style): chain-composed,
    mutual pairs as &larr;&rarr;, suspended arrows red. When R_u is
    restricted, only the suspendable attacks are shown (the rest never
    change)."""
    edges = list(iss.edge)
    show = set(iss.sus)
    done, segs = set(), []          # segs: (start, html, end)
    for i, (x, y) in enumerate(edges):
        if i in done or i not in show:
            continue
        rev = next((j for j, (u, v) in enumerate(edges)
                    if j != i and (u, v) == (y, x)), None)
        ci = "#C0392B" if i in D else "#333333"
        if rev is not None and rev not in done and x != y:
            cj = "#C0392B" if rev in D else "#333333"
            segs.append((x, f'{x}<FONT COLOR="{cj}">&#8592;</FONT>'
                            f'<FONT COLOR="{ci}">&#8594;</FONT>{y}', y))
            done.add(rev)
        else:
            segs.append((x, f'{x}<FONT COLOR="{ci}">&#8594;</FONT>{y}', y))
        done.add(i)
    out = []                        # merge consecutive segs sharing a letter
    for start, html, end in segs:
        if out and out[-1][1] == start:
            prev_html, _ = out[-1]
            out[-1] = (prev_html + html[len(start):], end)
        else:
            out.append((html, end))
    return "&#8201;".join(h for h, _ in out)


def build(name, args, attacks, outdir, r_u=None):
    iss = iss_explore.ISS(name, args, attacks, r_u=r_u)
    states = sorted(iss.states, key=lambda D: (len(D), sorted(D)))
    if name == "runex":                 # Table 2 numbering (12 <-> 13 swap)
        states[12], states[13] = states[13], states[12]
    idx = {D: i for i, D in enumerate(states)}
    plateaus = sorted(iss.plateaus(), key=len, reverse=True)
    plat_of = {D: i for i, c in enumerate(plateaus) for D in c}
    fill_of = {p: PASTELS[k % len(PASTELS)]
               for k, p in enumerate(i for i, c in enumerate(plateaus)
                                     if len(c) > 1)}

    def slabel(D):
        return " | ".join("{" + ",".join(sorted(E)) + "}"
                          for E in sorted(iss.pref(D), key=sorted)) or "&#8709;"

    fs = 11 if len(states) <= 16 else 9      # compact type for big lattices
    lines = ['digraph iss {',
             '  rankdir=BT; bgcolor="transparent"; fontname="Helvetica";',
             '  node [shape=box, style="rounded,filled", fontname="Helvetica",'
             f'        fontsize={fs}, color="#8A8A8A", penwidth=1, margin="0.08,0.04"];',
             '  edge [color="#B9B9B9", arrowsize=0.65, penwidth=1.5];']
    for D in states:
        g = "".join(iss._grd[D][a] for a in iss.args)
        style = "rounded,filled,dashed" if "U" in g else "rounded,filled"
        lines.append(
            f'  s{idx[D]} [label=<<B>{idx[D]}</B>&nbsp; {glyph_label(iss, D)}'
            f'<BR/>{slabel(D)}<BR/>'
            f'<FONT POINT-SIZE="9" COLOR="#666666" FACE="Courier">{g}</FONT>>, '
            f'fillcolor="{fill_of.get(plat_of[D], "#FFFFFF")}", style="{style}"];')
    # pin left-to-right order within each rank to the state numbering
    by_rank = {}
    for D in states:
        by_rank.setdefault(len(D), []).append(idx[D])
    for r, ids in sorted(by_rank.items()):
        if len(ids) > 1:
            chain = " -> ".join(f"s{i}" for i in sorted(ids))
            lines.append(f'  {{ rank=same; {chain} [style=invis]; }}')
    elabels = {}
    for D in states:
        lab = iss._grd[D]
        for j in iss.sus:
            if j not in D:
                t = attack_type(lab, *iss.edge[j])
                eid = f"s{idx[D]}->s{idx[D | {j}]}"
                elabels[eid] = f"{iss.edge[j][0]}&#8594;{iss.edge[j][1]}"
                lines.append(f'  s{idx[D]} -> s{idx[D | {j}]} '
                             f'[color="{EDGE_TYPE_COLOR[t]}"];')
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

    classes = sorted(iss.behavioral_classes(),
                     key=lambda c: (-len(c), min(len(D) for D in c)))
    ph = {}
    ph["_elabels"] = elabels
    ph["_meta"] = {"A": len(args), "R": len(attacks),
                   "P": sum(1 for c in plateaus if len(c) > 1),
                   "C": len(classes),
                   "Ru": len(iss.sus)}
    nontriv = [c for c in classes if len(c) > 1]
    if nontriv:
        groups = [sorted((f"s{idx[D]}" for D in c), key=lambda s: int(s[1:]))
                  for c in nontriv]
        marks = {}
        for k, g in enumerate(groups):
            for nid in g:
                marks[nid] = f"&#8801;{k + 1}" if len(groups) > 1 else "&#8801;"
        sizes = " + ".join(str(len(g)) for g in groups)
        ph["Bisimilar"] = {
            "nodes": [n for g in groups for n in g],
            "edges": [],
            "groups": groups,
            "marks": marks,
            "caption": f"{len(nontriv)} class{'es' if len(nontriv) > 1 else ''} "
                       f"of behaviorally equivalent (bisimilar) states "
                       f"({sizes} states): same solutions now and matching "
                       "futures at every further suspension. The sound "
                       f"quotient merges each class into one state: "
                       f"{len(iss.states)} states &rarr; {len(classes)}."}
    def u_path(lo, hi):
        """States lo..hi via undecided cuts only (prop:corridor), or None."""
        if lo == hi:
            return [lo]
        for j in sorted(hi - lo):
            if attack_type(iss._grd[lo], *iss.edge[j]) == "U":
                p = u_path(lo | {j}, hi)
                if p:
                    return [lo] + p
        return None

    def seg_edges(path):
        return [f"s{idx[a]}->s{idx[b]}" for a, b in zip(path, path[1:])]

    # Corridor / least-resistance switch: two preferred extensions of the
    # origin, their U-cut grounding corridors, and the branching state
    exts = sorted(iss.pref(frozenset()), key=sorted)
    if len(exts) >= 2:
        gstates = {X: [D for D in iss.states
                       if {a for a, l in iss._grd[D].items() if l == "I"} == set(X)]
                   for X in exts}
        best = None
        for i in range(len(exts)):
            for k in range(i + 1, len(exts)):
                X1, X2 = exts[i], exts[k]
                for D1 in gstates[X1]:
                    for D2 in gstates[X2]:
                        B = D1 & D2
                        cost = (len(D1) - len(B)) + (len(D2) - len(B))
                        key = (cost, len(D1) + len(D2))
                        if best and key >= best[0]:
                            continue
                        p0, p1, p2 = u_path(frozenset(), B), \
                            u_path(B, D1), u_path(B, D2)
                        if p0 and p1 and p2:
                            best = (key, X1, X2, B, p0, p1, p2)
        if best:
            (cost, _), X1, X2, B, p0, p1, p2 = best
            e1 = "{" + ",".join(sorted(X1)) + "}"
            e2 = "{" + ",".join(sorted(X2)) + "}"
            ph["Corridor"] = {
                "nodes": [f"s{idx[D]}" for D in
                          dict.fromkeys(p0 + p1 + p2)],
                "edges": seg_edges(p0) + seg_edges(p1) + seg_edges(p2),
                # empty first group: legs take the 2nd/3rd group colors,
                # keeping the shared prefix visually distinct (accent red)
                "groups": [[],
                           [f"s{idx[D]}" for D in p1[1:]],
                           [f"s{idx[D]}" for D in p2[1:]]],
                "marks": {f"s{idx[B]}": "branch here",
                          f"s{idx[p1[-1]]}": f"{e1} grounded",
                          f"s{idx[p2[-1]]}": f"{e2} grounded"},
                "caption": f"Least-resistance switch between preferred "
                           f"extensions {e1} and {e2}: each is groundable "
                           "through undecided cuts alone (corridor), the "
                           "corridors fork at the branching state, and the "
                           f"resistance is {cost} suspension"
                           f"{'s' if cost != 1 else ''} across the fork."}
    enc = iss.enclaves()
    if enc:
        fib, comps = min(enc, key=lambda t: sum(map(len, t[1])))
        comps = sorted(comps, key=lambda c: min(idx[D] for D in c))
        groups = [sorted((f"s{idx[D]}" for D in c), key=lambda s: int(s[1:]))
                  for c in comps]
        marks = {g[0]: f"island {k + 1}" for k, g in enumerate(groups)}
        lab = slabel(next(iter(comps[0])))
        ph["Enclave"] = {
            "nodes": [n for g in groups for n in g], "edges": [],
            "groups": groups, "marks": marks,
            "caption": f"{len(groups)} islands with the same solutions "
                       f"[{lab}], not connected by equal-solution steps: "
                       "plateaus properly refine solution equivalence. You "
                       "cannot travel between them without changing the "
                       "solutions along the way."}
    hyd = iss.hydra_edges()
    if hyd:
        D, i = min(hyd, key=lambda t: len(t[0]))
        n1, n2 = len(iss.pref(D)), len(iss.pref(D | {i}))
        ph["Hydra"] = {
            "nodes": [f"s{idx[D]}", f"s{idx[D | {i}]}"],
            "edges": [f"s{idx[D]}->s{idx[D | {i}]}"],
            "marks": {f"s{idx[D]}": f"{n1} ext" + ("s" if n1 > 1 else ""),
                      f"s{idx[D | {i}]}": f"{n2} exts &#9650;"},
            "caption": f"Suspending {iss.edge[i][0]}&rsaquo;{iss.edge[i][1]} grows "
                       f"the solution set: {n1} preferred extension{'s' if n1>1 else ''} "
                       f"&rarr; {n2}. Cut one head, grow two."}
    amp, D, i = iss.max_amplification()
    if amp and D is not None:
        flips = [k for k, a in enumerate(iss.args)
                 if iss._grd[D][a] != iss._grd[D | {i}][a]]
        ph["Domino"] = {
            "nodes": [f"s{idx[D]}", f"s{idx[D | {i}]}"],
            "edges": [f"s{idx[D]}->s{idx[D | {i}]}"],
            "marks": {f"s{idx[D | {i}]}": f"{amp}/{len(iss.args)} labels flip"},
            "flips": {f"s{idx[D]}": flips, f"s{idx[D | {i}]}": flips},
            "caption": f"One suspension ({iss.edge[i][0]}&rsaquo;{iss.edge[i][1]}) "
                       f"changes the grounded label of {amp}/{len(iss.args)} "
                       f"arguments"
                       + (" — every label flips: a Domino in the strict "
                          "sense of the paper."
                          if amp == len(iss.args) else
                          " — the maximum impact in this lattice (a strict "
                          "Domino would flip all labels).")}
    sh = iss.shadow_pairs()
    if sh:
        D1, D2, i = min(sh, key=lambda t: (len(t[0]), len(t[1])))
        ph["Shadow"] = {
            "nodes": [f"s{idx[D1]}", f"s{idx[D2]}",
                      f"s{idx[D1 | {i}]}", f"s{idx[D2 | {i}]}"],
            "edges": [f"s{idx[D1]}->s{idx[D1 | {i}]}",
                      f"s{idx[D2]}->s{idx[D2 | {i}]}"],
            "marks": {f"s{idx[D1]}": "equal now", f"s{idx[D2]}": "equal now",
                      f"s{idx[D1 | {i}]}": "futures &#8800;",
                      f"s{idx[D2 | {i}]}": "futures &#8800;"},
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
            ename = "{" + ",".join(sorted(E)) + "}"
            ph["Phoenix"] = {
                "nodes": [f"s{idx[lo]}", f"s{idx[mid]}", f"s{idx[hi]}"],
                "edges": cover_path(lo, mid) + cover_path(mid, hi),
                "marks": {f"s{idx[lo]}": f"{ename} alive",
                          f"s{idx[mid]}": f"{ename} dead",
                          f"s{idx[hi]}": f"{ename} reborn"},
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
                "marks": {f"s{idx[lo]}": f"{a} &#10003;",
                          f"s{idx[mid]}": f"not {a}",
                          f"s{idx[hi]}": f"{a} &#10003;"},
                "caption": f"Argument {a} is {kind} accepted, loses it, and "
                           "wins it back along this chain — acceptance is "
                           "re-entrant, not monotone."}
            break
    return ph


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "gv"
    os.makedirs(outdir, exist_ok=True)
    data = {}
    for entry in SPECIMENS:
        name, args, attacks = entry[:3]
        r_u = entry[3] if len(entry) > 3 else None
        data[name] = build(name, args, attacks, outdir, r_u=r_u)
        print(name, "->", ", ".join(data[name]))
    json.dump(data, open(os.path.join(outdir, "zoo-data.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
