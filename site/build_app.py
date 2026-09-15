#!/usr/bin/env python3
"""Assemble the interactive ISS explorer HTML from gv/ SVGs + zoo-data.json."""
import json, re, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GV = os.path.join(REPO, "gv")

META = {  # name, group, signature, tagline
 "chain":   ("Chain", "min", "(3,2)", "the reinstatement chain — the star witness"),
 "mirror":  ("Mirror", "min", "(2,2)", "mutual attack, maximal amplification"),
 "cycle3":  ("Cycle₃", "min", "(3,3)", "the falling cycle — Domino 3/3"),
 "tadpole": ("Tadpole", "min", "(3,3)", "chain into a mirror — the Hydra habitat"),
 "pincer":  ("Pincer", "min", "(3,2)", "two attackers, one target — pure Shadow"),
 "thorn":   ("Thorn", "min", "(2,2)", "self-attack + attack — lex-minimal Shadow"),
 "thorned-mirror": ("Thorned Mirror", "min", "(2,3)",
                    "lex-minimal Hydra, Phoenix and Chameleon in one graph"),
 "mirror-triangle": ("Mirror Triangle", "min", "(3,6)",
                    "a⇄b⇄c⇄a complete — the unique minimal enclave habitat: the two cyclic orientations are equal-solution islands, 6 suspensions apart (full 64-state lattice; no R_u restriction preserves the enclave)"),
 "runex":   ("Running example", "paper", "(4,4)",
             "Fₓ of the paper: a→b→c⇄d, Table 2 / Fig. 2"),
 "boella-floating": ("Boella floating defeat", "lit", "(4,5)",
             "Boella et al. 2009: grounded vs skeptical-preferred separator; R_u = the a⇄b mirror + the deleted a→c"),
 "boella-cascade": ("Boella cascade", "lit", "(5,6)",
             "Boella et al. 2009: the AR(U) counterexample; R_u = the deleted a→b + the b⇄c mirror"),
 "baum-iaf": ("Baumeister IAF", "lit", "(7,10)",
             "Baumeister et al. 2021: suspension over the 4 uncertain attacks (⊇ their 8 completions); state labels show only the suspendable attacks"),
 "menu": ("Dinner menu", "lit", "(5,10)",
             "Alfano et al. KR'24 / Ludäscher & Bowers CMNA'26: mains F,M,P exclusive, wines W,R exclusive, white only with fish; R_u = the wine side m→w, p→w, w⇄r (16 states; the 4 menus at the origin, Hydra on M→W)"),
 "caminada": ("Caminada", "lit", "(4,5)",
             "Caminada: a⇄b→c→d→b — strict Domino 4/4, and all four arguments are Chameleons"),
 "vacation": ("Vacation (nothing accepted)", "lit", "(6,13)",
             "Baumann & Ulbricht, “If nothing is accepted”: three cities in a complete mirror triangle + three critics; R_u = the critic→city attacks + uns→dan — strict Domino 6/6"),
}
ORDER = ["chain", "mirror", "cycle3", "tadpole", "pincer", "thorn",
         "thorned-mirror", "mirror-triangle", "runex", "boella-floating",
         "boella-cascade", "baum-iaf", "menu", "caminada", "vacation"]
GROUPS = [("min", "Minimal specimens"), ("paper", "From the paper"),
          ("lit", "From the literature")]


_uid = [0]

def svg(path):
    s = open(path).read()
    s = s[s.index("<svg"):]
    m = re.search(r'viewBox="0.00 0.00 ([\d.]+) ([\d.]+)"', s)
    w = float(m.group(1)) * 4 / 3          # pt -> px
    cap = "max-width:100%; " if w <= 950 else ""   # wide lattices scroll
    s = re.sub(r'width="[\d.]+pt" height="[\d.]+pt"',
               f'style="width:{w:.0f}px; {cap}height:auto"',
               s, count=1)
    s = re.sub(r'<polygon fill="white"[^/]*/>', '', s, count=1)
    _uid[0] += 1
    s = s.replace('id="graph0"', f'id="graph{_uid[0]}"')
    return s


data = json.load(open(os.path.join(GV, "zoo-data.json")))
panels = []
for k in ORDER:
    plate = svg(os.path.join(GV, k + ".svg"))
    lat = svg(os.path.join(GV, k + "-iss.svg"))
    panels.append(f'<div class="af-plate" id="af-{k}" hidden>{plate}</div>')
    panels.append(f'<div class="lat" id="lat-{k}" hidden>{lat}</div>')

nav = []
for gk, gtitle in GROUPS:
    nav.append(f'<p class="group">{gtitle}</p>')
    for k in ORDER:
        if META[k][1] != gk:
            continue
        name, _, _, tag = META[k]
        m = data[k]["_meta"]
        sig = f"({m['A']},{m['R']},{m['P']},{m['C']})"
        nav.append(f'<button class="spec" data-k="{k}" title="{tag}">'
                   f'{name} <span class="sig">{sig}</span></button>')

taglines = {k: META[k][3] for k in ORDER}
names = {k: META[k][0] for k in ORDER}

html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app-template.html")).read()
html = (html.replace("@@NAV@@", "\n".join(nav))
            .replace("@@PANELS@@", "\n".join(panels))
            .replace("@@DATA@@", json.dumps(data))
            .replace("@@NAMES@@", json.dumps(names))
            .replace("@@TAGLINES@@", json.dumps(taglines)))
out = os.path.join(REPO, "docs", "iss-explorer.html")
full = ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>ISS Explorer</title></head><body>'
        + html[html.index("<style"):] + "</body></html>")
open(out, "w").write(full)
print(out, len(full), "bytes")
