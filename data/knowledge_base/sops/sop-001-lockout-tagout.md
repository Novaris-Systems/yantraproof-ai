# Lockout–Tagout (LOTO) and Energy Isolation

**Document ID:** KPC-SOP-001
**Version:** 2026-01 (synthetic)
**Owner:** Health, Safety & Environment (fictional)

## 1. Scope

Applies to every maintenance, cleaning, setting or fault-finding task at Kaveri Precision Components that needs a guard, cover, panel, hose or valve opened, or a body part placed where a machine could move. It covers electrical, hydraulic, pneumatic, gravity and thermal energy, including energy stored after the machine has stopped.

## 2. Roles

- **Authorised person** — a trained technician who applies and removes their own lock and tag.
- **Affected person** — an operator or anyone else working in the area; told before isolation and before restart.
- **Maintenance lead** — approves group lockouts, the removal of another person's lock, and any deviation from this SOP.
- **HSE officer** — jointly approves lock removal when the lock owner is absent (section 7).

## 3. General Rules

1. Every person working on the machine fits their own padlock and tag. One lock per person, one key per lock.
2. A stopped machine is not an isolated machine. Interlocks, emergency stops and HMI "off" buttons are not isolation points.
3. Never start a hands-on check before step 7 (verify zero energy) is complete.
4. Hydraulic oil above 50 °C and compressor parts above 60 °C are a burn hazard: wait for them to cool or wear heat-resistant gloves.

## 4. The Eight Steps

1. **Prepare** — identify all energy sources for the asset from section 5.
2. **Notify** — tell the operator and the shift supervisor that the machine is being isolated.
3. **Shut down** — stop the machine with its normal controls; bring moving parts to rest at a safe position.
4. **Isolate** — open the electrical isolator and close every isolation valve listed in section 5.
5. **Lock and tag** — fit personal padlocks and tags to every isolation point.
6. **Release stored energy** — bleed accumulators, vent air, lower or block parts held up by hydraulics or counterweights, and let hot parts cool.
7. **Verify zero energy** — try to start the machine from its controls, then return the controls to off; confirm 0 bar on the listed gauges.
8. **Work, then restore** — after work: tools removed, guards refitted, people clear, affected persons told; each person removes only their own lock. Restart then needs authorisation under KPC-SOP-002 §7.

## 5. Asset Energy Sources and Isolation Points

### 5.1 Press 2 (HP-02)

- Electrical: main isolator MCC-P2 in the press-shop panel room.
- Hydraulic: stop the pump; bleed the 4-litre pilot accumulator through bleed valve BV-3 until gauge PG-2 reads 0 bar; confirm PG-1 reads 0 bar.
- Gravity: lower the ram onto the die, or insert both mechanical ram safety blocks before working under the ram. Never rely on the counterbalance valve alone.
- Pneumatic: close die-cushion air valve AV-P2 and vent the cushion to 0 bar.
- Thermal: hydraulic oil may be above 50 °C after a long run.

### 5.2 Line A turning centres (CNC-A1, CNC-A2)

- Electrical: machine main isolator.
- Hydraulic: stop the 30 bar hydraulic unit and bleed through the gauge valve until 0 bar; the chuck's rotary cylinder can hold residual pressure.
- Coolant pump and chip conveyor are fed from the machine isolator.

### 5.3 Line B machining centres (VMC-B1, VMC-B2)

- Electrical: machine main isolator.
- Pneumatic: close the ball valve upstream of the FRL and vent machine air to 0 bar; the drawbar and ATC are air operated.
- Gravity: the Z axis carries the spindle head; rest it on a wooden block before working under it.

### 5.4 Air compressor AC-01

- Electrical: isolator DB-U1 in the utilities room. AC-01 restarts automatically on pressure demand, so an electrical lock is mandatory even for a short check.
- Pressure: close receiver outlet valve RV-1; confirm the separator gauge reads 0 bar after blow-down.
- Thermal: allow 30 minutes for oil and pipework to cool.

## 6. Shift Change

If work continues across a shift change, the incoming technician fits their lock before the outgoing technician removes theirs, so the machine is never left without a lock.

## 7. Removing Another Person's Lock

Only when the lock owner cannot be reached, after the maintenance lead and the HSE officer have both confirmed the person is not at the machine, and the removal is recorded in the LOTO register.

## 8. Checks That Do Not Need LOTO

Reading gauges and the HMI, listening for noise, checking temperatures with an infrared thermometer, and watching the machine run in its normal or setting mode from outside the guards do not need LOTO, provided no guard is opened and no body part enters a danger zone.
