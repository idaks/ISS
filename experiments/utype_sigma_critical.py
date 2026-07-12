#!/usr/bin/env python3
"""Test whether exhausting U-type singleton cuts always reaches a σ-critical state.

For each AF (self-loop-free, |A|<=5, |R|<=8), try ALL possible orderings
of greedy U-type singleton application and check whether every ordering
reaches a state where gr(F-D) is a preferred extension of F.
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS, preferred, grounded, admissible


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def grounded_ext(args, attacks):
    lab = grounded(args, attacks)
    return frozenset(a for a in args if lab[a] == "I")


def get_utype_singletons(args, attacks):
    """Find all U-type singleton edges: UNDEC->UNDEC where target has
    exactly one UNDEC attacker."""
    lab = grounded(args, attacks)
    undec = {a for a in args if lab[a] == "U"}
    result = []
    for (u, v) in attacks:
        if u in undec and v in undec:
            undec_attackers_of_v = sum(1 for (x, y) in attacks
                                       if y == v and x in undec)
            if undec_attackers_of_v == 1:
                result.append((u, v))
    return result


def apply_utype_greedy(args, attacks_orig, order_fn=None):
    """Apply U-type singleton cuts greedily until none remain.
    order_fn: given list of available cuts, return one to apply.
    Returns the final set of suspended attacks."""
    attacks = set(attacks_orig)
    suspended = set()
    while True:
        available = get_utype_singletons(args, tuple(sorted(attacks)))
        if not available:
            break
        if order_fn:
            choice = order_fn(available)
        else:
            choice = available[0]
        attacks.discard(choice)
        suspended.add(choice)
    return frozenset(suspended)


def all_utype_orderings(args, attacks_orig, max_orderings=1000):
    """Try multiple orderings of U-type singleton application.
    Returns set of (final_suspended_set, final_grounded_ext) pairs."""
    results = set()

    def explore(attacks, suspended, depth=0):
        if len(results) > max_orderings:
            return
        available = get_utype_singletons(args, tuple(sorted(attacks)))
        if not available:
            gr_ext = grounded_ext(args, tuple(sorted(attacks)))
            results.add((frozenset(suspended), gr_ext))
            return
        for choice in available:
            new_attacks = attacks - {choice}
            new_suspended = suspended | {choice}
            explore(new_attacks, new_suspended, depth + 1)

    explore(set(attacks_orig), set())
    return results


def main():
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    max_m = int(sys.argv[2]) if len(sys.argv) > 2 else 7

    total_afs = 0
    afs_with_undec = 0
    afs_tested = 0
    all_sigma_critical = 0
    failures = []

    for n in range(2, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        m_limit = min(max_m, len(pairs))
        seen = set()

        for m in range(1, m_limit + 1):
            for edges in combinations(pairs, m):
                c = canonical(n, edges)
                if c in seen:
                    continue
                seen.add(c)
                total_afs += 1

                named = tuple((args[x], args[y]) for (x, y) in edges)

                # Check if there are any UNDEC arguments
                lab = grounded(args, named)
                if not any(lab[a] == "U" for a in args):
                    continue
                afs_with_undec += 1

                # Check if any U-type singletons exist
                utype = get_utype_singletons(args, named)
                if not utype:
                    continue
                afs_tested += 1

                # Get preferred extensions of original AF
                pref_orig = preferred(args, named)

                # Try all orderings
                results = all_utype_orderings(args, named)

                is_all_critical = True
                for susp, gr_ext in results:
                    if gr_ext not in pref_orig:
                        is_all_critical = False
                        failures.append({
                            'n': n, 'm': m,
                            'af': named,
                            'suspended': susp,
                            'gr_ext': gr_ext,
                            'pref_orig': pref_orig,
                        })
                        break

                if is_all_critical:
                    all_sigma_critical += 1

        print(f"|A|={n}: {total_afs} AFs total, {afs_with_undec} with UNDEC, "
              f"{afs_tested} with U-type singletons, "
              f"{all_sigma_critical} all-σ-critical, "
              f"{len(failures)} failures so far")

    print(f"\n{'='*60}")
    print(f"TOTAL: {total_afs} AFs, {afs_tested} tested, "
          f"{all_sigma_critical} all-σ-critical, {len(failures)} FAILURES")

    if failures:
        print(f"\nFAILURES FOUND:")
        for f in failures[:5]:
            print(f"  AF ({f['n']},{f['m']}): {f['af']}")
            print(f"    Suspended: {f['suspended']}")
            print(f"    gr(F-D) = {f['gr_ext']}")
            print(f"    pr(F) = {f['pref_orig']}")
            print(f"    gr(F-D) in pr(F)? {f['gr_ext'] in f['pref_orig']}")
    else:
        print(f"\nNO FAILURES: U* always reaches σ-critical in search space.")


if __name__ == "__main__":
    main()
