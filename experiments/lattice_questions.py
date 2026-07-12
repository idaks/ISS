#!/usr/bin/env python3
"""Investigate lattice-theoretic questions about the ISS.

Questions addressed:
  Q1. Can subset-minimal critical sets for the same target extension
      have different cardinalities?
  Q2. Is the set of critical sets for a target closed under
      intersection (meet)? Under union (join)?
  Q3. Are plateaus (level sets of the solution-set map) convex?
      That is, if D1 ⊆ D2 both map to the same solution set S,
      does every D with D1 ⊆ D ⊆ D2 also map to S?

Runs on built-in examples and the exhaustive synthesis search.
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS


# ── Helpers ──────────────────────────────────────────────────────────

def grounded_ext(iss, D):
    """Return the grounded extension (set of IN arguments) at state D."""
    lab = iss._grd[D]
    return frozenset(a for a in iss.args if lab[a] == "I")


def critical_sets(iss, target_ext):
    """All states D where gr(F-D) == target_ext."""
    return [D for D in iss.states if grounded_ext(iss, D) == target_ext]


def minimal_elements(sets_of_indices):
    """Subset-minimal elements of a collection of frozensets."""
    result = []
    for s in sorted(sets_of_indices, key=len):
        if not any(t <= s for t in result):
            result.append(s)
    return result


def between(D1, D2):
    """All D with D1 ⊆ D ⊆ D2 (D1 must be ⊆ D2)."""
    extra = sorted(D2 - D1)
    for r in range(len(extra) + 1):
        for c in combinations(extra, r):
            yield D1 | frozenset(c)


# ── Q1: Critical-set cardinality uniformity ──────────────────────────

def check_critical_cardinality(iss, verbose=True):
    """Check if minimal critical sets always have uniform cardinality."""
    pref0 = iss.pref(frozenset())
    findings = []
    for E in pref0:
        csets = critical_sets(iss, E)
        if not csets:
            continue
        mins = minimal_elements(csets)
        sizes = sorted(set(len(m) for m in mins))
        if len(sizes) > 1:
            findings.append((E, mins, sizes))
            if verbose:
                print(f"  Q1 NON-UNIFORM for target {set(E)}:")
                for m in mins:
                    print(f"      minimal critical set size {len(m)}: "
                          f"{iss.dstr(m)}")
    return findings


# ── Q2: Meet/join closure of critical sets ───────────────────────────

def check_meet_join_closure(iss, verbose=True):
    """Check if critical sets for each target are closed under ∩ and ∪."""
    pref0 = iss.pref(frozenset())
    findings = []
    for E in pref0:
        csets = critical_sets(iss, E)
        cset_set = set(frozenset(d) for d in csets)
        if len(csets) < 2:
            continue
        meet_fail = join_fail = False
        for D1, D2 in combinations(csets, 2):
            meet = D1 & D2
            join = D1 | D2
            if meet not in cset_set:
                if not meet_fail and verbose:
                    print(f"  Q2 MEET FAILS for target {set(E)}:")
                    print(f"      {iss.dstr(D1)} ∩ {iss.dstr(D2)} = "
                          f"{iss.dstr(meet)}")
                    print(f"      gr(F - meet) = {set(grounded_ext(iss, meet))}"
                          f"  ≠  target {set(E)}")
                meet_fail = True
            if join not in cset_set:
                if not join_fail and verbose:
                    print(f"  Q2 JOIN FAILS for target {set(E)}:")
                    print(f"      {iss.dstr(D1)} ∪ {iss.dstr(D2)} = "
                          f"{iss.dstr(join)}")
                    print(f"      gr(F - join) = {set(grounded_ext(iss, join))}"
                          f"  ≠  target {set(E)}")
                join_fail = True
        if meet_fail or join_fail:
            findings.append((E, meet_fail, join_fail))
        elif verbose:
            print(f"  Q2 CLOSED under meet AND join for target {set(E)} "
                  f"({len(csets)} critical sets)")
    return findings


# ── Q3: Plateau convexity ───────────────────────────────────────────

def check_plateau_convexity(iss, verbose=True):
    """Check if plateaus are convex: D1 ⊆ D ⊆ D2, S(D1)=S(D2) => S(D)=S(D1)."""
    findings = []
    checked = 0
    for D1 in iss.states:
        for D2 in iss.states:
            if D1 < D2 and iss.pref(D1) == iss.pref(D2):
                checked += 1
                S_target = iss.pref(D1)
                for D_mid in between(D1, D2):
                    if D_mid == D1 or D_mid == D2:
                        continue
                    if iss.pref(D_mid) != S_target:
                        findings.append((D1, D_mid, D2))
                        if verbose:
                            print(f"  Q3 NON-CONVEX:")
                            print(f"      D1 = {iss.dstr(D1)}  "
                                  f"S = {{{fmt_solset(iss.pref(D1))}}}")
                            print(f"      D  = {iss.dstr(D_mid)}  "
                                  f"S = {{{fmt_solset(iss.pref(D_mid))}}}")
                            print(f"      D2 = {iss.dstr(D2)}  "
                                  f"S = {{{fmt_solset(iss.pref(D2))}}}")
                        return findings  # one witness suffices
    if verbose and not findings:
        print(f"  Q3 CONVEX: all {checked} comparable same-solution "
              f"pairs checked, no gaps")
    return findings


def fmt_solset(pref):
    return ", ".join("{" + ",".join(sorted(e)) + "}" for e in
                     sorted(pref, key=lambda e: sorted(e)))


# ── Built-in AFs ────────────────────────────────────────────────────

EXAMPLES = [
    ("chain a→b→c",
     ("a", "b", "c"),
     (("a", "b"), ("b", "c"))),

    ("running example (A→B→C, C↔D)",
     ("A", "B", "C", "D"),
     (("A", "B"), ("B", "C"), ("C", "D"), ("D", "C"))),

    ("F1 (a←b↔c←d↔e)",
     ("a", "b", "c", "d", "e"),
     (("b", "a"), ("b", "c"), ("c", "b"), ("d", "c"), ("d", "e"), ("e", "d"))),

    ("mirror a↔b",
     ("a", "b"),
     (("a", "b"), ("b", "a"))),

    ("Hydra-3a (a↔b, c→a)",
     ("a", "b", "c"),
     (("a", "b"), ("b", "a"), ("c", "a"))),

    ("Hydra-3b (a→b, b↔c)",
     ("a", "b", "c"),
     (("a", "b"), ("b", "c"), ("c", "b"))),

    ("Phoenix (a→{b,c,d}, b→c→d→b)",
     ("a", "b", "c", "d"),
     (("a", "b"), ("a", "c"), ("a", "d"),
      ("b", "c"), ("c", "d"), ("d", "b"))),
]


# ── Synthesis: find minimal AF with non-uniform critical cardinalities ──

def canonical(n, edges):
    best = None
    for p in permutations(range(n)):
        img = tuple(sorted((p[x], p[y]) for (x, y) in edges))
        if best is None or img < best:
            best = img
    return best


def synth_non_uniform(max_n=4, max_m_for_4=7, allow_self=False):
    """Find the smallest AF where minimal critical sets differ in size."""
    print("\n" + "=" * 60)
    print("SYNTHESIS: smallest AF with non-uniform critical-set cardinalities")
    print("=" * 60)
    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        if allow_self:
            pairs = [(x, y) for x in range(n) for y in range(n)]
        else:
            pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        max_m = max_m_for_4 if n >= 4 else len(pairs)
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
                iss = ISS("syn", args, named)
                findings = check_critical_cardinality(iss, verbose=False)
                if findings:
                    print(f"\nFOUND at |A|={n}, |R|={m}: {named}")
                    for E, mins, sizes in findings:
                        print(f"  Target {set(E)}:")
                        print(f"  Minimal critical set sizes: {sizes}")
                        for mn in mins:
                            print(f"    size {len(mn)}: {iss.dstr(mn)}")
                    return (n, m, named, findings)
        print(f"  |A|={n}: checked {count} non-iso AFs, no witness")
    print("No witness found in search region")
    return None


def synth_meet_join_failure(max_n=4, max_m_for_4=7, allow_self=False):
    """Find the smallest AF where critical sets fail meet or join closure."""
    print("\n" + "=" * 60)
    print("SYNTHESIS: smallest AF with meet/join closure failure")
    print("=" * 60)
    found_meet = found_join = None
    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        if allow_self:
            pairs = [(x, y) for x in range(n) for y in range(n)]
        else:
            pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        max_m = max_m_for_4 if n >= 4 else len(pairs)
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
                iss = ISS("syn", args, named)
                findings = check_meet_join_closure(iss, verbose=False)
                for E, mf, jf in findings:
                    if mf and found_meet is None:
                        found_meet = (n, m, named, E, "MEET")
                        print(f"\nMEET FAILURE at |A|={n}, |R|={m}: {named}")
                        print(f"  Target: {set(E)}")
                        check_meet_join_closure(
                            ISS("", args, named), verbose=True)
                    if jf and found_join is None:
                        found_join = (n, m, named, E, "JOIN")
                        print(f"\nJOIN FAILURE at |A|={n}, |R|={m}: {named}")
                        print(f"  Target: {set(E)}")
                        check_meet_join_closure(
                            ISS("", args, named), verbose=True)
                if found_meet and found_join:
                    return found_meet, found_join
        print(f"  |A|={n}: checked {count} non-iso AFs"
              + (", no meet failure" if not found_meet else "")
              + (", no join failure" if not found_join else ""))
    return found_meet, found_join


def synth_non_convex(max_n=4, max_m_for_4=7, allow_self=False):
    """Find the smallest AF with non-convex plateaus."""
    print("\n" + "=" * 60)
    print("SYNTHESIS: smallest AF with non-convex plateaus")
    print("=" * 60)
    for n in range(1, max_n + 1):
        args = tuple(chr(ord("a") + i) for i in range(n))
        if allow_self:
            pairs = [(x, y) for x in range(n) for y in range(n)]
        else:
            pairs = [(x, y) for x in range(n) for y in range(n) if x != y]
        max_m = max_m_for_4 if n >= 4 else len(pairs)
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
                iss = ISS("syn", args, named)
                findings = check_plateau_convexity(iss, verbose=False)
                if findings:
                    print(f"\nFOUND at |A|={n}, |R|={m}: {named}")
                    check_plateau_convexity(
                        ISS("found", args, named), verbose=True)
                    return (n, m, named, findings)
        print(f"  |A|={n}: checked {count} non-iso AFs, no witness")
    print("No witness found in search region")
    return None


# ── Main ─────────────────────────────────────────────────────────────

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "examples"

    if mode in ("examples", "all"):
        for name, args, attacks in EXAMPLES:
            iss = ISS(name, args, attacks)
            print(f"\n{'=' * 60}")
            print(f"{name}  |A|={len(args)} |R|={len(attacks)}")
            print(f"  Original preferred: "
                  f"{{{fmt_solset(iss.pref(frozenset()))}}}")
            print(f"{'=' * 60}")
            check_critical_cardinality(iss)
            check_meet_join_closure(iss)
            check_plateau_convexity(iss)

    if mode in ("synth", "all"):
        synth_non_uniform(max_n=4, max_m_for_4=7)
        synth_meet_join_failure(max_n=4, max_m_for_4=7)
        synth_non_convex(max_n=4, max_m_for_4=7)


if __name__ == "__main__":
    main()
