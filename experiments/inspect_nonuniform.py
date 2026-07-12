#!/usr/bin/env python3
"""Inspect the minimal non-uniform cardinality witness in detail."""
from iss_explore import ISS
from lattice_questions import (grounded_ext, critical_sets, minimal_elements,
                                fmt_solset)

# The minimal witness: a→b, a→c, b→a, b→d, c→a, d→c
args = ("a", "b", "c", "d")
attacks = (("a", "b"), ("a", "c"), ("b", "a"), ("b", "d"), ("c", "a"), ("d", "c"))

iss = ISS("non-uniform-witness", args, attacks)
iss.report()

print("\n--- Full ISS ---")
for D in sorted(iss.states, key=lambda d: (len(d), sorted(d))):
    ge = grounded_ext(iss, D)
    pref = iss.pref(D)
    lab = iss._grd[D]
    labstr = "".join(lab[a] for a in args)
    print(f"  {iss.dstr(D):40s}  pref={{{fmt_solset(pref)}}}  "
          f"gr={set(ge) if ge else '{}'}  lab={labstr}")

print("\n--- Critical sets for each original preferred extension ---")
pref0 = iss.pref(frozenset())
for E in sorted(pref0, key=lambda e: sorted(e)):
    csets = critical_sets(iss, E)
    mins = minimal_elements(csets)
    print(f"\n  Target {set(E)}:")
    print(f"    All critical sets ({len(csets)}):")
    for d in sorted(csets, key=lambda x: (len(x), sorted(x))):
        print(f"      {iss.dstr(d)}")
    print(f"    Minimal critical sets ({len(mins)}):")
    for d in mins:
        print(f"      size {len(d)}: {iss.dstr(d)}")

print("\n--- Verification of the non-uniform finding ---")
print("AF: a→b, a→c, b→a, b→d, c→a, d→c")
print("Target: {b, c}")
print()

D1 = frozenset({0})  # {a→b}
D2 = frozenset({1, 5})  # {a→c, d→c}
print(f"Critical set 1: suspend {{a→b}} (size 1)")
print(f"  Remaining attacks: a→c, b→a, b→d, c→a, d→c")
print(f"  gr(F - D1) = {set(grounded_ext(iss, D1))}")
print(f"  pref(F - D1) = {{{fmt_solset(iss.pref(D1))}}}")
print()
print(f"Critical set 2: suspend {{a→c, d→c}} (size 2)")
print(f"  Remaining attacks: a→b, b→a, b→d, c→a")
print(f"  gr(F - D2) = {set(grounded_ext(iss, D2))}")
print(f"  pref(F - D2) = {{{fmt_solset(iss.pref(D2))}}}")
