#!/usr/bin/env python3
"""Research: algebraic properties of attack-type compositions in the ISS.

Investigates commutativity, fixed points, and path characterizations
of ISS concepts using the attack-type classification (S-type, U-type, SP).
"""
import sys
from itertools import combinations, permutations
from iss_explore import ISS, grounded, preferred


def classify_edge(iss, D, edge_idx):
    """Classify attack edge_idx at state D.
    Returns: ('S', 'singleton'|'non-singleton') or ('U', 'singleton'|'non-singleton')
             or ('SP', reason) for solution-preserving.
    """
    lab = iss._grd[D]
    src, tgt = iss.edge[edge_idx]
    sl, tl = lab[src], lab[tgt]

    # Failed: source OUT
    if sl == "O":
        return ("SP", f"failed({sl}->{tl})")

    # Blunder: UNDEC->OUT
    if sl == "U" and tl == "O":
        return ("SP", f"blunder(U->O)")

    # S-type: IN->OUT
    if sl == "I" and tl == "O":
        # Count IN attackers of target
        remaining = [e for i, e in enumerate(iss.edge) if i not in D]
        in_attackers = [x for (x, y) in remaining if y == tgt and lab[x] == "I"]
        if len(in_attackers) == 1:
            return ("S", "singleton")
        else:
            return ("SP", f"S-non-singleton({len(in_attackers)} IN attackers)")

    # U-type: UNDEC->UNDEC
    if sl == "U" and tl == "U":
        remaining = [e for i, e in enumerate(iss.edge) if i not in D]
        undec_attackers = [x for (x, y) in remaining if y == tgt and lab[x] == "U"]
        if len(undec_attackers) == 1:
            return ("U", "singleton")
        else:
            return ("U", "non-singleton")

    return ("SP", f"other({sl}->{tl})")


def type_label(cls):
    """Short label for classification."""
    if cls[0] == "SP":
        return "SP"
    return f"{cls[0]}{'s' if cls[1] == 'singleton' else 'n'}"


# ============================================================
# 1. Commutativity tests
# ============================================================

def test_commutativity(iss):
    """Test whether pairs of cuts commute in intermediate states."""
    results = {"same_grounded": 0, "diff_grounded": 0,
               "same_pref": 0, "diff_pref": 0,
               "examples": []}

    for D in iss.states:
        available = [i for i in range(iss.m) if i not in D]
        for i, j in combinations(available, 2):
            if i == j:
                continue
            # Path 1: i then j
            D_i = D | {i}
            D_ij = D_i | {j}
            # Path 2: j then i
            D_j = D | {j}
            D_ji = D_j | {i}

            # Endpoint is always the same
            assert D_ij == D_ji

            # Classify edges
            ci_at_D = type_label(classify_edge(iss, D, i))
            cj_at_D = type_label(classify_edge(iss, D, j))
            ci_at_Dj = type_label(classify_edge(iss, D_j, i))
            cj_at_Di = type_label(classify_edge(iss, D_i, j))

            # Compare intermediate states
            gr_same = (iss._grd[D_i] == iss._grd[D_j])
            pr_same = (iss._pref[D_i] == iss._pref[D_j])

            if gr_same:
                results["same_grounded"] += 1
            else:
                results["diff_grounded"] += 1
            if pr_same:
                results["same_pref"] += 1
            else:
                results["diff_pref"] += 1

            # Record interesting cases where types differ
            pair_type = f"{ci_at_D}+{cj_at_D}"
            if not pr_same and len(results["examples"]) < 20:
                results["examples"].append({
                    "D": D, "i": i, "j": j,
                    "type_ij": f"{ci_at_D};{cj_at_Di}",
                    "type_ji": f"{cj_at_D};{ci_at_Dj}",
                    "pair_type": pair_type,
                    "gr_same": gr_same,
                    "pref_i": iss._pref[D_i],
                    "pref_j": iss._pref[D_j],
                })
    return results


