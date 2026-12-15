# M1 held-out retrieval check

Generated 2026-12-15T19:15:07+00:00 · embedder `tfidf` · single ranked search over manuals, SOPs and work orders (top 5, MMR re-ranking per settings).

**Right source at rank 1–3: 7/10.** (Held-out check; not the M1 done-when.)

hit@1 0.60 · hit@3 0.70 · hit@5 0.80 · MRR 0.658 · right source anywhere in the `ask` view (3 document passages + 3 work orders): 8/10

| ID | Question | Result | Rank | In `ask` view | Top result |
|---|---|---|---|---|---|
| G01 | What chuck clamping pressure range is allowed on the Line A lathes? | pass | 3 | yes | KPC-MAN-CNC · Line A CNC Turning Centres (CNC-A1, CNC-A2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.2 A-205 Chuck pressure low |
| G02 | What is the free air delivery of the compressor? | pass | 1 | yes | KPC-MAN-AC01 · Air Compressor AC-01 — Rotary Screw Compressor: Equipment Manual Excerpt › 2. Specifications |
| G03 | What cleanliness code should the press hydraulic oil meet, and when must the oil be changed? | **FAIL** | 4 | **no** | KPC-SOP-003 · Hydraulic Oil and Lubrication › 1. Scope |
| G04 | A night-shift technician left his padlock on Press 2 and has gone home. Can the lead cut it off? | **FAIL** | — | **no** | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 5. Routine Checks by the Operator |
| G05 | Pump whining and the oil looks foamy on the press | pass | 1 | yes | KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 6. Noisy Pump (Cavitation or Aeration) |
| G06 | Tool changer arm stopped halfway on the VMC | pass | 1 | yes | KPC-MAN-VMC · Line B Vertical Machining Centres (VMC-B1, VMC-B2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.2 B-230 ATC arm not at origin |
| G07 | What daily checks are done on the compressor? | pass | 1 | yes | KPC-SOP-004 · Preventive Maintenance Schedule › 5. Air Compressor AC-01 |
| G08 | Can we fit a different relief valve if the listed one is out of stock? | pass | 1 | yes | KPC-SOP-005 · Spares and Stores › 5. Substitutions |
| G09 | Oil spilled under the lathe. How do we clean it up and dispose of it? | **FAIL** | — | yes | KPC-MAN-CNC · Line A CNC Turning Centres (CNC-A1, CNC-A2): Equipment Manual Excerpt › 1. Scope |
| G10 | Has Press 2 had a light curtain fault after a die change before? | pass | 1 | yes | Work order WO-24-0153 · HP-02 · 2024-07-10 |

Expected sources:

- G01: cnc-turning-centres-manual › “2. Specifications”
- G02: ac01-compressor-manual › “2. Specifications”
- G03: sop-003-hydraulic-oil-lubrication › “4. Sampling and Condition Limits”
- G04: sop-001-lockout-tagout › “7. Removing Another Person's Lock”
- G05: hp02-press-troubleshooting › “6. Noisy Pump” or work order on HP-02 mentioning 'whining' | 'foamy' | 'cavitat'
- G06: vmc-machining-centres-manual › “B-230” or work order on VMC-B1/VMC-B2 mentioning 'B-230' | 'ATC arm'
- G07: sop-004-preventive-maintenance › “5. Air Compressor AC-01”
- G08: sop-005-spares-and-stores › “5. Substitutions”
- G09: sop-003-hydraulic-oil-lubrication › “7. Spills and Disposal”
- G10: work order on HP-02 mentioning 'light curtain' | 'light-curtain'
