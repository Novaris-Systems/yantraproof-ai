# Press 2 (HP-02) — 250-Tonne Hydraulic Press: Equipment Manual Excerpt

**Document ID:** KPC-MAN-HP02
**Version:** 2026-04 (synthetic)
**Owner:** Maintenance, Press Shop (fictional)

## 1. Scope

Covers the construction, hydraulic system, settings and safety devices of Press 2 (asset HP-02), the 250-tonne four-column hydraulic press used for blanking and forming steel brackets. Fault-finding is in KPC-MAN-HP02-T. Energy isolation is in KPC-SOP-001.

Press 2 feeds both machining lines with blanks, so a Press 2 stoppage is treated as a P1 breakdown under KPC-SOP-002.

## 2. Specifications

| Item | Value |
|---|---|
| Rated force | 250 t (2,450 kN) |
| System pressure at rated force | 250 bar |
| Main relief valve setting | 270 bar (sealed) |
| Ram stroke | 600 mm |
| Approach speed / pressing speed / return speed | 180 / 12 / 150 mm/s |
| Main pump | Variable-displacement axial piston pump, 30 kW motor |
| Hydraulic oil | ISO VG 46 anti-wear hydraulic oil (HLP 46) |
| Tank capacity | 600 litres (normal level: middle of the sight glass) |
| Oil cooler | Water-cooled plate heat exchanger on the plant cooling-tower circuit |
| Tank heater | 3 kW immersion heater, thermostat set to 25 °C |
| Die cushion | Pneumatic, 6 bar plant air |

## 3. Hydraulic System

### 3.1 Circuit overview

The pump draws oil through a 125 µm suction strainer and delivers it through a 6 µm pressure-line filter to the main directional valve block. The main cylinder is a single double-acting cylinder; a counterbalance valve holds the ram at top dead centre when the pump is off. Return oil passes through the oil cooler and a 10 µm return-line filter with a clogging indicator that turns red at 2.5 bar differential pressure. A 4-litre nitrogen-charged pilot accumulator (pre-charge 90 bar) supplies the pilot circuit.

### 3.2 Pressure settings

- Working pressure at rated force: 250 bar, read on gauge PG-1 at the valve block and on the HMI.
- Main relief valve: set at 270 bar and sealed with a wire seal. Breaking the seal or changing the setting is only allowed with the maintenance lead's approval under KPC-SOP-002 §6 and must be recorded on the work order.
- Pilot pressure: 40 bar, gauge PG-2.
- The HMI tonnage reading comes from pressure transducer PT-1. If PT-1 and gauge PG-1 disagree by more than 10 bar, trust the gauge and suspect the transducer.

### 3.3 Oil temperature limits

| Condition | Oil temperature |
|---|---|
| Minimum for full-tonnage work | 25 °C |
| Normal operating band | 40–55 °C |
| High-temperature alarm | 60 °C |
| Automatic trip (pump stops) | 65 °C |

Below 25 °C the press runs a 10-minute warm-up cycle at low pressure. Above 55 °C oil viscosity falls, internal leakage rises and pressure holding becomes less stable.

## 4. Safety Devices

- Type 4 safety light curtain across the die area; the press will not cycle while the curtain is interrupted or faulted.
- Two-hand control for setting mode.
- Two mechanical ram safety blocks stored on the left column; they must be inserted under the ram before anyone places hands or tools between the dies (KPC-SOP-001 §5.1).
- Emergency stop buttons on the control desk and on both rear columns.

Safety devices must never be bypassed to keep production running. A faulty light curtain is repaired, tested with the test rod, and the repair recorded before the press returns to service.

## 5. Routine Checks by the Operator

At the start of each shift the operator checks the oil level in the sight glass, the oil temperature on the HMI, the return-filter indicator, visible leaks under the press, and the light-curtain test with the test rod. Any abnormality is reported as a breakdown or defect under KPC-SOP-002.