def test_commutativity_by_type(iss):
    """Group commutativity results by type pair."""
    type_pairs = {}

    for D in iss.states:
        available = [i for i in range(iss.m) if i not in D]
        for i, j in combinations(available, 2):
            D_i = D | {i}
            D_j = D | {j}

            ci = type_label(classify_edge(iss, D, i))
            cj = type_label(classify_edge(iss, D, j))
            pair = tuple(sorted([ci, cj]))

            gr_same = (iss._grd[D_i] == iss._grd[D_j])
            pr_same = (iss._pref[D_i] == iss._pref[D_j])

            if pair not in type_pairs:
                type_pairs[pair] = {"gr_commute": 0, "gr_fail": 0,
                                     "pr_commute": 0, "pr_fail": 0,
                                     "example": None}
            tp = type_pairs[pair]
            tp["gr_commute" if gr_same else "gr_fail"] += 1
            tp["pr_commute" if pr_same else "pr_fail"] += 1

            if not pr_same and tp["example"] is None:
                tp["example"] = {
                    "D": iss.dstr(D),
                    "edge_i": f"{iss.edge[i][0]}>{iss.edge[i][1]}",
                    "edge_j": f"{iss.edge[j][0]}>{iss.edge[j][1]}",
                    "pref_via_i": str(iss._pref[D_i]),
                    "pref_via_j": str(iss._pref[D_j]),
                }
    return type_pairs


# ============================================================
# 2. Fixed-point computation
# ============================================================

def apply_all_of_type(iss, D, target_type, require_singleton=None):
    """Greedily apply all cuts of a given type until none remain.
    Returns (final_state, path_of_states, num_steps).
    target_type: 'S', 'U', or 'SP'
    require_singleton: if True, only singleton; if False, only non-singleton; None = both.
    """
    path = [D]
    current = D
    changed = True
    while changed:
        changed = False
        for i in range(iss.m):
            if i in current:
                continue
            cls = classify_edge(iss, current, i)
            if cls[0] != target_type:
                continue
            if require_singleton is not None:
                if require_singleton and cls[1] != "singleton":
                    continue
                if not require_singleton and cls[1] != "non-singleton":
                    continue
            current = current | {i}
            path.append(current)
            changed = True
            break  # restart scan after each cut (types may change)
    return current, path, len(path) - 1


def test_fixpoint_order_independence(iss, D, target_type, require_singleton=None):
    """Test whether applying all cuts of a type gives the same result regardless of order."""
    # Find all edges of the target type at D
    available = []
    for i in range(iss.m):
        if i in D:
            continue
        cls = classify_edge(iss, D, i)
        if cls[0] != target_type:
            continue
        if require_singleton is not None:
            if require_singleton and cls[1] != "singleton":
                continue
            if not require_singleton and cls[1] != "non-singleton":
                continue
        available.append(i)

    if len(available) <= 1:
        return None  # Nothing to permute

    # Try different orderings (up to 6! = 720 for small sets)
    if len(available) > 6:
        return "too_large"

    endpoints = set()
    pref_at_end = set()
    for perm in permutations(available):
        current = D
        for i in perm:
            # Re-check type at current state (might have changed)
            cls = classify_edge(iss, current, i)
            current = current | {i}
        endpoints.add(current)
        pref_at_end.add(iss._pref[current])

    return {
        "num_edges": len(available),
        "unique_endpoints": len(endpoints),
        "unique_pref": len(pref_at_end),
    }


# ============================================================
# 3. SP chain transitivity test
# ============================================================

def test_sp_chain_preserves(iss):
    """Test: does a chain of SP steps always preserve the solution set
    relative to the origin? Or can solutions change along a chain?"""
    results = {"preserves": 0, "breaks": 0, "examples": []}

    origin = frozenset()
    origin_pref = iss._pref[origin]

    # Find all states reachable by SP-only paths from origin
    sp_reachable = {origin}
    frontier = [origin]
    while frontier:
        D = frontier.pop()
        for i in range(iss.m):
            if i in D:
                continue
            cls = classify_edge(iss, D, i)
            if cls[0] == "SP":
                D2 = D | {i}
                if D2 not in sp_reachable:
                    sp_reachable.add(D2)
                    frontier.append(D2)

    for D in sp_reachable:
        if iss._pref[D] == origin_pref:
            results["preserves"] += 1
        else:
            results["breaks"] += 1
            if len(results["examples"]) < 5:
                results["examples"].append({
                    "D": iss.dstr(D),
                    "pref_origin": str(origin_pref),
                    "pref_D": str(iss._pref[D]),
                })
    return results, sp_reachable


