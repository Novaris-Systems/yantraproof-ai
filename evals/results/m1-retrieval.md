# M1 retrieval check

Generated 2026-12-15T19:15:20+00:00 · embedder `tfidf` · single ranked search over manuals, SOPs and work orders (top 5, MMR re-ranking per settings).

**Done-when (10 sample questions return the right source at rank 1–3): NOT MET — 7/10.**

hit@1 0.50 · hit@3 0.70 · hit@5 0.90 · MRR 0.645 · right source anywhere in the `ask` view (3 document passages + 3 work orders): 8/10

| ID | Question | Result | Rank | In `ask` view | Top result |
|---|---|---|---|---|---|
| Q01 | Press 2 losing pressure, oil warm. What are the likely causes? | pass | 1 | yes | KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 2. Pressure Loss With Rising Oil Temperature |
| Q02 | What is the main relief valve setting on Press 2, and who can approve changing it? | pass | 1 | yes | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 3. Hydraulic System › 3.2 Pressure settings |
| Q03 | How do I release stored energy on Press 2 before opening a hydraulic line? | **FAIL** | — | **no** | KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 8. External Leaks |
| Q04 | Has the compressor tripped on high discharge temperature before, and what fixed it? | pass | 2 | yes | KPC-MAN-AC01 · Air Compressor AC-01 — Rotary Screw Compressor: Equipment Manual Excerpt › 4. Fault-Finding › 4.1 High discharge temperature (warning at 100 °C, trip at 110 °C) |
| Q05 | VMC-B1 alarm B-220 tool unclamp not confirmed. What should I check first? | pass | 1 | yes | KPC-MAN-VMC · Line B Vertical Machining Centres (VMC-B1, VMC-B2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.1 B-220 Tool unclamp not confirmed |
| Q06 | CNC-A2 shows A-205 chuck pressure low and the spindle won't start | pass | 1 | yes | KPC-MAN-CNC · Line A CNC Turning Centres (CNC-A1, CNC-A2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.2 A-205 Chuck pressure low |
| Q07 | Which oil grade goes in the Press 2 hydraulic tank, and how many litres? | **FAIL** | 4 | yes | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 5. Routine Checks by the Operator |
| Q08 | Can a technician restart the press after a repair, or who has to authorise it? | pass | 2 | yes | KPC-SOP-002 · Breakdown Response, Work Orders and Return to Service › 9. Decision-Support Tools |
| Q09 | Which spares are critical, and who must approve issuing one? | **FAIL** | 5 | **no** | KPC-SOP-005 · Spares and Stores › 6. Stock Checks |
| Q10 | Ram creeping down on Press 2 when stopped at the top | pass | 1 | yes | KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 5. Ram Drift |

Expected sources:

- Q01: hp02-press-troubleshooting › “Pressure Loss With Rising Oil Temperature”
- Q02: hp02-press-manual › “3.2 Pressure settings” or sop-002-breakdown-work-orders-restart › “6. Safety-Relevant Settings”
- Q03: sop-001-lockout-tagout › “5.1 Press 2”
- Q04: work order on AC-01 mentioning 'discharge temp' | 'overheating' | 'high discharge'
- Q05: vmc-machining-centres-manual › “B-220”
- Q06: cnc-turning-centres-manual › “A-205” or work order on CNC-A1/CNC-A2 mentioning 'A-205' | 'chuck pressure'
- Q07: hp02-press-manual › “2. Specifications” or sop-003-hydraulic-oil-lubrication › “2. Oil Grades”
- Q08: sop-002-breakdown-work-orders-restart › “7. Return to Service”
- Q09: sop-005-spares-and-stores › “4. Critical Spares”
- Q10: hp02-press-troubleshooting › “5. Ram Drift” or work order on HP-02 mentioning 'ram drift' | 'ram creep' | 'ram sinking' | 'ram drifts' | 'ram drifting'

## Out-of-scope probes (informational, not part of the pass mark): 1/2 rejected

| ID | Question | Rejected? | Top result returned |
|---|---|---|---|
| N01 | What is on the canteen menu on Friday? | yes | — |
| N02 | What was Kaveri Precision Components' annual revenue last year? | **no** | KPC-SOP-002 · Breakdown Response, Work Orders and Return to Service › 1. Scope (score 0.187) |
