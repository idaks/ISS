#!/usr/bin/env python3
"""Systematic commutativity test for ISS attack-type pairs.

For each of the 10 unordered type pairs (S/S, F/F, U/U, B/B, S/F, S/U,
S/B, F/U, F/B, U/B), test whether two edges of those types commute for
intermediate states (grounded labeling and preferred extensions).

Search: all self-loop-free AFs with |A| <= 4, |R| <= 6, up to isomorphism.
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS, grounded, preferred


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def classify_edge(edge, grd_lab):
    """Classify an attack (u,v) by grounded labels of u and v.
    Returns one of: 'S', 'F', 'U', 'B'."""
    u, v = edge
    lu, lv = grd_lab[u], grd_lab[v]
    if lu == 'I' and lv == 'O':
        return 'S'
    elif lu == 'O' and lv == 'I':
        return 'F'
    elif lu == 'U' and lv == 'U':
        return 'U'
    else:
        return 'B'


def afs_up_to_iso(max_n, max_m):
    """Generate all self-loop-free AFs up to isomorphism."""
    for n in range(1, max_n + 1):
        pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        seen = set()
        m_limit = min(max_m, len(pairs))
        for m in range(0, m_limit + 1):
            for edges in combinations(pairs, m):
                c = canonical(n, edges)
                if c in seen:
                    continue
                seen.add(c)
                args = tuple(chr(ord('a') + i) for i in range(n))
                named = tuple((args[x], args[y]) for (x, y) in edges)
                yield n, m, args, named


def run_commutativity_test(max_n=4, max_m=6):
    """Test commutativity for all type pairs."""
    # Track smallest counterexample for each (type_pair, dimension)
    # type_pair is a frozenset like frozenset({'S','F'}) or frozenset({'S','S'})
    # but since frozenset({'S','S'}) = frozenset({'S'}), use tuples sorted
    type_pairs = [
        ('S', 'S'), ('F', 'F'), ('U', 'U'), ('B', 'B'),
        ('B', 'F'), ('B', 'S'), ('B', 'U'),
        ('F', 'S'), ('F', 'U'), ('S', 'U'),
    ]

    # For each pair, track: first counterexample for grounded, first for preferred
    counterexamples_gr = {p: None for p in type_pairs}
    counterexamples_pr = {p: None for p in type_pairs}
    pair_tested = {p: 0 for p in type_pairs}

    af_count = 0
    for n, m, args, attacks in afs_up_to_iso(max_n, max_m):
        if m < 2:
            continue  # need at least 2 edges for a pair
        af_count += 1
        iss = ISS("test", args, attacks)

        for D in iss.states:
            # Find non-suspended edges and classify them
            remaining = [(i, iss.edge[i]) for i in range(iss.m) if i not in D]
            if len(remaining) < 2:
                continue

            grd = iss._grd[D]

            # Classify each remaining edge
            typed_edges = []
            for idx, edge in remaining:
                t = classify_edge(edge, grd)
                typed_edges.append((idx, edge, t))

            # For each pair of remaining edges
            for j in range(len(typed_edges)):
                for k in range(j + 1, len(typed_edges)):
                    idx1, edge1, t1 = typed_edges[j]
                    idx2, edge2, t2 = typed_edges[k]

                    # Determine the type pair (sorted for canonical form)
                    tp = tuple(sorted([t1, t2]))

                    if tp not in counterexamples_gr and tp not in counterexamples_pr:
                        continue  # not a pair we're tracking (shouldn't happen)

                    pair_tested[tp] = pair_tested.get(tp, 0) + 1

                    # Intermediate states
                    D1 = D | {idx1}  # after applying e1 first
                    D2 = D | {idx2}  # after applying e2 first

                    # Compare grounded labelings at intermediates
                    grd1 = iss._grd[D1]
                    grd2 = iss._grd[D2]
                    gr_differs = (grd1 != grd2)

                    # Compare preferred extensions at intermediates
                    pref1 = iss._pref[D1]
                    pref2 = iss._pref[D2]
                    pr_differs = (pref1 != pref2)

                    if gr_differs and counterexamples_gr[tp] is None:
                        counterexamples_gr[tp] = {
                            'af': attacks,
                            'args': args,
                            'n': n, 'm': m,
                            'state': D,
                            'e1': edge1, 'e1_type': t1, 'e1_idx': idx1,
                            'e2': edge2, 'e2_type': t2, 'e2_idx': idx2,
                            'grd_D': grd,
                            'grd_D1': grd1,
                            'grd_D2': grd2,
                            'pref_D1': pref1,
                            'pref_D2': pref2,
                        }

                    if pr_differs and counterexamples_pr[tp] is None:
                        counterexamples_pr[tp] = {
                            'af': attacks,
                            'args': args,
                            'n': n, 'm': m,
                            'state': D,
                            'e1': edge1, 'e1_type': t1, 'e1_idx': idx1,
                            'e2': edge2, 'e2_type': t2, 'e2_idx': idx2,
                            'grd_D': grd,
                            'grd_D1': grd1,
                            'grd_D2': grd2,
                            'pref_D1': pref1,
                            'pref_D2': pref2,
                        }

    return type_pairs, counterexamples_gr, counterexamples_pr, pair_tested, af_count


def fmt_lab(lab, args):
    return ''.join(lab[a] for a in args)


def fmt_pref(pref):
    return '{' + ', '.join('{' + ','.join(sorted(s)) + '}' for s in
                           sorted(pref, key=lambda s: sorted(s))) + '}'


def fmt_attacks(attacks):
    return ', '.join(f"{u}->{v}" for u, v in attacks)


def fmt_state(D, edges):
    if not D:
        return '{}'
    return '{' + ', '.join(f"{edges[i][0]}->{edges[i][1]}" for i in sorted(D)) + '}'


def main():
    print("Running commutativity test (|A|<=4, |R|<=6, self-loop-free)...")
    type_pairs, cex_gr, cex_pr, tested, af_count = run_commutativity_test()
    print(f"Searched {af_count} AFs.\n")

    print("=" * 70)
    print("COMMUTATIVITY MATRIX")
    print("=" * 70)
    print(f"{'Pair':<8} {'Grounded':<20} {'Preferred':<20} {'Tested'}")
    print("-" * 70)
    for tp in type_pairs:
        tp_str = f"{tp[0]}/{tp[1]}"
        gr_status = "FAILS" if cex_gr[tp] else "holds"
        pr_status = "FAILS" if cex_pr[tp] else "holds"
        print(f"{tp_str:<8} {gr_status:<20} {pr_status:<20} {tested[tp]}")

    print("\n" + "=" * 70)
    print("COUNTEREXAMPLES (smallest by |A|, |R|)")
    print("=" * 70)

    for tp in type_pairs:
        tp_str = f"{tp[0]}/{tp[1]}"
        for dim, cex_dict in [("grounded", cex_gr), ("preferred", cex_pr)]:
            cex = cex_dict[tp]
            if cex is None:
                continue
            print(f"\n--- {tp_str} {dim} ---")
            print(f"AF ({cex['n']},{cex['m']}): {fmt_attacks(cex['af'])}")
            edges = list(cex['af'])
            print(f"State D: {fmt_state(cex['state'], edges)}")
            print(f"  e1 = {cex['e1'][0]}->{cex['e1'][1]} (type {cex['e1_type']})")
            print(f"  e2 = {cex['e2'][0]}->{cex['e2'][1]} (type {cex['e2_type']})")
            print(f"  Grounded at D: {fmt_lab(cex['grd_D'], cex['args'])}")
            print(f"  After e1: gr={fmt_lab(cex['grd_D1'], cex['args'])}  "
                  f"pref={fmt_pref(cex['pref_D1'])}")
            print(f"  After e2: gr={fmt_lab(cex['grd_D2'], cex['args'])}  "
                  f"pref={fmt_pref(cex['pref_D2'])}")

    # Write org file
    write_org(type_pairs, cex_gr, cex_pr, tested, af_count)


def write_org(type_pairs, cex_gr, cex_pr, tested, af_count):
    path = "/home/bowers/git/SB-BL/COMMA26-workshops/ISS/latex/notes-SB-commutativity.org"
    with open(path, 'w') as f:
        f.write("#+TITLE: Commutativity Matrix for ISS Attack-Type Pairs\n")
        f.write("#+DATE: 2026-07-07\n\n")
        f.write(f"Search: {af_count} self-loop-free AFs, |A|<=4, |R|<=6, up to isomorphism.\n\n")

        f.write("* Summary Matrix\n\n")
        f.write("Commutativity of intermediate states: do e₁;e₂ and e₂;e₁ produce\n")
        f.write("the same intermediate grounded labeling / preferred extensions?\n")
        f.write("(Endpoints are always the same — same set of suspended attacks.)\n\n")

        f.write("| Pair | Grounded | Preferred | Pairs tested |\n")
        f.write("|------+----------+-----------+--------------|\n")
        for tp in type_pairs:
            tp_str = f"{tp[0]}/{tp[1]}"
            gr = "FAILS" if cex_gr[tp] else "holds"
            pr = "FAILS" if cex_pr[tp] else "holds"
            f.write(f"| {tp_str} | {gr} | {pr} | {tested[tp]} |\n")

        f.write("\n\n* Counterexamples\n\n")
        f.write("For each failing cell, the smallest counterexample found.\n\n")

        for tp in type_pairs:
            tp_str = f"{tp[0]}/{tp[1]}"
            for dim, cex_dict in [("grounded", cex_gr), ("preferred", cex_pr)]:
                cex = cex_dict[tp]
                if cex is None:
                    if not cex_dict[tp]:
                        f.write(f"** {tp_str} ({dim}): holds in search space\n\n")
                        # Add proof sketch for likely-provable cases
                        if tp in [('B', 'B'), ('F', 'F'), ('F', 'B')]:
                            f.write("Both edge types are solution-preserving (source OUT or target\n")
                            f.write("already decided). Neither changes the grounded labeling, so\n")
                            f.write("both intermediates have the same labeling as the original state.\n")
                            f.write("The preferred extensions are also unchanged at both intermediates.\n\n")
                        elif tp in [('B', 'B')] and dim == "preferred":
                            f.write("Both blunder edges leave solutions unchanged.\n\n")
                    continue

                f.write(f"** {tp_str} ({dim}): FAILS\n\n")
                edges = list(cex['af'])
                f.write(f"AF ({cex['n']},{cex['m']}): {fmt_attacks(cex['af'])}\n\n")
                f.write(f"State D = {fmt_state(cex['state'], edges)}\n\n")
                f.write(f"- e₁ = {cex['e1'][0]}→{cex['e1'][1]} (type {cex['e1_type']})\n")
                f.write(f"- e₂ = {cex['e2'][0]}→{cex['e2'][1]} (type {cex['e2_type']})\n\n")
                f.write(f"Grounded at D: {fmt_lab(cex['grd_D'], cex['args'])}\n\n")
                f.write(f"After e₁ first: gr={fmt_lab(cex['grd_D1'], cex['args'])}  "
                        f"pref={fmt_pref(cex['pref_D1'])}\n\n")
                f.write(f"After e₂ first: gr={fmt_lab(cex['grd_D2'], cex['args'])}  "
                        f"pref={fmt_pref(cex['pref_D2'])}\n\n")

        f.write("\n* Analysis\n\n")
        # Count results
        gr_fails = sum(1 for tp in type_pairs if cex_gr[tp])
        pr_fails = sum(1 for tp in type_pairs if cex_pr[tp])
        f.write(f"Grounded: {gr_fails}/10 pairs fail commutativity\n")
        f.write(f"Preferred: {pr_fails}/10 pairs fail commutativity\n\n")

        # Identify which pairs hold
        gr_holds = [tp for tp in type_pairs if not cex_gr[tp]]
        pr_holds = [tp for tp in type_pairs if not cex_pr[tp]]
        if gr_holds:
            f.write("Pairs that commute for grounded: " +
                    ", ".join(f"{t[0]}/{t[1]}" for t in gr_holds) + "\n")
        if pr_holds:
            f.write("Pairs that commute for preferred: " +
                    ", ".join(f"{t[0]}/{t[1]}" for t in pr_holds) + "\n")

    print(f"\nResults written to {path}")


if __name__ == "__main__":
    main()
