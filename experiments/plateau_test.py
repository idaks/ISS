#!/usr/bin/env python3
"""Empirical test of the plateau-soundness conjecture (v2 Obs. 4 / v3 §6).

Conjecture: for the starred-only (reachability, S4-like) fragment --
formulas built from fiber-level facts and the reflexive-transitive
modality over deletions, with nesting -- extension equivalence is
adequate: states with equal fibers satisfy the same formulas; in
particular plateau contraction is sound.

Test: compute the coarsest partition of deletion states that is a
bisimulation for the reachability preorder D <= D' (superset), with
states labelled by their preferred fiber.  Partition refinement:
  block_0(D)   = fiber(D)
  block_i+1(D) = (block_i(D), { block_i(D') : D' >= D })
Fixpoint blocks = R*-bisimilarity classes (preorder => this converges).
Then check:
  PLATEAU  same-plateau pairs bisimilar?      (plateau contraction sound)
  EXT-EQ   same-fiber pairs bisimilar?        (stronger: global quotient)

Usage: python3 plateau_test.py <af-xray-json ...>   (or --atlas)
"""
import sys
from iss_explore import ISS, load_af, ATLAS


def upsets(iss):
    """For each state, the list of states covering it (one more deletion)."""
    cov = {D: [] for D in iss.states}
    for D in iss.states:
        for i in range(iss.m):
            if i not in D:
                cov[D].append(D | {i})
    return cov


def bisim_blocks(iss):
    cov = upsets(iss)
    block = {D: iss.pref(D) for D in iss.states}
    while True:
        # reachable block sets via DP from the top of the lattice down
        reach = {}
        for D in sorted(iss.states, key=len, reverse=True):
            s = {block[D]}
            for D2 in cov[D]:
                s |= reach[D2]
            reach[D] = frozenset(s)
        new = {D: (block[D], reach[D]) for D in iss.states}
        if len(set(new.values())) == len(set(block.values())):
            return new
        block = new


def test(iss):
    blocks = bisim_blocks(iss)
    ok_plateau, ok_exteq = True, True
    wit_p, wit_e = None, None
    for comp in iss.plateaus():
        comp = sorted(comp, key=len)
        b0 = blocks[comp[0]]
        for D in comp[1:]:
            if blocks[D] != b0:
                ok_plateau = False
                wit_p = wit_p or (comp[0], D)
    groups = {}
    for D in iss.states:
        groups.setdefault(iss.pref(D), []).append(D)
    for fib, Ds in groups.items():
        b0 = blocks[Ds[0]]
        for D in Ds[1:]:
            if blocks[D] != b0:
                ok_exteq = False
                wit_e = wit_e or (Ds[0], D)
    nb = len(set(blocks.values()))
    npl = len(iss.plateaus())
    nfib = len(groups)
    print(f"{iss.name:20s} states={len(iss.states):5d} bisim-blocks={nb:4d} "
          f"plateaus={npl:4d} fiber-classes={nfib:4d}  "
          f"plateau-sound={'YES' if ok_plateau else 'NO'}  "
          f"exteq-adequate={'YES' if ok_exteq else 'NO'}")
    if wit_p:
        a, b = wit_p
        print(f"   plateau counterexample: {iss.dstr(a)} vs {iss.dstr(b)}")
    if wit_e:
        a, b = wit_e
        print(f"   ext-eq counterexample:  {iss.dstr(a)} vs {iss.dstr(b)}")


def main():
    if "--atlas" in sys.argv:
        for name, args, attacks in ATLAS:
            test(ISS(name, args, attacks))
    for path in [p for p in sys.argv[1:] if p.endswith(".json")]:
        name, args, attacks = load_af(path)
        if len(attacks) > 13:
            print(f"{name:20s} SKIPPED (|R|={len(attacks)} too large)")
            continue
        test(ISS(name, args, attacks))


if __name__ == "__main__":
    main()
