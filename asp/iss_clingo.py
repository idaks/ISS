#!/usr/bin/env python3
"""Independent clingo-based verification of the ISS prototype.

Swaps the pure-Python semantics kernels (preferred, grounded) of
iss_explore.py for ASP encodings solved by clingo, then re-runs the
same lattice sweeps: identical detector logic, independent solver.

  grounded.lp    monotone (positive) encoding; least model = grounded
  preferred.lp   admissible-set guess; subset-maximal answer sets
                 enumerated with --heuristic=Domain --enum-mode=domRec

Usage (from repo root):
  PYTHONPATH=. python3 asp/iss_clingo.py --check      # kernel parity, all lattice states
  PYTHONPATH=. python3 asp/iss_clingo.py --atlas      # atlas report, clingo kernels
  PYTHONPATH=. python3 asp/iss_clingo.py --synth [N]  # specimen search, clingo kernels

Requires the clingo Python module (pip install clingo).
"""
import sys
import os
from functools import lru_cache
from itertools import combinations

import clingo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import iss_explore

GROUNDED_LP = open(os.path.join(HERE, "grounded.lp")).read()
PREFERRED_LP = open(os.path.join(HERE, "preferred.lp")).read()


def _facts(args, attacks):
    return ("".join(f"arg({a})." for a in sorted(args))
            + "".join(f"att({x},{y})." for x, y in sorted(attacks)))


@lru_cache(maxsize=None)
def asp_grounded(args, attacks):
    """Grounded labeling {arg: I|O|U} via the monotone encoding."""
    ctl = clingo.Control(["1"], logger=lambda *a: None)
    ctl.add("base", [], GROUNDED_LP + _facts(args, attacks))
    ctl.ground([("base", [])])
    lab = {}
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            for s in model.symbols(shown=True):
                lab[s.arguments[0].name] = \
                    {"in": "I", "out": "O", "undec": "U"}[s.arguments[1].name]
    return lab


@lru_cache(maxsize=None)
def asp_preferred(args, attacks):
    """Preferred extensions as frozenset of frozensets, via domRec."""
    ctl = clingo.Control(["0", "--heuristic=Domain", "--enum-mode=domRec"],
                         logger=lambda *a: None)
    ctl.add("base", [], PREFERRED_LP + _facts(args, attacks))
    ctl.ground([("base", [])])
    exts = set()
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            exts.add(frozenset(s.arguments[0].name
                               for s in model.symbols(shown=True)))
    return frozenset(exts)


def check():
    """State-by-state kernel parity over the full suspension lattice
    of every built-in atlas specimen."""
    total = mismatches = 0
    for name, args, attacks in iss_explore.ATLAS:
        for r in range(len(attacks) + 1):
            for cut in combinations(attacks, r):
                rem = tuple(sorted(set(attacks) - set(cut)))
                total += 1
                py_p = iss_explore.preferred(args, frozenset(rem))
                py_g = iss_explore.grounded(args, frozenset(rem))
                as_p = asp_preferred(args, rem)
                as_g = asp_grounded(args, rem)
                if py_p != as_p or py_g != as_g:
                    mismatches += 1
                    print(f"MISMATCH {name} cut={cut}: "
                          f"py_pref={py_p} asp_pref={as_p} "
                          f"py_grd={py_g} asp_grd={as_g}")
        print(f"  {name}: all states checked")
    print(f"kernel parity: {total} lattice states, {mismatches} mismatches")
    return mismatches


def patch():
    """Route the prototype's kernels through clingo."""
    iss_explore.preferred = lambda a, r: asp_preferred(tuple(a), tuple(sorted(r)))
    iss_explore.grounded = lambda a, r: asp_grounded(tuple(a), tuple(sorted(r)))


def main():
    if "--check" in sys.argv:
        sys.exit(1 if check() else 0)
    if "--atlas" in sys.argv:
        patch()
        for name, args, attacks in iss_explore.ATLAS:
            iss_explore.ISS(name + " [clingo]", args, attacks).report()
        return
    if "--synth" in sys.argv:
        patch()
        import synthesize
        i = sys.argv.index("--synth")
        sys.argv = [sys.argv[0]] + sys.argv[i + 1:i + 2]
        synthesize.main()
        return
    print(__doc__)


if __name__ == "__main__":
    main()
