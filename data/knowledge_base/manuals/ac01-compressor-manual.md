# Air Compressor AC-01 — Rotary Screw Compressor: Equipment Manual Excerpt

**Document ID:** KPC-MAN-AC01
**Version:** 2026-03 (synthetic)
**Owner:** Maintenance, Utilities (fictional)

## 1. Scope

Covers the plant air compressor AC-01, its air receiver and dryer. AC-01 supplies the VMC tool-unclamp cylinders, the Press 2 die cushion and all air tools. When plant pressure falls, faults appear on other machines first (for example alarm B-240 or B-220 on the VMCs). Energy isolation is in KPC-SOP-001 §5.4.

## 2. Specifications

| Item | Value |
|---|---|
| Type | Oil-injected single-stage rotary screw, belt drive |
| Motor | 37 kW |
| Free air delivery | 6.0 m³/min at 7.5 bar(g) |
| Load / unload pressure | 6.5 / 7.5 bar(g) |
| Air receiver | 2,000 L, safety valve set at 8.5 bar(g) |
| Normal discharge temperature | 75–90 °C |
| High-temperature warning / trip | 100 °C / 110 °C |
| Compressor oil | Synthetic rotary-screw compressor oil, 18 L charge |
| Dryer | Refrigerated, pressure dew point +3 °C |

AC-01 restarts automatically when pressure falls to the load setting. A compressor that has stopped is not necessarily isolated.

## 3. Service Intervals

| Item | Interval |
|---|---|
| Air filter element (KPC-AF-0030) | 2,000 h, or when the differential indicator shows red |
| Oil filter (KPC-AF-0040) | 2,000 h |
| Oil separator element (KPC-AF-0050) | 4,000 h, or when separator pressure drop exceeds 1 bar |
| Compressor oil change | 4,000 h |
| Cooler fins cleaned | Monthly; check weekly in dusty months |
| Drive belts checked | Monthly; set of two (KPC-AB-0015) |

## 4. Fault-Finding

### 4.1 High discharge temperature (warning at 100 °C, trip at 110 °C)

Probable causes, most frequent first:

1. **Cooler fins clogged** with dust and fluff — airflow through the combined oil/air cooler is blocked.
2. **Oil level low** — check the sight glass with the compressor stopped and depressurised; look for leaks at the oil cooler hoses (KPC-AH-0022).
3. **Thermostatic valve stuck** — oil bypasses the cooler (valve element KPC-AV-0110). Observation check: cooler inlet pipe hot but cooler core cool.
4. **Compressor room too hot** — ventilation fan off or louvres closed; room above 40 °C.
5. **Oil filter clogged** — reduces oil flow to the screw.

### 4.2 Low plant air pressure

1. **Air leaks** in the plant network — demand exceeds what AC-01 can deliver; hissing at quick couplings and hoses, compressor never unloads.
2. **Inlet valve not opening fully** — compressor loaded but delivery low (service kit KPC-AV-0120).
3. **Air filter blocked** — red differential indicator.
4. **Condensate drain stuck open** — continuous blow at the receiver drain (drain valve KPC-AV-0130).
5. **Belt slip** — squeal at start, smell of rubber.

### 4.3 Oil carry-over into the air lines

Oil in the VMC FRL bowls or at air tools means the separator element has failed or the scavenge line is blocked. Replace the separator (KPC-AF-0050) and check the scavenge line orifice. Drain and clean downstream FRLs afterwards.

### 4.4 Safety valve lifting on the receiver

The receiver safety valve lifts at 8.5 bar. If it lifts, the compressor did not unload at 7.5 bar: suspect the pressure sensor or its setting. Never plug or gag a safety valve.

## 5. Hot Surfaces and Stored Pressure

Oil and discharge pipework run at up to 90 °C. After stopping, allow 30 minutes before touching internal parts. The separator tank holds pressure after shutdown until the blow-down valve has vented it; confirm 0 bar on the separator gauge before opening any oil fill plug.
