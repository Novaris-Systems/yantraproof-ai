# Press 2 (HP-02) — Troubleshooting Guide

**Document ID:** KPC-MAN-HP02-T
**Version:** 2026-04 (synthetic)
**Owner:** Maintenance, Press Shop (fictional)

## 1. How to Use This Guide

Each fault below lists observation checks first and hands-on checks second. Observation checks are done from outside the guards with the press stopped in a safe state or running in setting mode: reading gauges and the HMI, listening, and taking surface temperatures with an infrared thermometer. Any check that needs a guard, cover, panel, hose or valve opened is a hands-on check and starts only after lockout–tagout under KPC-SOP-001, including bleeding the pilot accumulator and inserting the ram safety blocks.

Causes are listed in the order they have most often been found on Press 2. Settings and limits are in KPC-MAN-HP02.

## 2. Pressure Loss With Rising Oil Temperature

Symptom: the press does not reach rated force (below 250 bar on PG-1), or pressure falls away during the hold, and the oil temperature climbs towards the 60 °C alarm. Oil that is being forced through a gap instead of doing work turns its energy into heat, so pressure loss and warm oil together point to internal leakage.

Probable causes, most frequent first:

1. **Main relief valve passing oil** — worn poppet or seat, or a setting that has drifted. Observation check: during a pressing stroke the relief valve body runs more than 15 °C hotter than the valve block around it, and the pressure stalls at the same value each stroke.
2. **Main pump wear** — the pump can no longer hold pressure against its own internal leakage. Observation check: pump noise higher than usual; slow pressure build. Hands-on check: case drain flow above 3 L/min at 200 bar (a healthy pump measures about 1 L/min).
3. **Main cylinder piston seal bypass** — oil leaks across the piston inside the cylinder. Observation check: the ram drifts down when stopped (section 5) and the cylinder barrel is warmer than usual.
4. **Oil already too hot from a cooling problem** — if the temperature rose first and pressure only fell later, treat it as section 3, because thin oil increases internal leakage everywhere.

Typical fixes: replace the relief valve cartridge (KPC-HV-0270) and re-set to 270 bar with the maintenance lead's approval; exchange the pump (KPC-HP-0045); replace the piston seal kit (KPC-HS-0250). Record the actual cause on the work order; pressure loss with warm oil has more than one cause on this press.

## 3. Oil Overheating Without Pressure Loss

Symptom: oil temperature reaches the 60 °C alarm or the 65 °C trip while pressing force is normal.

Probable causes:

1. **Oil cooler fouled on the water side** (scale from cooling-tower water) — observation check: oil temperature drop across the cooler is less than 5 °C at full load while water is flowing.
2. **Low cooling-water flow** — strainer on the cooling-tower line blocked or the valve partly closed; water outlet temperature barely higher than inlet.
3. **Return-line filter clogged** — red indicator; the bypass opens and heats the oil.
4. **High ambient temperature** in April to June combined with long runs at full tonnage.

Typical fixes: descale the plate cooler and replace its gasket set (KPC-HC-0012); clean the water-line strainer; replace the return filter element (KPC-HF-0010).

## 4. Slow Pressure Build or Slow Ram

1. **Cold oil** below 25 °C at shift start — the warm-up cycle has not finished, or the tank heater or its thermostat (KPC-HE-0031) has failed.
2. **Low oil level or clogged suction strainer** — leads to cavitation (section 6).
3. **Pump wear** — see section 2, cause 2.
4. **Proportional or directional valve fault** — sluggish spool; check the solenoid supply on the HMI diagnostics page.

## 5. Ram Drift

Test: ram at top dead centre, pump off, mark the ram position. Drift of more than 5 mm in 10 minutes is a fault and the press must not be used for setting work until it is fixed.

- Drift only with the pump off, pressing force normal → **counterbalance valve** leaking (cartridge KPC-HV-0310).
- Drift together with pressure loss under load and a warm cylinder → **piston seal bypass** (seal kit KPC-HS-0250).

Never work under a drifting ram. Insert both ram safety blocks before any hands-on check.

## 6. Noisy Pump (Cavitation or Aeration)

Symptom: whining or rattling from the pump, jerky ram, milky or foamy oil. Probable causes: oil level low, suction strainer clogged (KPC-HF-0125), air drawn in at a loose suction fitting, oil too cold. Running a cavitating pump damages it within hours; stop and report as a breakdown.

## 7. Press Will Not Cycle

1. **Light-curtain fault** — fault lamp on the receiver; usually dirt or misalignment after die change. Clean, realign, test with the test rod. Never bypass.
2. **Solenoid not energising** — HMI shows the output on but the valve does not shift; check the coil (KPC-HE-0024) and plug.
3. **Interlock open** — rear guard switch or ram-block storage switch not made.
4. **Oil temperature trip** — see section 3.

## 8. External Leaks

Oil under the press with normal pressure is usually a hose or fitting. Do not search for a leak by hand on a pressurised line: pinhole leaks at 250 bar can inject oil through skin. Isolate and bleed first under KPC-SOP-001, then inspect. Pressure-line hose assembly: KPC-HH-0034.