# ============================================================
# 4. Path type sequences for phenomena
# ============================================================

def classify_path(iss, path):
    """Given a sequence of states [D0, D1, ...], classify each step."""
    types = []
    for k in range(len(path) - 1):
        D = path[k]
        D2 = path[k + 1]
        diff = D2 - D
        assert len(diff) == 1
        i = list(diff)[0]
        types.append(type_label(classify_edge(iss, D, i)))
    return types


# ============================================================
# Main: run all experiments on test AFs
# ============================================================

TEST_AFS = [
    ("chain a->b->c",
     ("a", "b", "c"),
     (("a", "b"), ("b", "c"))),

    ("running: A->B->C<->D",
     ("A", "B", "C", "D"),
     (("A", "B"), ("B", "C"), ("C", "D"), ("D", "C"))),

    ("F1: a<-b<->c<-d<->e",
     ("a", "b", "c", "d", "e"),
     (("b", "a"), ("b", "c"), ("c", "b"), ("d", "c"), ("d", "e"), ("e", "d"))),

    ("mirror: a<->b",
     ("a", "b"),
     (("a", "b"), ("b", "a"))),

    ("hydra-3a: a<->b, c->a",
     ("a", "b", "c"),
     (("a", "b"), ("b", "a"), ("c", "a"))),

    ("diamond: a->c, a->d, b->c, b->d, c<->d",
     ("a", "b", "c", "d"),
     (("a", "c"), ("a", "d"), ("b", "c"), ("b", "d"), ("c", "d"), ("d", "c"))),
]


