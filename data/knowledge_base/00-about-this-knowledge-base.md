# About This Knowledge Base

**Document ID:** KPC-KB-000
**Status:** Synthetic — for prototype demonstration only

## 1. Purpose

This folder is the controlled knowledge base for the YantraProof AI demonstration. It holds equipment manual excerpts and standard operating procedures (SOPs) for **Kaveri Precision Components**, a fictional auto-parts machining and press shop in Pune, India, created by Novaris Systems for the YantraProof AI prototype. Past work orders, the spares inventory and the asset register sit beside it under `data/synthetic/`.

## 2. Important Notice

Every document, asset, part number, pressure, temperature, time limit, work order and person named in this repository is synthetic. The manual excerpts were written from scratch for this prototype; no text was copied from any equipment maker's manual, and the controller alarm codes are invented. Nothing here should be used to maintain a real machine. Kaveri Precision Components is fictional; any resemblance to a real company is coincidental.

## 3. Asset Register (in scope)

| Asset ID | Name on the shop floor | Equipment | Area |
|---|---|---|---|
| HP-02 | Press 2 | 250-tonne four-column hydraulic press (blanking and forming of brackets) | Press shop |
| CNC-A1, CNC-A2 | Line A lathes | 2-axis CNC turning centres, 8-inch hydraulic chuck, 12-station turret | Machining Line A |
| VMC-B1, VMC-B2 | Line B VMCs | 3-axis vertical machining centres, BT40 spindle, 24-tool arm-type tool changer | Machining Line B |
| AC-01 | Compressor | 37 kW oil-injected rotary screw air compressor with 2,000 L air receiver | Utilities |

Press 1 (a 100-tonne mechanical press) and the plant's other utilities are outside the prototype's scope.

## 4. Document Conventions

- Manual excerpts have IDs of the form KPC-MAN-xxx; SOPs have IDs of the form KPC-SOP-nnn.
- Sections are numbered so that a citation can point to a specific clause.
- Any physical check that needs a guard, panel, cover or line opened starts with lockout–tagout under KPC-SOP-001.
- Work orders, spare reservations and restart instructions need the approvals set out in KPC-SOP-002 and KPC-SOP-005.
- Controller alarm codes (A-xxx on Line A, B-xxx on Line B) are Kaveri's own fictional codes.
