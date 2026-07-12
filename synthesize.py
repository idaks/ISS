#!/usr/bin/env python3
"""Exhaustive synthesis of minimal AFs exhibiting ISS phenomena.

Searches all digraphs (self-loops allowed) on n <= N nodes, up to isomorphism,
ordered lexicographically by (|A|, |R|); reports the minimal witnesses of:
  HYDRA          some single deletion strictly increases |Pref|
  PHOENIX        some extension dies and is reborn along a deletion chain
  CHAM-SKEP      some argument's skeptical acceptance is re-entrant
  SHADOW         extension-equivalent states with divergent one-step futures

Run: python3 synthesize.py [maxN]   (default 3)
"""
import sys
from itertools import combinations, permutations, product
from iss_explore import ISS


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def afs_up_to_iso(n, max_m=None):
    pairs = [(x, y) for x in range(n) for y in range(n)]
    seen = set()
    top = len(pairs) if max_m is None else max_m
    for m in range(0, top + 1):
        for edges in combinations(pairs, m):
            c = canonical(n, edges)
            if c in seen:
                continue
            seen.add(c)
            yield edges


def main():
    maxN = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    targets = ["HYDRA", "PHOENIX", "CHAM-SKEP", "SHADOW"]
    found = {}
    for n in range(1, maxN + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        max_m = 6 if n >= 4 else None      # keep n=4 sweep tractable
        for edges in afs_up_to_iso(n, max_m):
            if len(found) == len(targets):
                break
            named = tuple((args[x], args[y]) for (x, y) in edges)
            iss = ISS("syn", args, named)
            checks = {
                "HYDRA": lambda: bool(iss.hydra_edges()),
                "PHOENIX": lambda: bool(iss.phoenix()),
                "CHAM-SKEP": lambda: any(s for s, c in iss.chameleon().values()),
                "SHADOW": lambda: bool(iss.shadow_pairs()),
            }
            for t in targets:
                if t not in found and checks[t]():
                    found[t] = (n, len(edges), named)
                    print(f"{t:10s} minimal at |A|={n} |R|={len(edges)}: {named}")
        for t in targets:
            if t not in found:
                print(f"{t:10s} -- no witness with |A|<={n}"
                      + (f" (|R|<={max_m})" if max_m else ""))
    print("\nSummary (lexicographic (|A|,|R|) minimality, self-loops allowed):")
    for t in targets:
        if t in found:
            n, m, e = found[t]
            print(f"  {t}: ({n},{m})  {e}")


if __name__ == "__main__":
    main()
