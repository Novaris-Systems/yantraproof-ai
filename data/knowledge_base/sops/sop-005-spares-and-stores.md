# Spares and Stores

**Document ID:** KPC-SOP-005
**Version:** 2026-03 (synthetic)
**Owner:** Stores and Maintenance Manager (fictional)

## 1. Scope

Covers how maintenance spares are numbered, reserved, issued, substituted and returned. Current stock levels are held in the spares inventory (`data/synthetic/spares_inventory.csv`), which is updated at each issue and receipt.

## 2. Part Numbering

Maintenance spares carry Kaveri part numbers of the form KPC-XX-nnnn. The two letters show the family: HV hydraulic valves, HS hydraulic seals, HP hydraulic pumps, HF hydraulic filters, HC coolers, HE hydraulic electrical parts, HH hoses, CB/CS/CE/CP/CL turning-centre parts, VS/VE/VT/VA machining-centre parts, AF/AV/AH/AB compressor parts, and OIL for lubricants.

## 3. Reserving and Issuing Spares

1. Spares are reserved only against a work order that the maintenance lead has approved (KPC-SOP-002 §5).
2. Stores issue the reserved quantity to the technician named on the work order and record the issue.
3. Unused parts are returned to stores within one shift and the reservation is released.
4. A decision-support tool may check stock and propose a reservation; it may not reserve or issue parts.

## 4. Critical Spares

A critical spare is one whose absence would stop a bottleneck asset for longer than a shift, or whose lead time exceeds 14 days. Critical spares are flagged in the inventory and kept at a minimum stock of at least one.

- Issuing a critical spare needs the maintenance manager's approval in addition to the approved work order, because it drops stock below the safety level.
- When a critical spare is issued, stores raise a replenishment order the same day.

Critical spares include the Press 2 main relief valve cartridge, main cylinder piston seal kit and main pump exchange unit, the Line A spindle bearing set, and the AC-01 oil separator element and thermostatic valve element.

## 5. Substitutions

A different part may be fitted in place of the listed part only with the maintenance lead's approval recorded on the work order. Substitutes for safety-relevant parts (relief valves, light-curtain components, pressure switches) are not permitted.

## 6. Stock Checks

Stores count critical spares monthly and all other spares quarterly. Any difference is reported to the maintenance manager.
