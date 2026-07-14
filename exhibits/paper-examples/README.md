# Paper examples (Section 5 of the ISS paper)

The three literature AFs the paper's prototype section refers to:

- `f1.json` — F1, the running example of Bengel et al. 2026 (grounding
  extensions): 5 arguments, 6 attacks, 64 states.
- `tapp25.json` — the critical-attacks example of Ludascher et al. 2025
  (Figs. 4-5): 8 arguments, 11 attacks, 2048 states. Source:
  yilinxia/af-xray example suite.
- `pierson_post.json` — Pierson v. Post from the AF-XRAY suite:
  10 arguments, 9 attacks, 512 states.

Verified concept inventory (Python kernel): `../../traces/paper-examples-run.txt`.
Reproduce with: `PYTHONPATH=. python3 iss_explore.py exhibits/paper-examples/*.json`.
All ISS concepts except Phoenix appear across these examples (none of
the three exhibits a Phoenix), matching the paper's Section 5 claim.
