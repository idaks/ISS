#!/usr/bin/env python3
"""Verify the hand atlas of ISS_technote_v2.org (section 3) by brute force.

Preferred extensions = inclusion-maximal admissible sets; AFs are tiny,
so enumerate all subsets. Run: python3 check_atlas.py
"""
from itertools import combinations

def admissible(S, args, attacks):
    S = set(S)
    # conflict-free
    if any((x, y) in attacks for x in S for y in S):
        return False
    # every member defended against every attacker
    for a in S:
        for (x, y) in attacks:
            if y == a:  # x attacks a
                if not any((z, x) in attacks for z in S):
                    return False
    return True

def preferred(args, attacks):
    adm = [frozenset(c) for r in range(len(args) + 1)
           for c in combinations(args, r) if admissible(c, args, attacks)]
    return sorted((set(s) for s in adm
                   if not any(s < t for t in adm)),
                  key=lambda s: sorted(s))

def check(name, args, attacks, deletions, expected):
    atk = set(attacks) - set(deletions)
    got = preferred(args, atk)
    exp = sorted((set(e) for e in expected), key=lambda s: sorted(s))
    status = "OK " if got == exp else "FAIL"
    print(f"{status} {name:28s} D={sorted(deletions) or '{}'}  Pref={got}"
          + ("" if got == exp else f"  EXPECTED {exp}"))
    return got == exp

ok = True
# 3.1 MIRROR: a <-> b
A = ["a", "b"]; R = [("a","b"), ("b","a")]
ok &= check("MIRROR", A, R, [], [{"a"}, {"b"}])
ok &= check("MIRROR", A, R, [("a","b")], [{"b"}])
ok &= check("MIRROR", A, R, [("b","a")], [{"a"}])
ok &= check("MIRROR", A, R, R, [{"a","b"}])

# 3.2 DOMINO: 3-cycle a->b->c->a
A = ["a", "b", "c"]; R = [("a","b"), ("b","c"), ("c","a")]
ok &= check("DOMINO", A, R, [], [set()])
ok &= check("DOMINO", A, R, [("c","a")], [{"a","c"}])

# 3.3 HYDRA-3: a->b, b<->c
A = ["a", "b", "c"]; R = [("a","b"), ("b","c"), ("c","b")]
ok &= check("HYDRA-3", A, R, [], [{"a","c"}])
ok &= check("HYDRA-3", A, R, [("a","b")], [{"a","b"}, {"a","c"}])

# 3.4 SHADOW: a->b, c->b; states D0={} and D1={a->b}, then delete c->b
A = ["a", "b", "c"]; R = [("a","b"), ("c","b")]
ok &= check("SHADOW D0", A, R, [], [{"a","c"}])
ok &= check("SHADOW D1", A, R, [("a","b")], [{"a","c"}])
ok &= check("SHADOW D0+e", A, R, [("c","b")], [{"a","c"}])
ok &= check("SHADOW D1+e", A, R, [("a","b"), ("c","b")], [{"a","b","c"}])

print("\nALL CLAIMS VERIFIED" if ok else "\nSOME CLAIMS FAILED")
raise SystemExit(0 if ok else 1)
