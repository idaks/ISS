#!/usr/bin/env python3
"""Render specimen AFs to graphviz (.gv -> .svg): nodes colored by
grounded label (IN/OUT/UNDEC at D = {}), edges by attack type
(S-attack blue, F-attack orange, B-attack gray, U-attack olive),
matching the paper's Fig. 1/2 color scheme.

Run from repo root: PYTHONPATH=. python3 asp/make_gv.py [outdir]
Uses the clingo grounded kernel (asp/grounded.lp), so the pictures are
themselves ASP-verified. Requires graphviz `dot` for .svg output.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from iss_clingo import asp_grounded
import iss_explore

EDGE_COLOR = {"S": "#4a7cb8", "F": "#c9752c", "M": "#9a9a9a", "U": "#a89f10"}
NODE_FILL = {"I": "#40CFFF", "O": "#FFB763", "U": "#FFFFA9"}

from make_zoo_data import SPECIMENS  # structural names, incl. paper exhibits


def attack_type(lab, x, y):
    pair = lab[x] + lab[y]
    return {"IO": "S", "OI": "F", "UU": "U"}.get(pair, "M")


def gv(name, args, attacks, r_u=None):
    """r_u: when only a subset of attacks is suspendable (e.g. uncertain
    attacks of an IAF), those are drawn dashed; the rest stay solid."""
    lab = asp_grounded(tuple(args), tuple(sorted(attacks)))
    ru = set(r_u) if r_u is not None else None
    lines = [f'digraph "{name}" {{',
             '  rankdir=LR; node [shape=circle, style=filled, fontname="Helvetica"];']
    for a in args:
        lines.append(f'  {a} [fillcolor="{NODE_FILL[lab[a]]}"];')

    def unc(e):
        return ru is not None and e in ru

    done = set()
    for (x, y) in attacks:
        if (x, y) in done:
            continue
        t = attack_type(lab, x, y)
        dash = ', style="dashed"' if unc((x, y)) else ""
        rev = (y, x) in attacks and x != y
        if (rev and attack_type(lab, y, x) == t
                and unc((y, x)) == unc((x, y))):
            # same-type, same-certainty mutual pair: one double-headed
            # edge, so both arrowheads render straight and equal-sized
            lines.append(f'  {x} -> {y} [dir=both, color="{EDGE_COLOR[t]}", '
                         f'label="{t}", fontcolor="{EDGE_COLOR[t]}", '
                         f'penwidth=1.6{dash}];')
            done.add((y, x))
        else:
            lines.append(f'  {x} -> {y} [color="{EDGE_COLOR[t]}", '
                         f'label="{t}", fontcolor="{EDGE_COLOR[t]}", '
                         f'penwidth=1.6{dash}];')
        done.add((x, y))
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "gv"
    os.makedirs(outdir, exist_ok=True)
    for entry in SPECIMENS:
        name, args, attacks = entry[:3]
        r_u = entry[3] if len(entry) > 3 else None
        base = os.path.join(outdir, name.lower())
        open(base + ".gv", "w").write(gv(name, args, attacks, r_u=r_u))
        subprocess.run(["dot", "-Tsvg", base + ".gv", "-o", base + ".svg"],
                       check=True)
        print(base + ".svg")


if __name__ == "__main__":
    main()
