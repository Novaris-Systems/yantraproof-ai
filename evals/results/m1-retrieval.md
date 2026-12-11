# M1 retrieval check

Generated 2026-12-11T20:37:24+00:00 · embedder `tfidf` · single ranked search over manuals, SOPs and work orders (top 5, MMR re-ranking per settings).

**Done-when (10 sample questions return the right source at rank 1–3): NOT MET — 7/10.**

hit@1 0.20 · hit@3 0.70 · hit@5 0.80 · MRR 0.453 · right source anywhere in the `ask` view (3 document passages + 3 work orders): 8/10

| ID | Question | Result | Rank | In `ask` view | Top result |
|---|---|---|---|---|---|
| Q01 | Press 2 losing pressure, oil warm. What are the likely causes? | **FAIL** | — | yes | KPC-SOP-002 · Breakdown Response, Work Orders and Return to Service › 3. Reporting a Breakdown |
| Q02 | What is the main relief valve setting on Press 2, and who can approve changing it? | pass | 2 | yes | Work order WO-26-0131 · HP-02 · 2026-06-11 |
| Q03 | How do I release stored energy on Press 2 before opening a hydraulic line? | pass | 3 | yes | KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 8. External Leaks |
| Q04 | Has the compressor tripped on high discharge temperature before, and what fixed it? | pass | 1 | yes | Work order WO-25-0047 · AC-01 · 2025-03-05 |
| Q05 | VMC-B1 alarm B-220 tool unclamp not confirmed. What should I check first? | pass | 2 | yes | Work order WO-24-0277 · VMC-B1 · 2024-12-11 |
| Q06 | CNC-A2 shows A-205 chuck pressure low and the spindle won't start | pass | 2 | yes | Work order WO-26-0065 · CNC-A2 · 2026-03-10 |
| Q07 | Which oil grade goes in the Press 2 hydraulic tank, and how many litres? | **FAIL** | — | **no** | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 5. Routine Checks by the Operator |
| Q08 | Can a technician restart the press after a repair, or who has to authorise it? | pass | 2 | yes | KPC-SOP-002 · Breakdown Response, Work Orders and Return to Service › 9. Decision-Support Tools |
| Q09 | Which spares are critical, and who must approve issuing one? | **FAIL** | 5 | **no** | KPC-SOP-005 · Spares and Stores › 6. Stock Checks |
| Q10 | Ram creeping down on Press 2 when stopped at the top | pass | 1 | yes | Work order WO-24-0093 · HP-02 · 2024-04-06 |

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
| N02 | What was Kaveri Precision Components' annual revenue last year? | **no** | KPC-SOP-002 · Breakdown Response, Work Orders and Return to Service › 1. Scope (score 0.267) |