def main():
    out = []
    def p(s=""):
        out.append(s)
        print(s)

    p("=" * 70)
    p("COMPOSITION RESEARCH: Algebraic properties of attack-type operations")
    p("=" * 70)

    for name, args, attacks in TEST_AFS:
        iss = ISS(name, args, attacks)
        p(f"\n{'=' * 60}")
        p(f"AF: {name}  |A|={len(args)} |R|={len(attacks)}")
        p(f"{'=' * 60}")

        # 1. Commutativity by type pair
        p("\n--- Commutativity by type pair ---")
        tp = test_commutativity_by_type(iss)
        for pair, data in sorted(tp.items()):
            p(f"  {pair}: grounded commute={data['gr_commute']} fail={data['gr_fail']}"
              f"  pref commute={data['pr_commute']} fail={data['pr_fail']}")
            if data["example"]:
                ex = data["example"]
                p(f"    Example: D={ex['D']}, edges {ex['edge_i']} vs {ex['edge_j']}")
                p(f"      via i: {ex['pref_via_i']}")
                p(f"      via j: {ex['pref_via_j']}")

        # 2. Fixed points
        p("\n--- Fixed points from origin ---")
        origin = frozenset()
        for ttype, singleton, label in [
            ("U", True, "U-singleton*"),
            ("U", None, "U-all*"),
            ("U", False, "U-non-singleton*"),
            ("S", True, "S-singleton*"),
            ("S", None, "S-all*"),
            ("SP", None, "SP*"),
        ]:
            final, path, steps = apply_all_of_type(iss, origin, ttype, singleton)
            if steps > 0:
                p(f"  {label}: {steps} steps -> {iss.dstr(final)}")
                p(f"    grounded: {iss._grd[final]}")
                p(f"    pref: {iss._pref[final]}")
                p(f"    path types: {classify_path(iss, path)}")
            else:
                p(f"  {label}: no edges of this type at origin")

        # 3. SP chain transitivity
        p("\n--- SP chain from origin ---")
        sp_res, sp_reach = test_sp_chain_preserves(iss)
        p(f"  Reachable by SP-only: {len(sp_reach)} states")
        p(f"  Preserves origin solutions: {sp_res['preserves']}")
        p(f"  BREAKS origin solutions: {sp_res['breaks']}")
        if sp_res["examples"]:
            for ex in sp_res["examples"][:3]:
                p(f"    BREAK at {ex['D']}: pref={ex['pref_D']}")

        # 4. Fixpoint order independence for U-singleton
        p("\n--- U-singleton order independence ---")
        result = test_fixpoint_order_independence(iss, origin, "U", True)
        if result is None:
            p("  <=1 U-singleton edge at origin, nothing to test")
        elif result == "too_large":
            p("  >6 edges, skipping permutation test")
        else:
            p(f"  {result['num_edges']} U-singleton edges")
            p(f"  Unique endpoints: {result['unique_endpoints']}")
            p(f"  Unique pref at endpoint: {result['unique_pref']}")

    # 5. Search for specific compositions
    p(f"\n{'=' * 60}")
    p("TARGETED SEARCHES")
    p(f"{'=' * 60}")

    # Search: SP step that later causes different outcome
    p("\n--- SP steps that affect future cuts ---")
    found_sp_future = False
    for name, args, attacks in TEST_AFS:
        iss = ISS(name, args, attacks)
        # For each SP edge at origin, check if cutting it changes the outcome
        # of a subsequent non-SP cut
        for i in range(iss.m):
            cls_i = classify_edge(iss, frozenset(), i)
            if cls_i[0] != "SP":
                continue
            D_i = frozenset({i})
            for j in range(iss.m):
                if j == i:
                    continue
                cls_j_without = classify_edge(iss, frozenset(), j)
                cls_j_with = classify_edge(iss, D_i, j)
                # Check if the SP step changed the type of edge j
                tl_without = type_label(cls_j_without)
                tl_with = type_label(cls_j_with)
                if tl_without != tl_with:
                    if not found_sp_future:
                        p(f"  FOUND: SP step changes future edge type!")
                    p(f"  AF={name}, SP edge={iss.edge[i][0]}>{iss.edge[i][1]}"
                      f", edge {iss.edge[j][0]}>{iss.edge[j][1]}"
                      f": {tl_without} -> {tl_with}")
                    found_sp_future = True
    if not found_sp_future:
        p("  No SP step found that changes future edge type (in tested AFs)")

    # Search: Does U* from origin always reach the same endpoint regardless of order?
    p("\n--- U* endpoint stability (all orderings) ---")
    for name, args, attacks in TEST_AFS:
        iss = ISS(name, args, attacks)
        u_edges = [i for i in range(iss.m)
                   if classify_edge(iss, frozenset(), i)[0] == "U"]
        if len(u_edges) <= 1 or len(u_edges) > 6:
            continue
        endpoints = set()
        for perm in permutations(u_edges):
            current = frozenset()
            for i in perm:
                current = current | {i}
            endpoints.add(current)
            # Note: endpoint is always the same set, but let's check grounded
        # All orderings suspend the same edges, so endpoint is the same set
        # But what if along different orderings, some edges change type and
        # we stop applying U-type edges differently?
        # Actually, apply_all_of_type is greedy and restarts, so let's test that
        results = set()
        for perm in permutations(u_edges):
            current = frozenset()
            for idx in perm:
                cls = classify_edge(iss, current, idx)
                if cls[0] == "U":
                    current = current | {idx}
                # If it's no longer U-type, skip it
            results.add(current)
        if len(results) > 1:
            p(f"  {name}: U* endpoint DIFFERS by ordering! {len(results)} distinct endpoints")
            for r in results:
                p(f"    {iss.dstr(r)}: pref={iss._pref[r]}")
        else:
            p(f"  {name}: U* endpoint same ({iss.dstr(list(results)[0])})")

    # Write full output
    with open("/home/bowers/git/SB-BL/COMMA26-workshops/ISS/latex/notes-SB-composition-research.org",
              "w") as f:
        f.write("#+TITLE: Composition Research: Algebraic Properties of Attack-Type Operations\n")
        f.write("#+DATE: 2026-07-07\n\n")
        f.write("* Raw Output\n\n")
        f.write("#+begin_example\n")
        f.write("\n".join(out))
        f.write("\n#+end_example\n")


if __name__ == "__main__":
    main()
