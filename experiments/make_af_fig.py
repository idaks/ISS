#!/usr/bin/env python3
"""Generate figures/runex-af-{a,b,c,d}.gv: the running example AF, its
grounded labeling, and its two preferred solutions, as four small panels
(the ISS paper's Fig. 1; variant of TaPP'25 Fig. 1 — composed into one row
at the LaTeX level). Original TaPP'25 / AF-XRAY colors (sampled from the
TaPP'25 PDF): IN = blue, OUT = orange, UNDEC = yellow; lighter fill +
dashed border = status resolved by choice (as in TaPP'25 Fig. 1c,d).
"""
IN_, OUT, UND = "#40CFFF", "#FFB763", "#FFFFA9"
IN_L, OUT_L = "#A6E9FF", "#FFE6C9"          # choice-resolved variants
PLAIN = "#FFFFFF"
SUSP = "#C0392B"                            # suspended attack (as in Fig. 2 / Table 2)

ATTACKS = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "C")]

# tag -> (fills, dashed-node set, suspended-edge set)
# panel file "c" shows S2 = {A,D} (suspend C->D); file "d" shows S1 = {A,C}
# (suspend D->C); the LaTeX minipages compose them as (c) = file d, (d) = file c.
PANELS = [
    ("a", {a: PLAIN for a in "ABCD"}, set(), set()),
    ("b", {"A": IN_, "B": OUT, "C": UND, "D": UND}, set(), set()),
    ("c", {"A": IN_, "B": OUT, "C": OUT_L, "D": IN_L}, {"C", "D"}, {("C", "D")}),
    ("d", {"A": IN_, "B": OUT, "C": IN_L, "D": OUT_L}, {"C", "D"}, {("D", "C")}),
]

for tag, fill, dashed, susp in PANELS:
    lines = [
        f"// Panel ({tag}) of the paper's Fig. 1; see make_af_fig.py.",
        "digraph runex_af {",
        '  rankdir=LR; fontname="Helvetica"; bgcolor="white"; margin=0;',
        '  ranksep=0.24;  // tighter inter-node gaps to offset the larger circles',
        '  node [shape=circle, style="filled", fontname="Helvetica",'
        '        fontsize=13, color="#333333", penwidth=1, width=0.40,'
        '        fixedsize=true];',
        '  edge [color="#666666", arrowsize=0.6, penwidth=1];',
    ]
    for a in "ABCD":
        style = "filled,dashed" if a in dashed else "filled"
        lines.append(f'  {a} [fillcolor="{fill[a]}", style="{style}"];')
    for (x, y) in ATTACKS:
        if (x, y) in susp:
            lines.append(f'  {x} -> {y} [color="{SUSP}", penwidth=1.6];')
        else:
            lines.append(f"  {x} -> {y};")
    lines.append("}")
    out = f"../figures/runex-af-{tag}.gv"
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"wrote {out}")
