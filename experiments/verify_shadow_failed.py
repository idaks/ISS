#!/usr/bin/env python3
"""Check if Shadow with failed/blunder diverging edge is possible.

If the diverging edge e is failed (source OUT) at both D1 and D2:
  - Cutting a failed edge is solution-preserving (S_{D∪{e}} = S_D)
  - So S_{D1∪{e}} = S_{D1} and S_{D2∪{e}} = S_{D2}
  - But S_{D1} = S_{D2} (Shadow pair definition)
  - So S_{D1∪{e}} = S_{D2∪{e}}: they can't diverge!

Similarly for blunder (UNDEC→OUT): also solution-preserving.

So Shadow with failed-at-both or blunder-at-both is PROVABLY IMPOSSIBLE.
The diverging edge must be S-type or U-type at at least one of the two states.
"""

print("Shadow with failed-at-both is impossible:")
print("  If e is failed at D1, then S_{D1∪{e}} = S_{D1} (solution-preserving).")
print("  If e is failed at D2, then S_{D2∪{e}} = S_{D2} (solution-preserving).")
print("  But S_{D1} = S_{D2} (Shadow pair definition).")
print("  Therefore S_{D1∪{e}} = S_{D2∪{e}}, so they can't diverge.")
print()
print("Same argument holds for blunder-at-both (also solution-preserving).")
print()
print("Shadow requires the diverging edge to be S-type or U-type at")
print("at least one of the two states.")
