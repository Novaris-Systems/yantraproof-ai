# Breakdown Response, Work Orders and Return to Service

**Document ID:** KPC-SOP-002
**Version:** 2026-05 (synthetic)
**Owner:** Maintenance Manager (fictional)

## 1. Scope

Sets out how a breakdown is reported, prioritised, approved, repaired, returned to service and recorded at Kaveri Precision Components. It applies to every asset in the register (KPC-KB-000) and to any decision-support tool that drafts work orders.

## 2. Roles

- **Technician** — diagnoses, drafts the work order, carries out the approved work, records the actual fix.
- **Maintenance lead** (one per shift) — approves, edits or rejects work orders; approves spare reservations; authorises restart; closes work orders.
- **Maintenance manager** — approves the issue of critical spares (KPC-SOP-005 §4) and any repair expected to exceed 24 hours of downtime.
- **Production supervisor** — accepts the machine back into production after restart is authorised.
- **Quality inspector** — inspects first-off parts where section 7 requires it.

## 3. Reporting a Breakdown

The operator reports the fault to the shift technician by tablet or breakdown slip with: asset ID, what was seen, heard or smelt, any alarm code, the time it started, and what the machine was doing. "Press 2 losing pressure, oil warm" is a valid report; the technician adds detail during diagnosis.

## 4. Priority Classes and Response Targets

| Priority | Meaning | Technician at machine within |
|---|---|---|
| P1 | Safety risk, or a bottleneck asset stopped with no workaround (Press 2, AC-01) | 15 minutes |
| P2 | Line stopped with a workaround, or a quality risk | 1 hour |
| P3 | Degraded performance, machine still running | Same shift |
| P4 | Planned or opportunity work | Planned date |

## 5. Work Order Approval

1. Every repair is done against a work order. The technician (or a decision-support tool) drafts it: asset, symptom, probable cause, planned checks, planned fix, spares needed, estimated downtime.
2. **No work starts until the maintenance lead has approved the work order.** The lead may approve it as drafted, edit it, or reject it with a reason. The only exception is an immediate make-safe action (stopping the machine, isolating it under KPC-SOP-001, containing a spill), which is recorded on the work order afterwards.
3. Spares may be reserved only against an approved work order (KPC-SOP-005 §3).
4. If diagnosis shows the work needs to change, the technician revises the work order and the lead approves the revision before the new work starts.

## 6. Safety-Relevant Settings and Devices

Relief-valve settings, pressure-switch settings, safety light curtains, interlocks and emergency stops are safety-relevant. A setting may be changed only with the maintenance lead's approval recorded on the work order, and the new value must be written on the work order. Bypassing, muting or removing a safety device to keep production running is never permitted.

## 7. Return to Service (Restart Authorisation)

A technician may not hand a machine back to production on their own authority. After the repair:

1. The technician removes their LOTO locks under KPC-SOP-001 step 8 and runs the asset-specific checks below.
2. The maintenance lead authorises restart on the work order.
3. The production supervisor accepts the machine.

Asset-specific checks:

- **Press 2 (HP-02):** five trial strokes in setting mode, rated pressure confirmed on gauge PG-1, light-curtain test with the test rod, ram drift test if the hydraulic circuit was opened, and a first-off part checked by the quality inspector.
- **CNC-A1/A2 and VMC-B1/B2:** dry run of the program, then a first-piece inspection by the quality inspector before batch production.
- **AC-01:** one full load–unload cycle observed (6.5 / 7.5 bar), no leaks, discharge temperature stable below 90 °C.

## 8. Closing a Work Order

Before closing, the technician records the cause actually found, the fix, the parts used (part number and quantity), the downtime in hours and any tip for whoever meets the fault next. The maintenance lead checks the record and closes the work order. Closed work orders form the plant's repair history and are searchable by all technicians.

## 9. Decision-Support Tools

A decision-support tool may draft work orders, propose probable causes and checks, and look up spares. It may not issue a work order, reserve spares or instruct a restart; each of those needs the human approval in sections 5 to 7. Every draft and every human decision is logged.
