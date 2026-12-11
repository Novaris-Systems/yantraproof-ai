# Line A CNC Turning Centres (CNC-A1, CNC-A2): Equipment Manual Excerpt

**Document ID:** KPC-MAN-CNC
**Version:** 2026-02 (synthetic)
**Owner:** Maintenance, Machining (fictional)

## 1. Scope

Covers the two identical 2-axis CNC turning centres on Machining Line A (CNC-A1 and CNC-A2), which turn hubs and flanges from forged blanks. Alarm codes A-xxx are Kaveri's own controller codes. Energy isolation is in KPC-SOP-001 §5.2.

## 2. Specifications

| Item | Value |
|---|---|
| Spindle | 15 kW, 50–3,500 rpm, belt drive (3-belt matched set) |
| Chuck | 8-inch three-jaw hydraulic chuck with rotary cylinder |
| Turret | 12-station, hydraulically clamped |
| Hydraulic unit | 30 bar system pressure, 40 L tank, ISO VG 32 hydraulic oil |
| Chuck clamping pressure | Set per job between 12 and 25 bar (shown on job card) |
| Coolant | 400 L tank, water-soluble cutting fluid at 5–7 % concentration |
| Slideway lubrication | Automatic, every 15 minutes, ISO VG 68 slideway oil, 3 L reservoir |

## 3. Alarms and Fault-Finding

### 3.1 A-101 Spindle overload

The spindle motor current has exceeded its limit for more than 5 seconds. Check first whether the cut is heavier than the program intends (worn insert, wrong offset). If the alarm repeats on a correct cut, suspect slipping or worn spindle belts; belts are replaced as a matched set (KPC-CB-0060). A spindle that is noisy or runs hot at the housing (above 60 °C after 30 minutes) points to bearing wear, which is a major repair (bearing set KPC-CB-0710).

### 3.2 A-205 Chuck pressure low

The pressure switch has seen chuck pressure more than 3 bar below the set value. A workpiece may not be held safely, so the spindle is inhibited. Probable causes, most frequent first:

1. Leaking seals in the rotary cylinder or rotary union (seal kit KPC-CS-0110); oil weeping at the rear of the spindle is the giveaway.
2. Hydraulic unit pressure low: oil level low, suction filter clogged, or pump worn.
3. Pressure switch out of adjustment.

Never raise the clamping pressure above the job card value to clear the alarm. Hands-on checks start after KPC-SOP-001, including bleeding the 30 bar hydraulic unit; the chuck can hold residual pressure.

### 3.3 A-310 Turret clamp not confirmed

The turret has indexed but the clamp proximity switch has not confirmed. Usual causes: coolant and fines on the proximity switch face (clean it; replace switch KPC-CE-0205 if damaged), low hydraulic pressure, or a worn clamping coupling.

### 3.4 A-412 Slideway lube level low

Refill with ISO VG 68 slideway oil only. If the level falls faster than one reservoir per week, look for a broken lube line. If the reservoir is full and the alarm persists, the lube pump (KPC-CL-0080) is the usual cause.

### 3.5 A-520 / A-530 Axis following error (X / Z)

The axis cannot follow its commanded position. Check for a crash or chips jammed at the way covers, then for a damaged encoder cable (cable set KPC-CE-0330), then for a failing servo drive. Following errors after a crash need the maintenance lead's approval before restart, because axis alignment may have been disturbed.

## 4. Coolant Care

Measure concentration daily with the refractometer; keep 5–7 %. Below 4 %, parts and machine tables rust and tool life falls; above 8 %, operators complain of skin irritation. A sour smell means bacterial growth: drain, clean the tank and refill. A coolant pump that hums but delivers no flow is usually jammed with chips at the impeller (pump KPC-CP-0150).

## 5. Dimensional Drift

If diameters drift during the first hour of a shift, check that the spindle warm-up program (10 minutes) was run. Drift that continues after warm-up points to turret clamping or insert wear rather than the machine geometry.
