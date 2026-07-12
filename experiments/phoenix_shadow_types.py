#!/usr/bin/env python3
"""Search for Phoenix via U-type-only paths and Shadow with various attack types.

Q1: Can Phoenix occur via U-type cuts only?
Q2: Can Shadow occur with any mix of attack types (S-type, U-type, failed, blunder)?
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS, grounded


def attack_type(iss, D, edge_idx):
    """Classify attack edge_idx at state D by grounded labels of source/target."""
    e = iss.edge[edge_idx]
    src, tgt = e
    lab = iss._grd[D]
    sl, tl = lab[src], lab[tgt]

    if sl == "I" and tl == "O":
        # S-type. Check singleton: is src the only IN attacker of tgt?
        rem_attacks = [iss.edge[j] for j in range(iss.m) if j not in D and j != edge_idx]
        other_in_attackers = [x for (x, y) in rem_attacks
                              if y == tgt and lab[x] == "I"]
        return "S-singleton" if len(other_in_attackers) == 0 else "S-multi"
    elif sl == "O":
        return "failed"
    elif sl == "U" and tl == "U":
        # U-type. Check singleton: is src the only UNDEC attacker of tgt?
        rem_attacks = [iss.edge[j] for j in range(iss.m) if j not in D and j != edge_idx]
        other_undec_attackers = [x for (x, y) in rem_attacks
                                 if y == tgt and lab[x] == "U"]
        return "U-singleton" if len(other_undec_attackers) == 0 else "U-non-singleton"
    elif sl == "U" and tl == "O":
        return "blunder"
    elif sl == "I" and tl == "I":
        return "impossible-II"
    elif sl == "I" and tl == "U":
        return "impossible-IU"
    elif sl == "U" and tl == "I":
        return "impossible-UI"
    else:
        return f"other-{sl}-{tl}"


def is_u_type(atype):
    return atype in ("U-singleton", "U-non-singleton")


def is_s_type(atype):
    return atype in ("S-singleton", "S-multi")


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def search_phoenix_utype(max_n=5, max_m_for_large=8):
    """Search for Phoenix where the witnessing chain D1 < D2 < D3 uses only U-type cuts."""
    print("=" * 60)
    print("Q1: Can Phoenix occur via U-type-only paths?")
    print("=" * 60)

    found_any_phoenix = False
    found_utype_phoenix = False
    found_u_nonsing_phoenix = False

    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        max_m = max_m_for_large if n >= 4 else len(pairs)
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

                # Check for Phoenix
                ph = iss.phoenix()
                if not ph:
                    continue
                found_any_phoenix = True

                # For each Phoenix extension, find a witnessing chain and classify edges
                all_ext = set().union(*(iss.pref(D) for D in iss.states))
                for E in all_ext:
                    # Find D1 < D2 < D3 with E in, E out, E in
                    for D2 in iss.states:
                        if E in iss.pref(D2):
                            continue
                        # Check if some subset has E and some superset has E
                        for D1 in iss.states:
                            if not (D1 < D2) or E not in iss.pref(D1):
                                continue
                            for D3 in iss.states:
                                if not (D2 < D3) or E not in iss.pref(D3):
                                    continue

                                # Found a Phoenix chain D1 < D2 < D3
                                # Classify all edges along a shortest path D1 -> D2 -> D3
                                # The edges are exactly the elements of D2\D1 and D3\D2
                                edges_d1_d2 = D2 - D1
                                edges_d2_d3 = D3 - D2

                                # Classify each edge at the state where it's applied
                                # We need to classify along a path, but order matters.
                                # For simplicity, check if ALL edges in D2\D1 are U-type
                                # at D1, and all edges in D3\D2 are U-type at D2.
                                # This is conservative (the actual path might re-type edges).

                                # More precise: walk the path one edge at a time
                                all_utype = True
                                all_u_nonsing = True
                                path_types = []

                                # Walk D1 -> D2
                                current = D1
                                for idx in sorted(edges_d1_d2):
                                    atype = attack_type(iss, current, idx)
                                    path_types.append((idx, atype, "D1->D2"))
                                    if not is_u_type(atype):
                                        all_utype = False
                                    if atype != "U-non-singleton":
                                        all_u_nonsing = False
                                    current = current | {idx}

                                # Walk D2 -> D3
                                current = D2
                                for idx in sorted(edges_d2_d3):
                                    atype = attack_type(iss, current, idx)
                                    path_types.append((idx, atype, "D2->D3"))
                                    if not is_u_type(atype):
                                        all_utype = False
                                    if atype != "U-non-singleton":
                                        all_u_nonsing = False
                                    current = current | {idx}

                                if all_utype and not found_utype_phoenix:
                                    found_utype_phoenix = True
                                    print(f"\n  FOUND U-type-only Phoenix!")
                                    print(f"  AF: |A|={n}, |R|={m}, attacks={named}")
                                    print(f"  Extension E = {set(E)}")
                                    print(f"  D1 = {iss.dstr(D1)}, pref = {{{fmt_pref(iss.pref(D1))}}}")
                                    print(f"  D2 = {iss.dstr(D2)}, pref = {{{fmt_pref(iss.pref(D2))}}}")
                                    print(f"  D3 = {iss.dstr(D3)}, pref = {{{fmt_pref(iss.pref(D3))}}}")
                                    print(f"  Path edge types:")
                                    for idx, atype, seg in path_types:
                                        print(f"    {seg}: cut {iss.edge[idx][0]}>{iss.edge[idx][1]} = {atype}")

                                if all_u_nonsing and not found_u_nonsing_phoenix:
                                    found_u_nonsing_phoenix = True
                                    print(f"\n  FOUND U-non-singleton-only Phoenix!")
                                    print(f"  AF: |A|={n}, |R|={m}, attacks={named}")
                                    print(f"  Extension E = {set(E)}")
                                    print(f"  D1 = {iss.dstr(D1)}")
                                    print(f"  D2 = {iss.dstr(D2)}")
                                    print(f"  D3 = {iss.dstr(D3)}")
                                    for idx, atype, seg in path_types:
                                        print(f"    {seg}: cut {iss.edge[idx][0]}>{iss.edge[idx][1]} = {atype}")

                                if found_utype_phoenix and found_u_nonsing_phoenix:
                                    break
                            if found_utype_phoenix and found_u_nonsing_phoenix:
                                break
                        if found_utype_phoenix and found_u_nonsing_phoenix:
                            break

        print(f"  |A|={n}: checked {count} non-iso AFs")

    if not found_utype_phoenix:
        print(f"\n  NO U-type-only Phoenix found in search region.")
    if found_any_phoenix and not found_utype_phoenix:
        print(f"  All Phoenix witnesses required at least one S-type cut.")
    return found_utype_phoenix


def search_shadow_types(max_n=5, max_m_for_large=8):
    """Search for Shadow pairs where the diverging edge has various attack types."""
    print("\n" + "=" * 60)
    print("Q2: Shadow with various attack types for the diverging edge")
    print("=" * 60)

    targets = {
        "U-type at both": None,     # e is U-type at D1 and D2
        "S-type at both": None,     # e is S-type at D1 and D2
        "mixed (U at one, S at other)": None,
        "failed at both": None,
        "blunder at both": None,
    }

    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        max_m = max_m_for_large if n >= 4 else len(pairs)
        seen = set()
        count = 0
        for m_val in range(0, min(max_m, len(pairs)) + 1):
            for edges in combinations(pairs, m_val):
                c = canonical(n, edges)
                if c in seen:
                    continue
                seen.add(c)
                count += 1
                named = tuple((args[x], args[y]) for (x, y) in edges)
                iss = ISS("", args, named)

                # Find shadow pairs
                groups = {}
                for D in iss.states:
                    groups.setdefault(iss.pref(D), []).append(D)

                for fib, Ds in groups.items():
                    for D1, D2 in combinations(Ds, 2):
                        for i in range(iss.m):
                            if i in D1 or i in D2:
                                continue
                            if iss.pref(D1 | {i}) != iss.pref(D2 | {i}):
                                t1 = attack_type(iss, D1, i)
                                t2 = attack_type(iss, D2, i)

                                key = None
                                if is_u_type(t1) and is_u_type(t2):
                                    key = "U-type at both"
                                elif is_s_type(t1) and is_s_type(t2):
                                    key = "S-type at both"
                                elif (is_u_type(t1) and is_s_type(t2)) or (is_s_type(t1) and is_u_type(t2)):
                                    key = "mixed (U at one, S at other)"
                                elif t1 == "failed" and t2 == "failed":
                                    key = "failed at both"
                                elif t1 == "blunder" and t2 == "blunder":
                                    key = "blunder at both"
                                elif t1 == "failed" or t2 == "failed":
                                    if key is None:
                                        pass  # mixed with failed
                                elif t1 == "blunder" or t2 == "blunder":
                                    if key is None:
                                        pass  # mixed with blunder

                                if key and targets[key] is None:
                                    targets[key] = (n, m_val, named, D1, D2, i, t1, t2)
                                    print(f"\n  FOUND Shadow with {key}:")
                                    print(f"  AF: |A|={n}, |R|={m_val}, attacks={named}")
                                    print(f"  D1 = {iss.dstr(D1)}, pref = {{{fmt_pref(iss.pref(D1))}}}")
                                    print(f"  D2 = {iss.dstr(D2)}, pref = {{{fmt_pref(iss.pref(D2))}}}")
                                    print(f"  Diverging edge: {iss.edge[i][0]}>{iss.edge[i][1]}")
                                    print(f"    type at D1: {t1}")
                                    print(f"    type at D2: {t2}")
                                    print(f"  After cut at D1: pref = {{{fmt_pref(iss.pref(D1 | {i}))}}}")
                                    print(f"  After cut at D2: pref = {{{fmt_pref(iss.pref(D2 | {i}))}}}")

                                if all(v is not None for v in targets.values()):
                                    break
                        if all(v is not None for v in targets.values()):
                            break
                    if all(v is not None for v in targets.values()):
                        break

        print(f"  |A|={n}: checked {count} non-iso AFs")
        if all(v is not None for v in targets.values()):
            break

    print("\n  Summary:")
    for key, val in targets.items():
        print(f"    {key}: {'FOUND' if val else 'NOT FOUND'}")

    return targets


def fmt_pref(pref):
    return ", ".join("{" + ",".join(sorted(e)) + "}" for e in
                     sorted(pref, key=lambda e: sorted(e)))


if __name__ == "__main__":
    search_phoenix_utype(max_n=5, max_m_for_large=8)
    search_shadow_types(max_n=5, max_m_for_large=8)
