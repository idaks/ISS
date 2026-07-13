#!/usr/bin/env python3
"""ISS explorer: sweep the full attack-deletion lattice of a small AF and
detect ISS phenomena automatically.

Semantics: preferred (inclusion-maximal admissible), grounded (least fixpoint).
Feasible for |R| <= ~12 and |A| <= ~12 (brute force, memoized by attack set).

Phenomena detected per AF:
  HYDRA        cover edge where |Pref| strictly increases
  DOMINO       cover edge where grounded labelling changes on many arguments
               (amplification; reported as max |changed|/|A|)
  PLATEAU      connected equal-fiber regions of the lattice (count, max size)
  SHADOW       pair of extension-equivalent states with divergent one-step
               futures (congruence failure)
  PHOENIX      extension that dies and is later reborn along a deletion chain
  CHAMELEON    argument whose skeptical (or credulous) acceptance is
               re-entrant along a chain: holds, fails, holds again
  radii        skeptical-enforcement / credulous-rejection radius per argument

Usage: python3 iss_explore.py <af-xray-json> [...]
       python3 iss_explore.py --atlas          (built-in v2 specimens)
"""
import json
import sys
from itertools import combinations
from functools import lru_cache


def load_af(path):
    d = json.load(open(path))
    args = tuple(sorted(a["id"] for a in d["arguments"]))
    attacks = tuple(sorted((e["from"], e["to"]) for e in d["defeats"]))
    return d.get("name", path), args, attacks


def admissible(S, attacks):
    S = set(S)
    if any((x, y) in attacks for x in S for y in S):
        return False
    for a in S:
        for (x, y) in attacks:
            if y == a and not any((z, x) in attacks for z in S):
                return False
    return True


def preferred(args, attacks):
    adm = [frozenset(c) for r in range(len(args) + 1)
           for c in combinations(args, r) if admissible(c, attacks)]
    return frozenset(s for s in adm if not any(s < t for t in adm))


def grounded(args, attacks):
    IN, OUT = set(), set()
    while True:
        new_in = {a for a in args if a not in IN | OUT
                  and all(x in OUT for (x, y) in attacks if y == a)}
        if not new_in:
            break
        IN |= new_in
        OUT |= {y for (x, y) in attacks if x in IN}
    lab = {a: ("I" if a in IN else "O" if a in OUT else "U") for a in args}
    return lab


