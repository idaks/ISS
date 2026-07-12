#!/usr/bin/env python3
"""Verify that F-type and B-type attacks are solution-preserving.

For every AF up to |A|=4, |R|<=6 (self-loop-free, up to isomorphism),
at every suspension state D, for every F-type or B-type edge e:
  check gr(F-D) == gr(F-(D+{e})) AND pr(F-D) == pr(F-(D+{e}))

Reports any counterexample.
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS, preferred, grounded


def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def classify_edge(gr_lab, x, y):
    """Classify attack (x,y) by grounded labels of x and y.
    Returns one of: 'S', 'F', 'U', 'B', or 'impossible'."""
    lx = gr_lab[x]
    ly = gr_lab[y]
    if lx == 'I' and ly == 'O':
        return 'S'
    elif lx == 'O' and ly == 'I':
        return 'F'
    elif lx == 'U' and ly == 'U':
        return 'U'
    elif (lx, ly) in [('O', 'O'), ('O', 'U'), ('U', 'O')]:
        return 'B'
    else:
        return 'impossible'


def main():
    max_n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    max_m = int(sys.argv[2]) if len(sys.argv) > 2 else 6

    total_checks = 0
    gr_fails = 0
    pr_fails = 0
    counterexamples = []

    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        seen = set()
        for m in range(0, min(max_m, len(pairs)) + 1):
            for edges in combinations(pairs, m):
                c = canonical(n, edges)
                if c in seen:
                    continue
                seen.add(c)
                named = tuple((args[x], args[y]) for (x, y) in edges)

                iss = ISS("test", args, named)

                for D in iss.states:
                    rem_attacks = tuple(
                        e for i, e in enumerate(iss.edge) if i not in D
                    )
                    gr_lab = iss._grd[D]

                    for i, e in enumerate(iss.edge):
                        if i in D:
                            continue
                        x, y = e
                        etype = classify_edge(gr_lab, x, y)

                        if etype not in ('F', 'B'):
                            continue

                        D2 = D | {i}

                        gr_same = (iss._grd[D] == iss._grd[D2])
                        pr_same = (iss._pref[D] == iss._pref[D2])

                        total_checks += 1

                        if not gr_same:
                            gr_fails += 1
                            counterexamples.append((
                                'GR', n, m, named,
                                iss.dstr(D), e, etype,
                                iss._grd[D], iss._grd[D2],
                                iss._pref[D], iss._pref[D2]
                            ))

                        if not pr_same:
                            pr_fails += 1
                            counterexamples.append((
                                'PR', n, m, named,
                                iss.dstr(D), e, etype,
                                iss._grd[D], iss._grd[D2],
                                iss._pref[D], iss._pref[D2]
                            ))

        print(f"|A|={n}: checked, {total_checks} total F/B checks so far, "
              f"{gr_fails} gr fails, {pr_fails} pr fails")

    print(f"\n=== SUMMARY ===")
    print(f"Total F/B edge checks: {total_checks}")
    print(f"Grounded failures: {gr_fails}")
    print(f"Preferred failures: {pr_fails}")

    if counterexamples:
        print(f"\n=== COUNTEREXAMPLES ({len(counterexamples)}) ===")
        for cx in counterexamples[:20]:
            kind, nn, mm, af, dstr, edge, etype, gr1, gr2, pr1, pr2 = cx
            print(f"\n{kind} FAIL: AF ({nn},{mm}) = {af}")
            print(f"  State D = {dstr}")
            print(f"  Edge {edge} is {etype}-type")
            print(f"  gr before: {gr1}")
            print(f"  gr after:  {gr2}")
            print(f"  pr before: {{{fmt(pr1)}}}")
            print(f"  pr after:  {{{fmt(pr2)}}}")
    else:
        print("\nNo counterexamples found. Lemma holds in the search space.")


def fmt(pref):
    return ", ".join("{" + ",".join(sorted(e)) + "}" for e in
                     sorted(pref, key=lambda e: sorted(e)))


if __name__ == "__main__":
    main()
