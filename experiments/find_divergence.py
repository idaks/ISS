#!/usr/bin/env python3
"""Wanted poster: the smallest AF (up to isomorphism, (|A|,|R|)-lex order,
self-loop-free and with self-loops) where a SUBSET-minimal preferred-critical
attack set is NOT CARDINALITY-minimal.

A set D <= R is pref-critical if gr(F - D) is a preferred extension of the
ORIGINAL F (the sigma-critical sets of the GE paper, sigma = preferred).
Divergence: exists subset-minimal D with |D| > min |D'| over all critical D'.
Per-solution variant: same, but fixing the target extension S_i.
"""
from itertools import combinations
from synthesize import afs_up_to_iso
from iss_explore import ISS


def critical_sets(iss):
    """All D with gr(F-D) in pref(F) (as sets), plus the grounded target."""
    orig = iss.pref(frozenset())
    out = []
    for D in iss.states:
        g = iss.grounded_ext(D) if hasattr(iss, "grounded_ext") else None
        if g is None:
            lab = iss._grd[D]
            g = frozenset(a for a in iss.args if lab[a] == "I")
            und = any(lab[a] == "U" for a in iss.args)
            if und:
                continue          # grounded not fully decided -> not a grounding
        if g in orig:
            out.append((D, g))
    return out


def subset_minimal(sets):
    return [D for D in sets if not any(E < D for E in sets)]


def check(iss):
    crit = critical_sets(iss)
    if not crit:
        return None
    # global variant (any target solution)
    allD = [D for D, _ in crit]
    smin = subset_minimal(allD)
    kmin = min(len(D) for D in allD)
    glob = [D for D in smin if len(D) > kmin]
    # per-solution variant
    per = []
    for S in set(g for _, g in crit):
        Ds = [D for D, g in crit if g == S]
        sm = subset_minimal(Ds)
        k = min(len(D) for D in Ds)
        per += [(S, D) for D in sm if len(D) > k]
    return glob, per


def hunt(allow_self_loops):
    for n in range(1, 5):
        args = tuple(chr(ord("a") + i) for i in range(n))
        max_m = 7 if n >= 4 else None
        for edges in afs_up_to_iso(n, max_m):
            if not allow_self_loops and any(x == y for x, y in edges):
                continue
            named = tuple((args[x], args[y]) for (x, y) in edges)
            iss = ISS("syn", args, named)
            r = check(iss)
            if r is None:
                continue
            glob, per = r
            if per:
                return n, len(edges), named, glob, per
    return None


for tag, self_loops in [("self-loop-free", False), ("with self-attacks", True)]:
    r = hunt(self_loops)
    if r:
        n, m, edges, glob, per = r
        print(f"{tag}: minimal witness ({n},{m}): {edges}")
        print(f"  global divergence: {glob}")
        for S, D in per:
            print(f"  per-solution: target {sorted(S)} has subset-minimal critical set "
                  f"{sorted(edges[i] for i in D)} (size {len(D)})")
    else:
        print(f"{tag}: no witness in search region")
