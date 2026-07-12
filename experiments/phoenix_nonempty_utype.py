#!/usr/bin/env python3
"""Search for Phoenix via U-type-only where the Phoenix extension is non-empty."""
from itertools import combinations, permutations
from iss_explore import ISS


def attack_type_simple(iss, D, edge_idx):
    e = iss.edge[edge_idx]
    lab = iss._grd[D]
    sl, tl = lab[e[0]], lab[e[1]]
    if sl == "U" and tl == "U":
        return "U"
    elif sl == "I" and tl == "O":
        return "S"
    elif sl == "O":
        return "failed"
    elif sl == "U" and tl == "O":
        return "blunder"
    return "other"


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def fmt_pref(pref):
    return ", ".join("{" + ",".join(sorted(e)) + "}" for e in
                     sorted(pref, key=lambda e: sorted(e)))


for n in range(1, 6):
    args = tuple(chr(ord("a") + i) for i in range(n))
    pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
    max_m = 8 if n >= 4 else len(pairs)
    seen = set()
    count = 0
    for m in range(0, min(max_m, len(pairs)) + 1):
        for edges in combinations(pairs, m):
            c = canonical(n, edges)
            if c in seen:
                continue
            seen.add(c)
            count += 1
            named = tuple((args[x], args[y]) for (x, y) in edges)
            iss = ISS("", args, named)

            all_ext = set().union(*(iss.pref(D) for D in iss.states))
            for E in all_ext:
                if len(E) == 0:
                    continue  # skip empty extension
                for D2 in iss.states:
                    if E in iss.pref(D2):
                        continue
                    for D1 in iss.states:
                        if not (D1 < D2) or E not in iss.pref(D1):
                            continue
                        for D3 in iss.states:
                            if not (D2 < D3) or E not in iss.pref(D3):
                                continue
                            # Check if path is all U-type
                            all_u = True
                            current = D1
                            for idx in sorted(D2 - D1):
                                if attack_type_simple(iss, current, idx) != "U":
                                    all_u = False
                                    break
                                current = current | {idx}
                            if not all_u:
                                continue
                            current = D2
                            for idx in sorted(D3 - D2):
                                if attack_type_simple(iss, current, idx) != "U":
                                    all_u = False
                                    break
                                current = current | {idx}
                            if all_u:
                                print(f"FOUND non-empty U-type Phoenix!")
                                print(f"AF: |A|={n}, |R|={m}, attacks={named}")
                                print(f"E = {set(E)}")
                                print(f"D1 = {iss.dstr(D1)}, pref = {{{fmt_pref(iss.pref(D1))}}}")
                                print(f"D2 = {iss.dstr(D2)}, pref = {{{fmt_pref(iss.pref(D2))}}}")
                                print(f"D3 = {iss.dstr(D3)}, pref = {{{fmt_pref(iss.pref(D3))}}}")
                                import sys; sys.exit(0)

    print(f"|A|={n}: checked {count}, no non-empty U-type Phoenix")

print("No non-empty U-type Phoenix found in search region.")
