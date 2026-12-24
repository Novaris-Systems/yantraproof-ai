"""Generate the synthetic repair history for Kaveri Precision Components.

    python scripts/generate_synthetic_data.py            # rewrites data/synthetic/*.csv

Deterministic (fixed seed), so the committed CSVs can be regenerated and
diffed. Every record is invented. The fault library below is written to be
consistent with the manual excerpts and SOPs in data/knowledge_base/: same
asset IDs, alarm codes, settings and part numbers.

Outputs
-------
assets.csv            asset register (6 assets)
spares_inventory.csv  maintenance spares with stock, minimum stock, lead time, critical flag
work_orders.csv       ~150 closed work orders, 2024-01 to 2026-11:
                      id, date, asset, symptom, cause_found, fix, parts_used, downtime_hours, technician
shift_logs.csv        shift notes, 1 Sep – 15 Dec 2026 (added in M2; own random seed, so the
                      work orders above are unchanged): date, shift, asset, logged_by, note
cause_codes.csv       cause-code taxonomy (added in M2): code, description, family
work_order_cause_codes.csv  the cause code a maintenance lead assigned when closing each
                      work order (added in M2; derived from the generator's fault library,
                      no random draws): id, cause_code
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

SEED = 20261212
OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic"

ASSETS = [
    # asset_id, floor_name, description, area, criticality
    ("HP-02", "Press 2", "250-tonne four-column hydraulic press", "Press shop", "A"),
    ("CNC-A1", "Line A lathe 1", "2-axis CNC turning centre, 8-inch hydraulic chuck", "Machining Line A", "B"),
    ("CNC-A2", "Line A lathe 2", "2-axis CNC turning centre, 8-inch hydraulic chuck", "Machining Line A", "B"),
    ("VMC-B1", "Line B VMC 1", "3-axis vertical machining centre, BT40, 24-tool ATC", "Machining Line B", "B"),
    ("VMC-B2", "Line B VMC 2", "3-axis vertical machining centre, BT40, 24-tool ATC", "Machining Line B", "B"),
    ("AC-01", "Compressor", "37 kW oil-injected rotary screw air compressor, 2,000 L receiver", "Utilities", "A"),
]

SPARES = [
    # part_no, description, used_on, on_hand, min_stock, unit, location, lead_time_days, critical
    ("KPC-HV-0270", "Main relief valve cartridge, 270 bar", "HP-02", 1, 1, "ea", "Stores R2-A1", 28, "Y"),
    ("KPC-HV-0310", "Counterbalance valve cartridge", "HP-02", 1, 1, "ea", "Stores R2-A1", 21, "N"),
    ("KPC-HS-0250", "Main cylinder piston seal kit", "HP-02", 1, 1, "kit", "Stores R2-A2", 35, "Y"),
    ("KPC-HS-0251", "Main cylinder rod seal kit", "HP-02", 2, 1, "kit", "Stores R2-A2", 35, "N"),
    ("KPC-HP-0045", "Axial piston pump, exchange unit", "HP-02", 0, 1, "ea", "Stores R1 (floor)", 42, "Y"),
    ("KPC-HF-0010", "Return-line filter element, 10 µm", "HP-02", 4, 2, "ea", "Stores R2-B1", 7, "N"),
    ("KPC-HF-0006", "Pressure-line filter element, 6 µm", "HP-02", 2, 1, "ea", "Stores R2-B1", 7, "N"),
    ("KPC-HF-0125", "Suction strainer, 125 µm", "HP-02", 1, 1, "ea", "Stores R2-B1", 10, "N"),
    ("KPC-HC-0012", "Plate cooler gasket set", "HP-02", 1, 1, "set", "Stores R2-B2", 21, "N"),
    ("KPC-HE-0400", "Pressure transducer PT-1, 0–400 bar", "HP-02", 1, 1, "ea", "Stores E1", 14, "N"),
    ("KPC-HE-0024", "Solenoid coil, 24 V DC", "HP-02", 3, 2, "ea", "Stores E1", 7, "N"),
    ("KPC-HE-0031", "Tank heater thermostat", "HP-02", 1, 1, "ea", "Stores E1", 10, "N"),
    ("KPC-HE-0520", "Light-curtain connection cable set", "HP-02", 1, 1, "set", "Stores E1", 14, "N"),
    ("KPC-HH-0034", "Hydraulic hose assembly, pressure line", "HP-02", 2, 1, "ea", "Stores R2-C1", 5, "N"),
    ("KPC-OIL-046", "Hydraulic oil ISO VG 46 (HLP 46)", "HP-02", 420, 210, "L", "Oil store", 5, "N"),
    ("KPC-OIL-032", "Hydraulic oil ISO VG 32", "CNC-A1;CNC-A2", 80, 40, "L", "Oil store", 5, "N"),
    ("KPC-OIL-068", "Slideway oil ISO VG 68", "CNC-A1;CNC-A2;VMC-B1;VMC-B2", 40, 20, "L", "Oil store", 5, "N"),
    ("KPC-OIL-SC1", "Synthetic rotary-screw compressor oil", "AC-01", 20, 18, "L", "Oil store", 10, "N"),
    ("KPC-CB-0060", "Spindle belt set (3 matched)", "CNC-A1;CNC-A2", 2, 1, "set", "Stores R3-A1", 7, "N"),
    ("KPC-CB-0710", "Spindle bearing set", "CNC-A1;CNC-A2", 1, 1, "set", "Stores R3-A1", 45, "Y"),
    ("KPC-CS-0110", "Rotary cylinder / rotary union seal kit", "CNC-A1;CNC-A2", 2, 1, "kit", "Stores R3-A2", 14, "N"),
    ("KPC-CE-0205", "Turret clamp proximity switch", "CNC-A1;CNC-A2", 3, 2, "ea", "Stores E2", 7, "N"),
    ("KPC-CE-0330", "Axis encoder cable set", "CNC-A1;CNC-A2", 1, 1, "set", "Stores E2", 21, "N"),
    ("KPC-CP-0150", "Coolant pump", "CNC-A1;CNC-A2", 1, 1, "ea", "Stores R3-B1", 10, "N"),
    ("KPC-CL-0080", "Slideway lube pump", "CNC-A1;CNC-A2", 1, 1, "ea", "Stores R3-B1", 14, "N"),
    ("KPC-CL-0081", "Inline lube filter", "VMC-B1;VMC-B2", 4, 2, "ea", "Stores R3-B2", 7, "N"),
    ("KPC-VS-0090", "Unclamp cylinder seal kit", "VMC-B1;VMC-B2", 2, 1, "kit", "Stores R3-C1", 14, "N"),
    ("KPC-VE-0140", "ATC motor brake", "VMC-B1;VMC-B2", 1, 1, "ea", "Stores E2", 21, "N"),
    ("KPC-VE-0055", "Electrical cabinet fan", "VMC-B1;VMC-B2", 2, 1, "ea", "Stores E2", 7, "N"),
    ("KPC-VT-0040", "BT40 pull stud", "VMC-B1;VMC-B2", 24, 12, "ea", "Stores R3-C2", 10, "N"),
    ("KPC-VA-0020", "FRL filter element", "VMC-B1;VMC-B2", 4, 2, "ea", "Stores R3-C2", 5, "N"),
    ("KPC-AF-0030", "Compressor air filter element", "AC-01", 2, 1, "ea", "Stores R4-A1", 7, "N"),
    ("KPC-AF-0040", "Compressor oil filter", "AC-01", 2, 1, "ea", "Stores R4-A1", 7, "N"),
    ("KPC-AF-0050", "Oil separator element", "AC-01", 1, 1, "ea", "Stores R4-A1", 21, "Y"),
    ("KPC-AV-0110", "Thermostatic valve element", "AC-01", 1, 1, "ea", "Stores R4-A2", 21, "Y"),
    ("KPC-AV-0120", "Inlet valve service kit", "AC-01", 1, 1, "kit", "Stores R4-A2", 14, "N"),
    ("KPC-AV-0130", "Condensate drain valve", "AC-01", 1, 1, "ea", "Stores R4-A2", 7, "N"),
    ("KPC-AH-0022", "Oil cooler hose", "AC-01", 2, 1, "ea", "Stores R4-B1", 7, "N"),
    ("KPC-AB-0015", "Drive belt set (2)", "AC-01", 1, 1, "set", "Stores R4-B1", 7, "N"),
]

SENIOR = "D. Joshi"
TECHS = {
    "press": [(SENIOR, 6), ("M. Jadhav", 2), ("A. Shaikh", 1), ("N. Pawar", 1)],
    "machining": [("S. Kulkarni", 5), ("M. Jadhav", 2), ("A. Shaikh", 2), ("N. Pawar", 1), (SENIOR, 1)],
    "utilities": [("R. Patil", 5), (SENIOR, 2), ("M. Jadhav", 1), ("N. Pawar", 1)],
    "electrical": [("A. Shaikh", 6), ("N. Pawar", 1)],
}
PAWAR_JOINED = date(2025, 6, 1)

SUMMER = (3, 4, 5, 6)
WINTER = (12, 1, 2)


@dataclass
class Outcome:
    cause: str
    fix: str
    parts: list[tuple[str, int]]


@dataclass
class Fault:
    key: str
    assets: tuple[str, ...]
    weight: float
    group: str  # technician pool
    symptoms: list[str]
    outcomes: list[Outcome]  # each outcome keeps cause, fix and parts consistent
    downtime: tuple[float, float]
    months: tuple[int, ...] = ()
    tips: list[str] = field(default_factory=list)  # only written by the senior technician


O = Outcome
HP = ("HP-02",)
CNC = ("CNC-A1", "CNC-A2")
VMC = ("VMC-B1", "VMC-B2")
AC = ("AC-01",)

FAULTS: list[Fault] = [
    # ---------------- Press 2 (HP-02) ----------------
    Fault("hp_relief", HP, 9, "press",
          ["Press 2 losing pressure, oil warm", "Press 2 not reaching 250 t on blanking, oil temp {t} °C",
           "Pressure falls during hold on Press 2, oil getting hot", "P2 tonnage low, PG-1 stuck at {p} bar, oil warm",
           "Press 2 pressure drops every stroke, oil temp alarm near"],
          [O("Main relief valve passing oil: poppet and seat worn. Relief valve body {d} °C hotter than block during stroke.",
             "Replaced main relief valve cartridge; re-set to 270 bar with maintenance lead approval and re-sealed. Rated 250 bar confirmed on PG-1, oil temp settled at 48 °C.",
             [("KPC-HV-0270", 1), ("KPC-OIL-046", 10)]),
           O("Relief valve cracking at {p} bar instead of 270 bar; cartridge seat worn, valve passing oil and heating it.",
             "Fitted new relief valve cartridge, set 270 bar under lead's approval, new wire seal. Five trial strokes OK, first-off part passed.",
             [("KPC-HV-0270", 1)]),
           O("Pump suspected first but case drain flow 1.1 L/min (normal). Main relief valve cartridge passing oil.",
             "Replaced main relief valve cartridge, re-set 270 bar with lead's approval. Oil temp 47 °C after one hour at full tonnage.",
             [("KPC-HV-0270", 1), ("KPC-OIL-046", 10)])],
          (3, 6),
          tips=["Tip: put the IR gun on the relief valve body during a stroke before pulling the pump. Much hotter than the block = relief valve.",
                "Tip: pressure stalling at the same value every stroke is the relief valve; a worn pump gives slow build and noise."]),
    Fault("hp_pump", HP, 3, "press",
          ["Press 2 slow pressure build, pump noisy, oil hot", "Press 2 not building pressure to setpoint, pump louder than usual",
           "P2 slow to tonnage and oil temp {t} °C"],
          [O("Main pump worn: case drain flow {c} L/min at 200 bar (limit 3 L/min).",
             "Exchanged main pump with exchange unit from stores; flushed pump case, new pressure filter. Case drain 0.9 L/min after change.",
             [("KPC-HP-0045", 1), ("KPC-HF-0006", 1), ("KPC-OIL-046", 30)]),
           O("Pump rotating group worn; case drain {c} L/min, swash plate scored.",
             "Fitted exchange pump, bled air, checked case drain 1.0 L/min. Critical spare reordered same day.",
             [("KPC-HP-0045", 1), ("KPC-OIL-046", 30)])],
          (10, 16),
          tips=["Tip: measure case drain before ordering a pump. Above 3 L/min it is the pump; around 1 L/min look at the relief valve."]),
    Fault("hp_seal", HP, 3, "press",
          ["Ram drifting down at top on Press 2, oil warm, pressure falls during hold",
           "Press 2 ram creeping down after stop, losing pressure under load",
           "P2 ram sinking about {m} mm in 10 min, cylinder warm"],
          [O("Main cylinder piston seal bypass: drift {m} mm in 10 min with pump off, cylinder barrel warm.",
             "Replaced main cylinder piston seal kit (ram on safety blocks, accumulator bled). Drift test 1 mm in 10 min after repair.",
             [("KPC-HS-0250", 1), ("KPC-OIL-046", 60)]),
           O("Piston seal worn and extruded; oil bypassing across piston.",
             "Cylinder opened under LOTO, new piston seal kit fitted, rod seal checked OK. Drift test passed.",
             [("KPC-HS-0250", 1), ("KPC-OIL-046", 60)])],
          (14, 22),
          tips=["Tip: drift with pump off but full tonnage = counterbalance valve. Drift plus pressure loss and a warm barrel = piston seal."]),
    Fault("hp_counterbalance", HP, 2, "press",
          ["Press 2 ram drifts down when stopped at top, tonnage normal", "Ram creeps on Press 2 during die setting"],
          [O("Counterbalance valve cartridge leaking; drift {m} mm in 10 min, pressing force normal.",
             "Replaced counterbalance valve cartridge. Drift test 0.5 mm in 10 min.",
             [("KPC-HV-0310", 1)])],
          (2, 4)),
    Fault("hp_cooler", HP, 4, "press",
          ["Press 2 oil temperature alarm 60 °C after lunch", "Press 2 stopped on oil temperature trip, pressure was fine",
           "Oil hot on Press 2, {t} °C, tonnage normal"],
          [O("Plate oil cooler fouled with scale on water side; oil temperature drop across cooler only {d2} °C at full load.",
             "Descaled plate cooler, new gasket set, cleaned CT water strainer. Oil temp back to 50 °C at full load.",
             [("KPC-HC-0012", 1)]),
           O("Cooling-tower water strainer blocked; low water flow through oil cooler.",
             "Cleaned water-line strainer and flushed cooler. Oil drop across cooler 9 °C after cleaning.",
             [])],
          (4, 6), months=SUMMER,
          tips=["Tip: in April to June check the cooler temperature drop weekly. Below 5 °C, book the descaling before it trips."]),
    Fault("hp_filter", HP, 3, "press",
          ["Press 2 return filter indicator red, oil warm", "Return filter clogging indicator red on P2"],
          [O("Return-line filter element clogged at normal operating temperature.",
             "Replaced return-line filter element; indicator green at 45 °C.",
             [("KPC-HF-0010", 1)])],
          (0.5, 1.5)),
    Fault("hp_cavitation", HP, 2, "press",
          ["Press 2 pump whining loud, ram jerky", "Noisy pump on Press 2, oil looks foamy"],
          [O("Oil level low after hose seepage; suction strainer partly blocked. Pump cavitating.",
             "Cleaned suction strainer, replaced seeping hose, topped up 40 L through filter cart.",
             [("KPC-HF-0125", 1), ("KPC-HH-0034", 1), ("KPC-OIL-046", 40)]),
           O("Air drawn in at loose suction flange; oil foamy.",
             "Tightened and resealed suction flange, topped up oil, bled air. Noise gone.",
             [("KPC-OIL-046", 10)])],
          (3, 5)),
    Fault("hp_hose", HP, 3, "press",
          ["Oil leak under Press 2, pressure OK", "Oil on floor behind Press 2"],
          [O("Pressure-line hose assembly worn at crimp; external leak.",
             "Replaced pressure-line hose assembly under LOTO; topped up oil.",
             [("KPC-HH-0034", 1), ("KPC-OIL-046", 15)])],
          (2, 3)),
    Fault("hp_lightcurtain", HP, 3, "electrical",
          ["Press 2 will not cycle, light curtain fault lamp on", "Light curtain fault on Press 2 after die change"],
          [O("Light-curtain receiver dirty and misaligned after die change.",
             "Cleaned and realigned receiver; tested with test rod at three heights. Not bypassed at any time.",
             []),
           O("Light-curtain connection cable damaged at column clamp.",
             "Replaced light-curtain cable set; tested with test rod. Not bypassed at any time.",
             [("KPC-HE-0520", 1)])],
          (0.5, 2)),
    Fault("hp_transducer", HP, 2, "electrical",
          ["Press 2 HMI tonnage jumping, gauge reading steady", "P2 HMI shows {p} bar but PG-1 shows 250 bar"],
          [O("Pressure transducer PT-1 faulty; HMI and gauge PG-1 differ by more than 10 bar.",
             "Replaced pressure transducer PT-1 and calibrated against PG-1.",
             [("KPC-HE-0400", 1)])],
          (1.5, 2.5)),
    Fault("hp_solenoid", HP, 2, "electrical",
          ["Ram not moving down on Press 2, HMI shows output on", "Press 2 no downstroke, solenoid not shifting"],
          [O("Solenoid coil on main directional valve open-circuit.",
             "Replaced solenoid coil and plug; valve shifting normally.",
             [("KPC-HE-0024", 1)])],
          (1, 2)),
    Fault("hp_cold", HP, 3, "press",
          ["Press 2 slow pressure build at first shift start, OK after 30 min", "P2 sluggish at 6 am, oil temp {c2} °C"],
          [O("Oil at {c2} °C at start; tank heater thermostat failed so warm-up did not reach 25 °C.",
             "Replaced tank heater thermostat; set 25 °C. Warm-up cycle reached 25 °C in 12 min.",
             [("KPC-HE-0031", 1)]),
           O("Warm-up cycle skipped on cold morning; oil below 25 °C.",
             "Ran warm-up cycle; briefed operators on 25 °C minimum before full tonnage.",
             [])],
          (1, 2), months=WINTER,
          tips=["Tip: December and January mornings, start the warm-up from the night shift. If oil is below 20 °C at 6 am, check the heater thermostat."]),

    # ---------------- Line A turning centres ----------------
    Fault("cnc_chuck", CNC, 5, "machining",
          ["{a} alarm A-205 chuck pressure low", "A-205 on {a}, spindle will not start", "Chuck pressure dropping on {a}, oil behind spindle"],
          [O("Rotary union seals leaking; oil weeping at rear of spindle, chuck pressure falling 4–5 bar below set value.",
             "Replaced rotary cylinder / rotary union seal kit under LOTO; chuck pressure steady at job card value.",
             [("KPC-CS-0110", 1)]),
           O("Hydraulic unit level low after rotary cylinder seal leak.",
             "Replaced seal kit, topped up hydraulic unit with VG 32 oil, verified chuck pressure.",
             [("KPC-CS-0110", 1), ("KPC-OIL-032", 5)])],
          (3, 5),
          tips=["Tip: oil weeping behind the spindle means rotary union seals. Do not touch the pressure switch."]),
    Fault("cnc_turret", CNC, 5, "machining",
          ["{a} alarm A-310 turret clamp not confirmed", "Turret not clamping on {a}, A-310"],
          [O("Coolant and fines on turret clamp proximity switch face.",
             "Cleaned proximity switch face and adjusted gap; 50 index cycles OK.", []),
           O("Turret clamp proximity switch damaged by chips.",
             "Replaced turret clamp proximity switch; 50 index cycles OK.", [("KPC-CE-0205", 1)])],
          (1, 2)),
    Fault("cnc_belt", CNC, 4, "machining",
          ["{a} alarm A-101 spindle overload on finishing cut", "Spindle overload A-101 on {a}, belt squeal at start"],
          [O("Spindle belts worn and slipping.", "Replaced spindle belt set (matched) and tensioned.", [("KPC-CB-0060", 1)]),
           O("Belt set glazed; tension low.", "New matched belt set fitted, tension checked after 1 h run.", [("KPC-CB-0060", 1)])],
          (2, 3)),
    Fault("cnc_bearing", CNC, 1, "machining",
          ["{a} spindle noisy and housing hot", "Spindle growl on {a}, housing 68 °C after 30 min"],
          [O("Spindle bearings worn; vibration high at spindle housing.",
             "Replaced spindle bearing set; run-in program completed; vibration within limit. Maintenance manager approved >24 h job.",
             [("KPC-CB-0710", 1)])],
          (24, 36)),
    Fault("cnc_coolant_pump", CNC, 3, "machining",
          ["No coolant flow on {a}, pump humming", "Coolant pump not delivering on {a}"],
          [O("Coolant pump impeller jammed with chips.", "Cleaned impeller and tank strainer; flow restored.", []),
           O("Coolant pump motor seized.", "Replaced coolant pump.", [("KPC-CP-0150", 1)])],
          (1, 3)),
    Fault("cnc_coolant_conc", CNC, 2, "machining",
          ["Rust spots on hubs from {a}, coolant smells sour", "Coolant smell on {a}, operators complaining"],
          [O("Coolant concentration 2 % (target 5–7 %); bacterial growth in tank.",
             "Drained and cleaned coolant tank, refilled at 6 %.", [])],
          (3, 5)),
    Fault("cnc_lube", CNC, 3, "machining",
          ["{a} alarm A-412 slideway lube level low", "A-412 on {a} with reservoir full"],
          [O("Slideway lube pump not delivering.", "Replaced slideway lube pump; cycle pressure normal.", [("KPC-CL-0080", 1)]),
           O("Reservoir empty; lube line split at Z-axis.", "Replaced split lube line, refilled with VG 68.", [("KPC-OIL-068", 3)])],
          (1, 2)),
    Fault("cnc_follow", CNC, 2, "electrical",
          ["{a} alarm A-520 X-axis following error", "A-530 Z following error on {a}"],
          [O("Axis encoder cable damaged by chips at way cover.",
             "Replaced encoder cable set; reference return and backlash checked; restart authorised by maintenance lead.",
             [("KPC-CE-0330", 1)])],
          (3, 4)),
    Fault("cnc_drift", CNC, 1, "machining",
          ["Diameters drifting in first hour on {a}"],
          [O("Spindle warm-up program not run at shift start.",
             "Ran warm-up program; added it to operator start-of-shift checklist.", [])],
          (0.5, 1), months=WINTER),

    # ---------------- Line B machining centres ----------------
    Fault("vmc_unclamp_seal", VMC, 3, "machining",
          ["{a} alarm B-220 tool unclamp not confirmed", "Tool stuck in spindle on {a}, B-220, air hissing at head"],
          [O("Unclamp cylinder seals leaking; air pressure at FRL normal (6 bar).",
             "Replaced unclamp cylinder seal kit under LOTO; 30 tool changes OK.", [("KPC-VS-0090", 1)])],
          (3, 4),
          tips=["Tip: always read both VMC FRL gauges first. Both low = compressor problem, not the VMC."]),
    Fault("vmc_atc", VMC, 4, "machining",
          ["{a} alarm B-230 ATC arm not at origin", "ATC arm stopped half way on {a}"],
          [O("ATC cam proximity switch loose.", "Re-set and locked cam proximity switch; 50 tool changes OK.", []),
           O("ATC motor brake worn; arm overrunning home position.", "Replaced ATC motor brake; home position repeatable.", [("KPC-VE-0140", 1)])],
          (1, 4)),
    Fault("vmc_taper", VMC, 3, "machining",
          ["Chatter and poor finish on {a}", "Runout on tools in {a} spindle"],
          [O("Chips in spindle taper; two pull studs worn.",
             "Cleaned taper, replaced worn pull studs, checked runout under 5 µm.", [("KPC-VT-0040", 2)])],
          (1, 2)),
    Fault("vmc_lube", VMC, 3, "machining",
          ["{a} alarm B-310 slideway lube fault"],
          [O("Inline lube filter clogged; no pressure rise during lube cycle.",
             "Replaced inline lube filter, topped up VG 68.", [("KPC-CL-0081", 1), ("KPC-OIL-068", 1)])],
          (0.5, 1.5)),
    Fault("vmc_frl", VMC, 2, "machining",
          ["{a} alarm B-240 air pressure low, plant air normal"],
          [O("FRL bowl full of water and filter element blocked.",
             "Drained FRL bowl, replaced filter element; 6 bar at machine.", [("KPC-VA-0020", 1)])],
          (0.5, 1)),
    Fault("vmc_servo", VMC, 3, "electrical",
          ["{a} alarm B-420 axis servo overheat", "Servo overheat on {a} in afternoon shift"],
          [O("Cabinet filter mat clogged and one cabinet fan failed.",
             "Replaced cabinet fan, cleaned filter mat.", [("KPC-VE-0055", 1)])],
          (1, 2), months=SUMMER),
    Fault("vmc_orient", VMC, 2, "electrical",
          ["{a} alarm B-500 spindle orientation fault"],
          [O("Orientation sensor gap opened; sensor face oily.",
             "Cleaned sensor, re-set gap, orientation repeatable over 20 tool changes.", [])],
          (1.5, 2.5)),

    # ---------------- Compressor AC-01 ----------------
    Fault("ac_fins", AC, 5, "utilities",
          ["Compressor tripped on high discharge temperature", "AC-01 discharge temp {h} °C, warning on",
           "Compressor overheating trip at 110 °C, afternoon"],
          [O("Cooler fins clogged with dust and fluff; airflow blocked.",
             "Cleaned cooler fins with blower and low-pressure wash; discharge temp 84 °C at full load.", []),
           O("Oil/air cooler fins blocked with fluff from the packing area.",
             "Cleaned cooler core both sides; checked room ventilation fan running. Discharge temp back to 82 °C.", [])],
          (2, 3), months=SUMMER,
          tips=["Tip: in April and May clean the compressor cooler fins weekly, not monthly. The packing area fluff blocks them fast."]),
    Fault("ac_thermo", AC, 2, "utilities",
          ["AC-01 high discharge temperature, cooler core cold", "Compressor temp warning, fins clean"],
          [O("Thermostatic valve stuck; oil bypassing cooler (inlet pipe hot, core cool).",
             "Replaced thermostatic valve element; discharge temp 80 °C at full load.", [("KPC-AV-0110", 1)])],
          (3, 4)),
    Fault("ac_oil", AC, 2, "utilities",
          ["Compressor high discharge temperature, oil level low in sight glass"],
          [O("Oil cooler hose leaking at crimp; oil level low.",
             "Replaced oil cooler hose, topped up compressor oil, leak test OK.", [("KPC-AH-0022", 1), ("KPC-OIL-SC1", 6)])],
          (2, 3)),
    Fault("ac_leaks", AC, 3, "utilities",
          ["Plant air low, compressor never unloads", "Air pressure falling across plant, AC-01 running loaded continuously"],
          [O("Plant air network leaks: leak walk found {n} leaks at quick couplings and hoses.",
             "Repaired leaks on Sunday shutdown; compressor unloading again at 7.5 bar.", [])],
          (0, 1)),
    Fault("ac_inlet", AC, 2, "utilities",
          ["Low plant air pressure, compressor loaded but delivery low"],
          [O("Inlet valve sticking part-open.",
             "Serviced inlet valve with service kit; delivery normal, load/unload 6.5/7.5 bar.", [("KPC-AV-0120", 1)])],
          (3, 4)),
    Fault("ac_airfilter", AC, 2, "utilities",
          ["Compressor air filter indicator red, plant pressure low"],
          [O("Air filter element blocked.", "Replaced air filter element.", [("KPC-AF-0030", 1)])],
          (0.5, 1)),
    Fault("ac_separator", AC, 2, "utilities",
          ["Oil in VMC FRL bowls, oil carry-over from compressor", "Oily air at air tools"],
          [O("Oil separator element failed; separator pressure drop 1.4 bar.",
             "Replaced oil separator element, checked scavenge line orifice clear, drained downstream FRLs.",
             [("KPC-AF-0050", 1), ("KPC-OIL-SC1", 4)])],
          (3, 4)),
    Fault("ac_drain", AC, 2, "utilities",
          ["Water in air lines, receiver drain blowing continuously"],
          [O("Condensate drain valve stuck open.", "Replaced condensate drain valve.", [("KPC-AV-0130", 1)])],
          (1, 1.5)),
    Fault("ac_belt", AC, 2, "utilities",
          ["Compressor belt squeal at start, motor overload trip"],
          [O("Drive belts worn and slipping.", "Replaced drive belt set and tensioned.", [("KPC-AB-0015", 1)])],
          (1.5, 2.5)),
    Fault("ac_safety_valve", AC, 1, "electrical",
          ["Receiver safety valve lifting on AC-01"],
          [O("Compressor not unloading at 7.5 bar; pressure sensor reading 0.6 bar low.",
             "Recalibrated pressure sensor; unload at 7.5 bar confirmed, safety valve seated.", [])],
          (1, 1.5)),
]

TARGET = {"HP-02": 46, "CNC": 38, "VMC": 34, "AC-01": 32}

# Cause codes, as a maintenance lead would assign them when closing a work order (failure-cause
# coding in the style of ISO 14224). One code per fault, or one per outcome where the outcomes
# are different root causes. Added in M2; adding them uses no random draws.
CAUSE_CODES: dict[str, list[str]] = {
    "hp_relief": ["HYD-RELIEF"] * 3, "hp_pump": ["HYD-PUMP"] * 2, "hp_seal": ["HYD-PSEAL"] * 2,
    "hp_counterbalance": ["HYD-CBV"], "hp_cooler": ["HYD-COOLER", "HYD-CTWATER"], "hp_filter": ["HYD-RFILTER"],
    "hp_cavitation": ["HYD-SUCTION", "HYD-AIRIN"], "hp_hose": ["HYD-HOSE"],
    "hp_lightcurtain": ["SAF-LC-ALIGN", "SAF-LC-CABLE"], "hp_transducer": ["ELE-PT1"], "hp_solenoid": ["ELE-COIL"],
    "hp_cold": ["HYD-HEATER", "OPS-WARMUP"],
    "cnc_chuck": ["CNC-RUSEAL"] * 2, "cnc_turret": ["CNC-PROX-DIRT", "CNC-PROX-DMG"], "cnc_belt": ["CNC-BELT"] * 2,
    "cnc_bearing": ["CNC-BEARING"], "cnc_coolant_pump": ["CNC-CPUMP-JAM", "CNC-CPUMP-MOTOR"],
    "cnc_coolant_conc": ["CNC-COOLANT"], "cnc_lube": ["CNC-LUBEPUMP", "CNC-LUBELINE"], "cnc_follow": ["CNC-ENCCABLE"],
    "cnc_drift": ["OPS-WARMUP"],
    "vmc_unclamp_seal": ["VMC-UNCLAMP-SEAL"], "vmc_unclamp_air": ["AIR-SUPPLY-LOW"], "vmc_atc": ["VMC-ATC-PROX", "VMC-ATC-BRAKE"],
    "vmc_taper": ["VMC-TAPER"], "vmc_lube": ["VMC-LUBEFILTER"], "vmc_frl": ["VMC-FRL"], "vmc_servo": ["VMC-CABFAN"],
    "vmc_orient": ["VMC-ORIENT"],
    "ac_fins": ["AC-COOLER-FINS"] * 2, "ac_thermo": ["AC-THERMOVALVE"], "ac_oil": ["AC-OILLEAK"], "ac_leaks": ["AIR-LEAKS"],
    "ac_inlet": ["AC-INLETVALVE"], "ac_airfilter": ["AC-AIRFILTER"], "ac_separator": ["AC-SEPARATOR"],
    "ac_drain": ["AC-DRAIN"], "ac_belt": ["AC-BELT"], "ac_safety_valve": ["AC-PSENSOR"],
}
CAUSE_DESCRIPTIONS = {
    "HYD-RELIEF": ("Main relief valve passing oil or setting drifted", "HP"),
    "HYD-PUMP": ("Main hydraulic pump worn", "HP"),
    "HYD-PSEAL": ("Main cylinder piston seal bypass", "HP"),
    "HYD-CBV": ("Counterbalance valve leaking", "HP"),
    "HYD-COOLER": ("Oil cooler fouled on the water side", "HP"),
    "HYD-CTWATER": ("Low cooling-water flow to the oil cooler", "HP"),
    "HYD-RFILTER": ("Return-line filter clogged", "HP"),
    "HYD-SUCTION": ("Low oil level or suction strainer blocked (cavitation)", "HP"),
    "HYD-AIRIN": ("Air drawn in at the pump suction", "HP"),
    "HYD-HOSE": ("Hydraulic hose assembly leaking", "HP"),
    "HYD-HEATER": ("Tank heater thermostat failed (cold oil)", "HP"),
    "SAF-LC-ALIGN": ("Light curtain dirty or misaligned", "HP"),
    "SAF-LC-CABLE": ("Light-curtain cable damaged", "HP"),
    "ELE-PT1": ("Pressure transducer PT-1 faulty", "HP"),
    "ELE-COIL": ("Directional valve solenoid coil failed", "HP"),
    "OPS-WARMUP": ("Warm-up not run before production", "ALL"),
    "CNC-RUSEAL": ("Rotary union / rotary cylinder seals leaking", "CNC"),
    "CNC-PROX-DIRT": ("Turret clamp switch contaminated", "CNC"),
    "CNC-PROX-DMG": ("Turret clamp switch damaged", "CNC"),
    "CNC-BELT": ("Spindle belts worn or slipping", "CNC"),
    "CNC-BEARING": ("Spindle bearings worn", "CNC"),
    "CNC-CPUMP-JAM": ("Coolant pump jammed with chips", "CNC"),
    "CNC-CPUMP-MOTOR": ("Coolant pump motor seized", "CNC"),
    "CNC-COOLANT": ("Coolant concentration low / bacterial growth", "CNC"),
    "CNC-LUBEPUMP": ("Slideway lube pump not delivering", "CNC"),
    "CNC-LUBELINE": ("Slideway lube line broken", "CNC"),
    "CNC-ENCCABLE": ("Axis encoder cable damaged", "CNC"),
    "VMC-UNCLAMP-SEAL": ("Tool unclamp cylinder seals leaking", "VMC"),
    "AIR-SUPPLY-LOW": ("Plant air supply low (compressor side)", "VMC"),
    "VMC-ATC-PROX": ("ATC cam proximity switch loose", "VMC"),
    "VMC-ATC-BRAKE": ("ATC motor brake worn", "VMC"),
    "VMC-TAPER": ("Spindle taper contaminated / pull studs worn", "VMC"),
    "VMC-LUBEFILTER": ("Slideway lube filter clogged", "VMC"),
    "VMC-FRL": ("Machine air filter-regulator blocked", "VMC"),
    "VMC-CABFAN": ("Electrical cabinet cooling failed", "VMC"),
    "VMC-ORIENT": ("Spindle orientation sensor out of adjustment", "VMC"),
    "AC-COOLER-FINS": ("Compressor cooler fins clogged", "AC"),
    "AC-THERMOVALVE": ("Compressor thermostatic valve stuck", "AC"),
    "AC-OILLEAK": ("Compressor oil leak / low oil level", "AC"),
    "AIR-LEAKS": ("Plant air network leaks", "AC"),
    "AC-INLETVALVE": ("Compressor inlet valve sticking", "AC"),
    "AC-AIRFILTER": ("Compressor air filter blocked", "AC"),
    "AC-SEPARATOR": ("Oil separator element failed", "AC"),
    "AC-DRAIN": ("Condensate drain stuck open", "AC"),
    "AC-BELT": ("Compressor drive belts worn", "AC"),
    "AC-PSENSOR": ("Compressor pressure sensor reading low", "AC"),
}


def _round_half(x: float) -> float:
    return round(x * 2) / 2


def _pick_tech(rng: random.Random, group: str, day: date) -> str:
    pool = [(n, w) for n, w in TECHS[group] if not (n == "N. Pawar" and day < PAWAR_JOINED)]
    names, weights = zip(*pool)
    return rng.choices(names, weights=weights, k=1)[0]


def _random_day(rng: random.Random, months: tuple[int, ...]) -> date:
    start, end = date(2024, 1, 2), date(2026, 11, 28)
    while True:
        d = start + timedelta(days=rng.randrange((end - start).days + 1))
        if d.weekday() == 6:  # plant closed on Sunday except planned work
            continue
        if not months or d.month in months:
            return d


def _params(rng: random.Random, asset: str) -> dict:
    """One set of numbers per work order, so symptom, cause and fix agree with each other."""
    return {
        "t": rng.choice([57, 58, 59, 61]),        # oil temperature, °C
        "p": rng.choice([215, 225, 230, 236]),    # stalled pressure, bar
        "d": rng.choice([16, 18, 22, 25]),        # relief valve body above block, °C
        "d2": rng.choice([2, 3, 4]),              # oil temperature drop across fouled cooler, °C
        "c": rng.choice([3.4, 3.8, 4.2, 4.6]),    # case drain flow, L/min
        "m": rng.choice([7, 9, 12, 15]),          # ram drift, mm in 10 min
        "c2": rng.choice([16, 17, 18, 19]),       # cold-start oil temperature, °C
        "h": rng.choice([101, 104, 106]),         # compressor discharge temperature, °C
        "n": rng.choice([11, 14, 17]),            # leaks found
        "a": asset,
    }


def _parts_str(parts: list[tuple[str, int]]) -> str:
    return "; ".join(f"{p} x{q}" for p, q in parts) if parts else "none"


def generate() -> list[dict]:
    rng = random.Random(SEED)
    events: list[dict] = []

    def faults_for(bucket: str) -> list[Fault]:
        if bucket == "CNC":
            return [f for f in FAULTS if f.assets == CNC]
        if bucket == "VMC":
            return [f for f in FAULTS if f.assets == VMC]
        return [f for f in FAULTS if f.assets == (bucket,)]

    paired_vmc = 0
    for bucket, n in TARGET.items():
        pool = faults_for(bucket)
        if bucket == "VMC":
            n -= 4  # four VMC records are generated as knock-on effects of AC-01 air faults below
        for _ in range(n):
            f = rng.choices(pool, weights=[x.weight for x in pool], k=1)[0]
            day = _random_day(rng, f.months)
            asset = rng.choice(f.assets)
            tech = _pick_tech(rng, f.group, day)
            outcome = rng.choice(f.outcomes)
            code = CAUSE_CODES[f.key][f.outcomes.index(outcome)]
            v = _params(rng, asset)
            fix = outcome.fix.format(**v)
            if tech == SENIOR and f.tips and rng.random() < 0.7:
                fix = f"{fix} {rng.choice(f.tips)}"
            events.append({
                "date": day, "asset": asset, "fault": f.key, "cause_code": code,
                "symptom": rng.choice(f.symptoms).format(**v),
                "cause_found": outcome.cause.format(**v),
                "fix": fix,
                "parts_used": _parts_str(outcome.parts),
                "downtime_hours": _round_half(rng.uniform(*f.downtime)),
                "technician": tech,
            })

    # Knock-on effects: low plant air from AC-01 shows up as B-220 on a VMC the same day.
    air_faults = [e for e in events if e["fault"] in ("ac_leaks", "ac_inlet")]
    rng.shuffle(air_faults)
    for e in air_faults:
        if paired_vmc == 4:
            break
        vmc = rng.choice(VMC)
        tech = _pick_tech(rng, "machining", e["date"])
        fix = "No fault at the VMC. Waited for AC-01 repair (see {ref}); 20 tool changes OK after plant air restored."
        if tech == SENIOR:
            fix += " Tip: always read both VMC FRL gauges first. Both low = compressor problem, not the VMC."
        events.append({
            "date": e["date"], "asset": vmc, "fault": "vmc_unclamp_air", "cause_code": "AIR-SUPPLY-LOW",
            "symptom": f"{vmc} alarm B-220 tool unclamp not confirmed",
            "cause_found": "Plant air low: 4.9 bar at the FRL gauge on both VMCs. Root cause at compressor AC-01 (see {ref}).",
            "fix": fix,
            "parts_used": "none",
            "downtime_hours": _round_half(rng.uniform(1, 2)),
            "technician": tech,
            "_pair": e,
        })
        paired_vmc += 1

    # Sort by date (AC-01 record first on a shared day), then assign ids with realistic gaps:
    # numbering is plant-wide, so other assets' work orders fall in between.
    events.sort(key=lambda e: (e["date"], 0 if e["asset"] == "AC-01" else 1, e["asset"]))
    counters: dict[int, int] = {}
    for e in events:
        y = e["date"].year
        counters[y] = counters.get(y, 0) + rng.randint(2, 9)
        e["id"] = f"WO-{y % 100:02d}-{counters[y]:04d}"
    for e in events:
        if "_pair" in e:
            ref = e["_pair"]["id"]
            e["cause_found"] = e["cause_found"].format(ref=ref)
            e["fix"] = e["fix"].format(ref=ref)
    return events


SHIFT_SEED = SEED + 1
SHIFT_START, SHIFT_END = date(2026, 9, 1), date(2026, 12, 15)
ROUTINE = {
    "HP-02": [("T. Sawant", "Oil temp {ot} °C at end of shift, normal."), ("T. Sawant", "Light-curtain test with test rod OK."),
              ("T. Sawant", "Oil level mid sight glass; return filter indicator green."),
              ("D. Joshi", "Die change done; light curtain re-tested OK.")],
    "CNC-A1": [("S. Kulkarni", "Coolant concentration {cc} %."), ("S. Kulkarni", "Warm-up program run; chuck pressure at job card value.")],
    "CNC-A2": [("S. Kulkarni", "Coolant concentration {cc} %."), ("M. Jadhav", "Slideway lube level OK.")],
    "VMC-B1": [("S. Kulkarni", "FRL at 6 bar, bowl drained."), ("N. Pawar", "Spindle taper cleaned at shift start.")],
    "VMC-B2": [("S. Kulkarni", "FRL at 6 bar, bowl drained."), ("M. Jadhav", "Tool changes normal.")],
    "AC-01": [("R. Patil", "Discharge temp {dt} °C; load/unload 6.5/7.5 bar."), ("R. Patil", "Receiver drain operating; oil level OK.")],
}
WINTER_NOTE = ("T. Sawant", "Oil {co} °C at shift start; warm-up cycle run before full tonnage.")


def generate_shift_logs(work_orders: list[dict]) -> list[dict]:
    """Routine notes for every shift, plus an early-warning note 1–3 days before each work order
    in the period (the kind of note a good operator writes before a breakdown)."""
    rng = random.Random(SHIFT_SEED)
    rows: list[dict] = []
    day = SHIFT_START
    while day <= SHIFT_END:
        if day.weekday() != 6:
            for shift in ("A", "B", "C"):
                for asset in rng.sample(sorted(ROUTINE), k=rng.randint(1, 3)):
                    who, note = rng.choice(ROUTINE[asset])
                    if asset == "HP-02" and shift == "A" and day.month == 12 and rng.random() < 0.5:
                        who, note = WINTER_NOTE
                    rows.append({"date": day, "shift": shift, "asset": asset, "logged_by": who,
                                 "note": note.format(ot=rng.choice([46, 48, 50, 52]), cc=rng.choice([5, 6, 7]),
                                                     dt=rng.choice([80, 83, 86]), co=rng.choice([20, 21, 23]))})
        day += timedelta(days=1)
    for wo in work_orders:
        if SHIFT_START <= wo["date"] <= SHIFT_END:
            for _ in range(rng.randint(1, 2)):
                d = wo["date"] - timedelta(days=rng.randint(1, 3))
                if d < SHIFT_START:
                    continue
                first = wo["symptom"].split()[0]
                symptom = wo["symptom"] if (first.isupper() or any(c.isdigit() for c in first)) else wo["symptom"][0].lower() + wo["symptom"][1:]
                who = {"HP-02": "T. Sawant", "AC-01": "R. Patil"}.get(wo["asset"], "S. Kulkarni")
                rows.append({"date": d, "shift": rng.choice("ABC"), "asset": wo["asset"], "logged_by": who,
                             "note": f"Seen briefly: {symptom}. Cleared on reset; monitoring."})
    rows.sort(key=lambda r: (r["date"], "ABC".index(r["shift"]), r["asset"]))
    return rows


def write_all() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "assets.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["asset_id", "floor_name", "description", "area", "criticality"])
        w.writerows(ASSETS)
    with (OUT / "spares_inventory.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["part_no", "description", "used_on", "on_hand", "min_stock", "unit", "location", "lead_time_days", "critical"])
        w.writerows(SPARES)
    cols = ["id", "date", "asset", "symptom", "cause_found", "fix", "parts_used", "downtime_hours", "technician"]
    events = generate()
    with (OUT / "work_orders.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for e in events:
            w.writerow({**e, "date": e["date"].isoformat()})
    with (OUT / "cause_codes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["code", "description", "family"])
        w.writerows((c, d, f) for c, (d, f) in CAUSE_DESCRIPTIONS.items())
    with (OUT / "work_order_cause_codes.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "cause_code"])
        w.writerows((e["id"], e["cause_code"]) for e in events)
    shift_rows = generate_shift_logs(events)
    with (OUT / "shift_logs.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["date", "shift", "asset", "logged_by", "note"])
        w.writeheader()
        for r in shift_rows:
            w.writerow({**r, "date": r["date"].isoformat()})
    print(f"Wrote {len(ASSETS)} assets, {len(SPARES)} spares, {len(events)} work orders, "
          f"{len(shift_rows)} shift-log notes to {OUT}")


if __name__ == "__main__":
    write_all()
