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

EDGE_COLOR = {"S": "#7a9bbf", "F": "#c49055", "B": "#c0c0c0", "U": "#c0b820"}
NODE_FILL = {"I": "#40CFFF", "O": "#FFB763", "U": "#FFFFA9"}

SPECIMENS = list(iss_explore.ATLAS) + [
    ("CHAIN",       ("a", "b", "c"), (("a", "b"), ("b", "c"))),
    ("SHADOW-MIN",  ("a", "b"), (("a", "a"), ("b", "a"))),
    ("HYDRA-MIN",   ("a", "b"), (("a", "a"), ("a", "b"), ("b", "a"))),
]


def attack_type(lab, x, y):
    pair = lab[x] + lab[y]
    return {"IO": "S", "OI": "F", "UU": "U"}.get(pair, "B")


def gv(name, args, attacks):
    lab = asp_grounded(tuple(args), tuple(sorted(attacks)))
    lines = [f'digraph "{name}" {{',
             '  rankdir=LR; node [shape=circle, style=filled, fontname="Helvetica"];']
    for a in args:
        lines.append(f'  {a} [fillcolor="{NODE_FILL[lab[a]]}", '
                     f'xlabel="{ {"I":"IN","O":"OUT","U":"UNDEC"}[lab[a]] }"];')
    for (x, y) in attacks:
        t = attack_type(lab, x, y)
        lines.append(f'  {x} -> {y} [color="{EDGE_COLOR[t]}", '
                     f'label="{t}", fontcolor="{EDGE_COLOR[t]}", penwidth=1.6];')
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else "gv"
    os.makedirs(outdir, exist_ok=True)
    for name, args, attacks in SPECIMENS:
        base = os.path.join(outdir, name.lower())
        open(base + ".gv", "w").write(gv(name, args, attacks))
        subprocess.run(["dot", "-Tsvg", base + ".gv", "-o", base + ".svg"],
                       check=True)
        print(base + ".svg")


if __name__ == "__main__":
    main()