class ISS:
    """Full deletion-lattice sweep of one AF."""

    def __init__(self, name, args, attacks, r_u=None):
        """r_u: optional subset of attacks that may be suspended
        (default: all of them)."""
        self.name, self.args, self.attacks = name, args, attacks
        self.m = len(attacks)
        self.edge = list(attacks)                     # index -> attack
        self.sus = ([self.edge.index(e) for e in r_u] if r_u is not None
                    else list(range(self.m)))         # suspendable indices
        # state = frozenset of deleted (suspendable) edge indices
        self.states = [frozenset(c) for r in range(len(self.sus) + 1)
                       for c in combinations(self.sus, r)]
        self._pref, self._grd = {}, {}
        for D in self.states:
            rem = frozenset(e for i, e in enumerate(self.edge) if i not in D)
            self._pref[D] = preferred(args, rem)
            self._grd[D] = grounded(args, rem)

    def pref(self, D):
        return self._pref[D]

    def covers(self):
        for D in self.states:
            for i in self.sus:
                if i not in D:
                    yield D, D | {i}, i

    # --- phenomena -------------------------------------------------------
    def hydra_edges(self):
        return [(D, i) for D, D2, i in self.covers()
                if len(self.pref(D2)) > len(self.pref(D))]

    def max_amplification(self):
        best = (0, None, None)
        for D, D2, i in self.covers():
            chg = sum(1 for a in self.args if self._grd[D][a] != self._grd[D2][a])
            if chg > best[0]:
                best = (chg, D, i)
        return best

    def plateaus(self):
        sig = {D: self.pref(D) for D in self.states}
        seen, comps = set(), []
        adj = {D: [] for D in self.states}
        for D, D2, _ in self.covers():
            if sig[D] == sig[D2]:
                adj[D].append(D2)
                adj[D2].append(D)
        for D in self.states:
            if D in seen:
                continue
            comp, stack = set(), [D]
            while stack:
                x = stack.pop()
                if x in comp:
                    continue
                comp.add(x)
                stack.extend(y for y in adj[x] if y not in comp)
            seen |= comp
            comps.append(comp)
        return comps

    def behavioral_classes(self):
        """Behavioral-equivalence classes (bisimulation, Def. behav-equiv
        in the paper): greatest fixpoint refining solution equivalence.
        D1 ~ D2 iff pref(D1) == pref(D2) and every reachable future of one
        has a ~-equivalent reachable future of the other (reachability is
        reflexive: D' >= D within the suspendable lattice)."""
        up = {D: [E for E in self.states if D <= E] for D in self.states}
        cls, sols = {}, {}
        for D in self.states:
            key = self.pref(D)
            sols.setdefault(key, len(sols))
            cls[D] = sols[key]
        while True:
            keys, new = {}, {}
            for D in self.states:
                k = (cls[D], frozenset(cls[E] for E in up[D]))
                keys.setdefault(k, len(keys))
                new[D] = keys[k]
            if new == cls:
                break
            cls = new
        out = {}
        for D, c in cls.items():
            out.setdefault(c, set()).add(D)
        return list(out.values())

    def enclaves(self):
        """Disconnected solution-equivalence classes: (fiber, components)
        where >1 plateau shares one solution set — the plateaus properly
        refine solution equivalence."""
        plats = self.plateaus()
        by_sol = {}
        for c in plats:
            fib = self.pref(next(iter(c)))
            by_sol.setdefault(fib, []).append(c)
        return [(fib, comps) for fib, comps in by_sol.items()
                if len(comps) > 1]

    def shadow_pairs(self):
        """Extension-equivalent state pairs with divergent one-step futures."""
        groups = {}
        for D in self.states:
            groups.setdefault(self.pref(D), []).append(D)
        found = []
        for fib, Ds in groups.items():
            for D1, D2 in combinations(Ds, 2):
                for i in self.sus:
                    if i in D1 or i in D2:
                        continue
                    if self.pref(D1 | {i}) != self.pref(D2 | {i}):
                        found.append((D1, D2, i))
                        break
        return found

    def _reentrant(self, prop):
        """Exists chain D1 < D2 < D3 with P, notP, P.  prop: D -> bool."""
        P = {D: prop(D) for D in self.states}
        below = {D: P[D] for D in self.states}   # some subset (incl. D) has P
        above = {D: P[D] for D in self.states}
        for D in sorted(self.states, key=len):
            if not below[D]:
                below[D] = any(below[D - {i}] for i in D)
        for D in sorted(self.states, key=len, reverse=True):
            if not above[D]:
                above[D] = any(above[D | {i}] for i in self.sus if i not in D)
        wit = [D for D in self.states
               if not P[D] and len(D) > 0 and below[D] and above[D]
               and any(below[D - {i}] for i in D)
               and any(above[D | {i}] for i in self.sus if i not in D)]
        return wit

    def phoenix(self):
        """Extensions that die and are reborn along some chain."""
        all_ext = set().union(*(self.pref(D) for D in self.states))
        out = {}
        for E in all_ext:
            wit = self._reentrant(lambda D, E=E: E in self.pref(D))
            if wit:
                out[E] = wit[0]
        return out

    def chameleon(self):
        """Arguments with re-entrant skeptical / credulous acceptance."""
        out = {}
        for a in self.args:
            ws = self._reentrant(
                lambda D, a=a: bool(self.pref(D)) and all(a in E for E in self.pref(D)))
            wc = self._reentrant(
                lambda D, a=a: any(a in E for E in self.pref(D)))
            if ws or wc:
                out[a] = ("skep" if ws else "", "cred" if wc else "")
        return out

    def radii(self):
        out = {}
        for a in self.args:
            enf = rej = None
            for D in self.states:   # ordered by |D|
                fib = self.pref(D)
                if enf is None and fib and all(a in E for E in fib):
                    enf = len(D)
                if rej is None and fib and all(a not in E for E in fib):
                    rej = len(D)
                if enf is not None and rej is not None:
                    break
            out[a] = (enf, rej)
        return out

    def dstr(self, D):
        return "{" + ",".join(f"{self.edge[i][0]}>{self.edge[i][1]}"
                              for i in sorted(D)) + "}"

    def report(self):
        n0 = len(self.pref(frozenset()))
        print(f"\n=== {self.name}  |A|={len(self.args)} |R|={self.m} "
              f"states=2^{self.m}={2**self.m}  n_0={n0} ===")
        hyd = self.hydra_edges()
        if hyd:
            D, i = min(hyd, key=lambda t: len(t[0]))
            print(f"  HYDRA: {len(hyd)} cover edges increase |Pref|; "
                  f"earliest at D={self.dstr(D)} + del {self.edge[i][0]}>{self.edge[i][1]} "
                  f"({len(self.pref(D))} -> {len(self.pref(D | {i}))})")
        amp, D, i = self.max_amplification()
        if amp:
            print(f"  DOMINO: max amplification {amp}/{len(self.args)} "
                  f"at D={self.dstr(D)} + del {self.edge[i][0]}>{self.edge[i][1]}")
        comps = self.plateaus()
        big = max(len(c) for c in comps)
        print(f"  PLATEAUS: {len(comps)} plateaus over {2**self.m} states "
              f"(compression {2**self.m/len(comps):.1f}x, largest {big})")
        sh = self.shadow_pairs()
        if sh:
            D1, D2, i = min(sh, key=lambda t: (len(t[0]), len(t[1])))
            print(f"  SHADOW: {len(sh)} equal-fiber pairs with divergent futures; "
                  f"e.g. {self.dstr(D1)} vs {self.dstr(D2)} "
                  f"diverge on del {self.edge[i][0]}>{self.edge[i][1]}")
        ph = self.phoenix()
        for E, D in list(ph.items())[:3]:
            print(f"  PHOENIX: extension {{{','.join(sorted(E))}}} dead at "
                  f"D={self.dstr(D)}, alive below and above")
        ch = self.chameleon()
        for a, (s, c) in ch.items():
            kinds = "+".join(k for k in (s, c) if k)
            print(f"  CHAMELEON({kinds}): argument {a} re-entrant")
        rad = self.radii()
        interesting = {a: r for a, r in rad.items() if r[0] not in (0, None)}
        if interesting:
            pretty = ", ".join(f"{a}:enf={e}" for a, (e, r) in interesting.items())
            print(f"  RADII (nonzero skeptical-enforcement): {pretty}")


ATLAS = [
    ("MIRROR",  ("a", "b"),      (("a", "b"), ("b", "a"))),
    ("DOMINO",  ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "a"))),
    ("HYDRA-3", ("a", "b", "c"), (("a", "b"), ("b", "c"), ("c", "b"))),
    ("SHADOW",  ("a", "b", "c"), (("a", "b"), ("c", "b"))),
]


def main():
    if "--atlas" in sys.argv:
        for name, args, attacks in ATLAS:
            ISS(name, args, attacks).report()
    for path in [p for p in sys.argv[1:] if p.endswith(".json")]:
        name, args, attacks = load_af(path)
        m, n = len(attacks), len(args)
        if m > 13 or n > 13:
            print(f"\n=== {name}  |A|={n} |R|={m}: SKIPPED (too large for sweep)")
            continue
        ISS(name, args, attacks).report()


if __name__ == "__main__":
    main()
