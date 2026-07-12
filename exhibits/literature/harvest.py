#!/usr/bin/env python3
"""The literature cage: example AFs harvested from argumentation papers,
with provenance (where each appears, what it is used for). Renders each
AF as a plate (grounded labels + attack types via the clingo kernels)
and scans it with the ISS phenomenon detectors.

Run from repo root:
  PYTHONPATH=.:asp python3 exhibits/literature/harvest.py
Writes exhibits/literature/<slug>.{gv,svg} and prints the detector scan
(pasted into examples.org).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "asp")]
import iss_clingo
import iss_explore
from make_gv import gv

iss_clingo.patch()

# slug, source, args, attacks
EXAMPLES = [
    ("dung-negotiation", "Dung 1995, Ex. 1/3/8/21",
     ("i1", "i2", "a"), (("i1", "a"), ("a", "i1"), ("i2", "a"))),
    ("dung-nixon", "Dung 1995, Ex. 9/22",
     ("a", "b"), (("a", "b"), ("b", "a"))),
    ("dung-self-attack", "Dung 1995, Lem. 15",
     ("a",), (("a", "a"),)),
    ("dung-dispute-chain", "Dung 1995, Sec. 2.3",
     ("a0", "a1", "a2", "a3"),
     (("a1", "a0"), ("a2", "a1"), ("a3", "a2"))),
    ("boella-3cycle-reinstate", "Boella et al. 2009, Prop. 2",
     ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "b"))),
    ("boella-floating-defeat", "Boella et al. 2009, Lem. 2",
     ("a", "b", "c", "d"),
     (("a", "b"), ("b", "a"), ("a", "c"), ("b", "c"), ("c", "d"))),
    ("boella-cascade", "Boella et al. 2009, Prop. 2",
     ("a", "b", "c", "d", "e"),
     (("a", "b"), ("b", "c"), ("c", "b"), ("c", "d"), ("d", "c"), ("b", "e"))),
    ("dm-seven-chain", "Doutre & Mailly 2018, Ex. 1/7",
     ("a1", "a2", "a3", "a4", "a5", "a6", "a7"),
     (("a1", "a2"), ("a2", "a3"), ("a3", "a4"), ("a4", "a3"),
      ("a4", "a5"), ("a5", "a6"), ("a6", "a7"), ("a7", "a5"))),
    ("dm-enforcement", "Doutre & Mailly 2018, Ex. 5/6",
     ("a1", "a2", "a3", "a4"),
     (("a1", "a3"), ("a1", "a2"), ("a2", "a4"), ("a3", "a4"))),
    ("baum-running", "Baumeister et al. 2021, Ex. 1/3/4",
     ("a", "b", "c", "d", "e", "f", "g"),
     (("a", "b"), ("b", "c"), ("c", "b"), ("c", "e"), ("d", "c"),
      ("d", "f"), ("e", "d"), ("f", "d"), ("g", "e"), ("g", "g"))),
    ("sag-winmove", "Bowers, Xia & Ludäscher 2024, Fig. 1/2",
     ("a", "b", "c", "d", "e", "f", "g", "h", "k", "l", "m", "n", "o"),
     (("b", "a"), ("c", "a"), ("o", "a"), ("l", "k"), ("d", "c"),
      ("e", "c"), ("e", "l"), ("m", "l"), ("e", "d"), ("d", "e"),
      ("m", "e"), ("e", "m"), ("f", "d"), ("g", "d"), ("d", "g"),
      ("h", "e"), ("n", "m"), ("m", "n"))),
]


def scan(args, attacks):
    """One-line ISS phenomenon scan (detectors of iss_explore)."""
    if len(attacks) > 10:
        return "skipped (|R| too large for sweep)"
    iss = iss_explore.ISS("scan", args, attacks)
    found = []
    if iss.hydra_edges():
        found.append("Hydra")
    amp = iss.max_amplification()[0]
    found.append(f"Domino {amp}/{len(args)}")
    if iss.shadow_pairs():
        found.append("Shadow")
    if iss.phoenix():
        found.append("Phoenix")
    ch = iss.chameleon()
    if any(s for s, c in ch.values()):
        found.append("Chameleon(skep)")
    elif ch:
        found.append("Chameleon(cred)")
    comps = iss.plateaus()
    found.append(f"plateau compression {2**iss.m/len(comps):.1f}x")
    return ", ".join(found)


def main():
    for slug, src, args, attacks in EXAMPLES:
        base = os.path.join(HERE, slug)
        open(base + ".gv", "w").write(gv(slug, args, attacks))
        subprocess.run(["dot", "-Tsvg", base + ".gv", "-o", base + ".svg"],
                       check=True)
        print(f"{slug}  [{src}]\n  ISS scan: {scan(args, attacks)}")


if __name__ == "__main__":
    main()
