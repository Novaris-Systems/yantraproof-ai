"""Loaders for the synthetic structured data under ``data/synthetic/``.

Work orders are indexed for retrieval in M1. The asset register and the
spares inventory are loaded here so that work-order text can name the asset
in plain words, and so that the M2 workflow can check spares availability
without a second parser.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .config import REPO_ROOT

SYNTHETIC_DIR = REPO_ROOT / "data" / "synthetic"
WORK_ORDER_COLUMNS = (
    "id", "date", "asset", "symptom", "cause_found", "fix", "parts_used", "downtime_hours", "technician",
)


@dataclass(frozen=True)
class Asset:
    asset_id: str
    floor_name: str
    description: str
    area: str
    criticality: str


@dataclass(frozen=True)
class WorkOrder:
    id: str
    date: str
    asset: str
    symptom: str
    cause_found: str
    fix: str
    parts_used: str
    downtime_hours: float
    technician: str

    def parts(self) -> list[tuple[str, float]]:
        """[(part_no, qty)] from 'KPC-HV-0270 x1; KPC-OIL-046 x10'; [] for 'none'."""
        if not self.parts_used or self.parts_used.strip().lower() == "none":
            return []
        out: list[tuple[str, float]] = []
        for item in self.parts_used.split(";"):
            part, _, qty = item.strip().rpartition(" x")
            out.append((part.strip(), float(qty)))
        return out

    def render(self, asset: Asset | None = None) -> str:
        """The text that is stored, shown and cited for this work order."""
        name = f"{self.asset} ({asset.floor_name}, {asset.description})" if asset else self.asset
        return (
            f"{self.id} | {self.date} | {name}\n"
            f"Symptom: {self.symptom}\n"
            f"Cause found: {self.cause_found}\n"
            f"Fix: {self.fix}\n"
            f"Parts used: {self.parts_used}\n"
            f"Downtime: {self.downtime_hours:g} h | Technician: {self.technician}"
        )

    @property
    def heading(self) -> str:
        return f"{self.id} · {self.asset} · {self.date}"


@dataclass(frozen=True)
class Spare:
    part_no: str
    description: str
    used_on: tuple[str, ...]
    on_hand: float
    min_stock: float
    unit: str
    location: str
    lead_time_days: int
    critical: bool


def load_assets(path: Path | None = None) -> dict[str, Asset]:
    path = path or SYNTHETIC_DIR / "assets.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return {r["asset_id"]: Asset(**r) for r in csv.DictReader(fh)}


def load_work_orders(path: Path | None = None) -> list[WorkOrder]:
    path = path or SYNTHETIC_DIR / "work_orders.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = set(WORK_ORDER_COLUMNS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path} is missing columns: {sorted(missing)}")
        return [
            WorkOrder(**{**{k: r[k] for k in WORK_ORDER_COLUMNS}, "downtime_hours": float(r["downtime_hours"])})
            for r in reader
        ]


def load_spares(path: Path | None = None) -> dict[str, Spare]:
    path = path or SYNTHETIC_DIR / "spares_inventory.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return {
            r["part_no"]: Spare(
                part_no=r["part_no"],
                description=r["description"],
                used_on=tuple(a for a in r["used_on"].split(";") if a),
                on_hand=float(r["on_hand"]),
                min_stock=float(r["min_stock"]),
                unit=r["unit"],
                location=r["location"],
                lead_time_days=int(r["lead_time_days"]),
                critical=r["critical"].strip().upper() == "Y",
            )
            for r in csv.DictReader(fh)
        }


@dataclass(frozen=True)
class Person:
    name: str
    role: str
    shift: str
    note: str


ROLES = (
    "operator", "technician", "maintenance_lead", "maintenance_manager",
    "production_supervisor", "quality_inspector", "hse_officer", "stores",
)


def load_people(path: Path | None = None) -> dict[str, Person]:
    path = path or SYNTHETIC_DIR / "people.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        people = {r["name"]: Person(**r) for r in csv.DictReader(fh)}
    bad = {p.role for p in people.values()} - set(ROLES)
    if bad:
        raise ValueError(f"unknown role(s) in {path}: {sorted(bad)}")
    return people


@dataclass(frozen=True)
class ShiftNote:
    date: str
    shift: str
    asset: str
    logged_by: str
    note: str


def load_shift_logs(path: Path | None = None) -> list[ShiftNote]:
    path = path or SYNTHETIC_DIR / "shift_logs.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return [ShiftNote(**r) for r in csv.DictReader(fh)]


CAPTURED_COLUMNS = (*WORK_ORDER_COLUMNS, "cause_code")


def append_work_order(path: Path, wo: WorkOrder, cause_code: str) -> None:
    """Append one captured repair (standard columns + the cause code the lead confirmed)."""
    new = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(CAPTURED_COLUMNS))
        if new:
            w.writeheader()
        w.writerow({**{c: getattr(wo, c) for c in WORK_ORDER_COLUMNS}, "cause_code": cause_code})


@dataclass(frozen=True)
class CauseCode:
    code: str
    description: str
    family: str


def load_cause_codes(path: Path | None = None) -> dict[str, CauseCode]:
    path = path or SYNTHETIC_DIR / "cause_codes.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return {r["code"]: CauseCode(**r) for r in csv.DictReader(fh)}


def load_work_order_cause_codes(seed_path: Path | None = None, captured_path: Path | None = None) -> dict[str, str]:
    """{work-order id: cause code} for the seed history and any captured repairs."""
    seed_path = seed_path or SYNTHETIC_DIR / "work_order_cause_codes.csv"
    out: dict[str, str] = {}
    if seed_path.exists():
        with seed_path.open(encoding="utf-8", newline="") as fh:
            out.update({r["id"]: r["cause_code"] for r in csv.DictReader(fh)})
    if captured_path is not None and captured_path.exists():
        with captured_path.open(encoding="utf-8", newline="") as fh:
            out.update({r["id"]: r.get("cause_code", "") for r in csv.DictReader(fh)})
    return out
