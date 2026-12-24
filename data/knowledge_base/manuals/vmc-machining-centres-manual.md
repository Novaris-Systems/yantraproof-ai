# Line B Vertical Machining Centres (VMC-B1, VMC-B2): Equipment Manual Excerpt

**Document ID:** KPC-MAN-VMC
**Version:** 2026-02 (synthetic)
**Owner:** Maintenance, Machining (fictional)

## 1. Scope

Covers the two identical 3-axis vertical machining centres on Machining Line B (VMC-B1 and VMC-B2), which drill and mill flanges and brackets. Alarm codes B-xxx are Kaveri's own controller codes. Energy isolation is in KPC-SOP-001 §5.3.

## 2. Specifications

| Item | Value |
|---|---|
| Spindle | BT40 taper, 11 kW, up to 8,000 rpm |
| Tool clamping | Disc-spring drawbar; pneumatic unclamp cylinder |
| Automatic tool changer (ATC) | 24-tool magazine, double-arm changer |
| Air supply | Plant air from AC-01 through the machine's filter-regulator (FRL), regulated to 6 bar |
| Minimum air pressure | 5.5 bar at the FRL (below this, alarm B-240) |
| Slideway lubrication | Automatic, ISO VG 68 slideway oil, 2 L reservoir with inline filter |
| Electrical cabinet | Filter-fan cooled; filter mat cleaned monthly |

## 3. Alarms and Fault-Finding

### 3.1 B-220 Tool unclamp not confirmed

The drawbar did not reach the unclamp position during a tool change, so the ATC stops with the tool in the spindle. Check, in this order:

1. **Air pressure at the machine's FRL gauge.** The unclamp cylinder needs at least 5.5 bar. Low plant air from the compressor (AC-01) is the most common cause, and it often shows on both VMCs at once.
2. **Unclamp cylinder seals** — air hissing from the top of the spindle head during unclamp (seal kit KPC-VS-0090).
3. **Unclamp position sensor** out of adjustment.
4. **Disc springs** fatigued or broken — tool pull-out force low; check with the pull-force gauge.

Hands-on checks inside the spindle head start after KPC-SOP-001 §5.3, which includes venting the machine air and resting the Z axis on a block.

### 3.2 B-230 ATC arm not at origin

The changer arm has stopped away from its home position. Usual causes: the arm's cam proximity switch has worked loose, or the ATC motor brake is worn and the arm overruns (brake KPC-VE-0140). Do not jog the arm by hand with power on.

### 3.3 B-240 Air pressure low

Air pressure at the FRL has fallen below 5.5 bar. Check whether the compressor is loaded and plant pressure is normal; if the plant is normal, drain the FRL bowl and replace a blocked filter element (KPC-VA-0020).

### 3.4 B-310 Slideway lube fault

Low level or no pressure rise during the lube cycle. Refill; if it persists, replace the inline lube filter (KPC-CL-0081).

### 3.5 B-420 Axis servo overheat

The axis drive in the electrical cabinet has overheated. Usual causes: a clogged cabinet filter mat or a failed cabinet fan (KPC-VE-0055), most often in April to June.

### 3.6 B-500 Spindle orientation fault

The spindle did not stop at its orientation angle for a tool change. Usual cause: the orientation sensor gap has opened or the sensor face is contaminated.

## 4. Spindle Taper Care

Chips or coolant residue in the BT40 taper cause runout and chatter. Clean the taper and tool shanks at each shift start. Pull studs are replaced every 12 months or when worn (KPC-VT-0040); a worn pull stud can let a tool drop.
