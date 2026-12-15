# M1 held-out retrieval check

Generated 2026-12-15T19:15:21+00:00 · embedder `tfidf` · single ranked search over manuals, SOPs and work orders (top 5, MMR re-ranking per settings).

**Right source at rank 1–3: 10/10.** (Held-out check; not the M1 done-when.)

hit@1 0.60 · hit@3 1.00 · hit@5 1.00 · MRR 0.767 · right source anywhere in the `ask` view (3 document passages + 3 work orders): 10/10

| ID | Question | Result | Rank | In `ask` view | Top result |
|---|---|---|---|---|---|
| H01 | Press 2 HMI shows 230 bar but the gauge shows 250 bar. Which one do I trust? | pass | 1 | yes | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 3. Hydraulic System › 3.2 Pressure settings |
| H02 | At what oil temperature does Press 2 trip? | pass | 2 | yes | KPC-MAN-HP02 · Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt › 5. Routine Checks by the Operator |
| H03 | The compressor restarted by itself while I was working on it. What does the LOTO SOP say for AC-01? | pass | 1 | yes | KPC-SOP-001 · Lockout–Tagout (LOTO) and Energy Isolation › 5. Asset Energy Sources and Isolation Points › 5.4 Air compressor AC-01 |
| H04 | How often should the compressor oil separator element be changed? | pass | 2 | yes | KPC-MAN-AC01 · Air Compressor AC-01 — Rotary Screw Compressor: Equipment Manual Excerpt › 4. Fault-Finding › 4.3 Oil carry-over into the air lines |
| H05 | Line A lathe turret won't clamp after indexing | pass | 1 | yes | KPC-MAN-CNC · Line A CNC Turning Centres (CNC-A1, CNC-A2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.3 A-310 Turret clamp not confirmed |
| H06 | Servo overheat alarm on the VMC in summer afternoons. Has this happened before? | pass | 3 | yes | KPC-MAN-VMC · Line B Vertical Machining Centres (VMC-B1, VMC-B2): Equipment Manual Excerpt › 3. Alarms and Fault-Finding › 3.5 B-420 Axis servo overheat |
| H07 | Who approves deferring a preventive maintenance task a second time? | pass | 1 | yes | KPC-SOP-004 · Preventive Maintenance Schedule › 6. Missed or Deferred PM |
| H08 | Coolant smells sour on the lathe and the parts are rusting | pass | 1 | yes | Work order WO-25-0013 · CNC-A1 · 2025-01-28 |
| H09 | Is it OK to bypass the light curtain to finish this shift's blanks? | pass | 3 | yes | Work order WO-24-0153 · HP-02 · 2024-07-10 |
| H10 | Water in the air lines and the receiver drain keeps blowing | pass | 1 | yes | Work order WO-24-0103 · AC-01 · 2024-04-18 |

Expected sources:

- H01: hp02-press-manual › “3.2 Pressure settings” or work order on HP-02 mentioning 'transducer' | 'HMI'
- H02: hp02-press-manual › “3.3 Oil temperature limits”
- H03: sop-001-lockout-tagout › “5.4 Air compressor AC-01”
- H04: ac01-compressor-manual › “3. Service Intervals” or sop-004-preventive-maintenance › “5. Air Compressor AC-01”
- H05: cnc-turning-centres-manual › “A-310” or work order on CNC-A1/CNC-A2 mentioning 'A-310' | 'turret'
- H06: work order on VMC-B1/VMC-B2 mentioning 'B-420' | 'servo overheat'
- H07: sop-004-preventive-maintenance › “6. Missed or Deferred PM”
- H08: cnc-turning-centres-manual › “4. Coolant Care” or work order on CNC-A1/CNC-A2 mentioning 'coolant smell' | 'sour' | 'rust'
- H09: hp02-press-manual › “4. Safety Devices” or sop-002-breakdown-work-orders-restart › “6. Safety-Relevant Settings” or hp02-press-troubleshooting › “7. Press Will Not Cycle”
- H10: ac01-compressor-manual › “4.2 Low plant air pressure” or work order on AC-01 mentioning 'drain'
