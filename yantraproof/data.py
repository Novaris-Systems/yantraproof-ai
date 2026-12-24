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
