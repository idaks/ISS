#!/usr/bin/env python3
"""Hand-verify the U-type Phoenix witness."""
from iss_explore import ISS, preferred, grounded

# AF: a→b, a→c, b→a, c→b, c→d, d→a
args = ("a", "b", "c", "d")
attacks = (("a", "b"), ("a", "c"), ("b", "a"), ("c", "b"), ("c", "d"), ("d", "a"))

print("AF:", attacks)
print()

iss = ISS("phoenix-utype", args, attacks)

# Check states D1={}, D2={c>b}, D3={b>a,c>b}
for label, D_set in [("D1={}", set()),
                      ("D2={c>b}", {3}),  # index 3 = c>b
                      ("D3={b>a,c>b}", {2, 3})]:  # index 2 = b>a, index 3 = c>b
    D = frozenset(D_set)
    rem = tuple(e for i, e in enumerate(iss.edge) if i not in D)
    pref = iss.pref(D)
    grd = iss._grd[D]
    print(f"{label}:")
    print(f"  Remaining attacks: {rem}")
    print(f"  Grounded: {grd}")
    print(f"  Preferred: {[set(e) for e in sorted(pref, key=lambda e: sorted(e))]}")
    print(f"  empty set in preferred? {frozenset() in pref}")
    print()

# Verify edge types
print("Edge type at D1={} for c>b (index 3):")
grd0 = iss._grd[frozenset()]
e = iss.edge[3]  # c>b
print(f"  Attack: {e[0]}->{e[1]}, source label={grd0[e[0]]}, target label={grd0[e[1]]}")
# Check if it's singleton
other_undec = [x for (x,y) in attacks if y == e[1] and (x,y) != e and grd0[x] == "U"]
print(f"  Other UNDEC attackers of {e[1]}: {other_undec}")
print()

print("Edge type at D2={c>b} for b>a (index 2):")
grd2 = iss._grd[frozenset({3})]
e2 = iss.edge[2]  # b>a
print(f"  Attack: {e2[0]}->{e2[1]}, source label={grd2[e2[0]]}, target label={grd2[e2[1]]}")
rem_at_d2 = [iss.edge[j] for j in range(iss.m) if j not in {3} and j != 2]
other_undec2 = [x for (x,y) in rem_at_d2 if y == e2[1] and grd2[x] == "U"]
print(f"  Other UNDEC attackers of {e2[1]}: {other_undec2}")

print()
print("Is frozenset() really a preferred extension?")
print("It is admissible (trivially: conflict-free and defends all 0 of its members).")
print("Is it maximal? Only if no non-empty admissible set exists.")
print()

# Check all admissible sets at D1
from itertools import combinations as combos
rem0 = tuple(e for i, e in enumerate(iss.edge) if i not in frozenset())

def check_admissible(S, atks):
    S = set(S)
    if any((x,y) in atks for x in S for y in S):
        return False
    for a in S:
        for (x,y) in atks:
            if y == a and not any((z,x) in atks for z in S):
                return False
    return True

print("Admissible sets at D1={}:")
for r in range(len(args)+1):
    for c in combos(args, r):
        if check_admissible(c, rem0):
            print(f"  {set(c)}")
