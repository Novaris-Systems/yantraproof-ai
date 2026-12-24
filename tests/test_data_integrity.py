"""The synthetic data must be internally consistent and reproducible."""

from __future__ import annotations

import csv
import importlib.util
import re
import sys
from datetime import date

from yantraproof.config import REPO_ROOT
from yantraproof.data import WORK_ORDER_COLUMNS, load_assets, load_spares, load_work_orders
from yantraproof.ingest import split_front_matter

KB = REPO_ROOT / "data" / "knowledge_base"
_PART = re.compile(r"\bKPC-(?:[A-Z]{2}-\d{4}|OIL-[A-Z0-9]+)\b")


def test_work_orders_have_the_brief_columns_and_about_150_rows() -> None:
    with (REPO_ROOT / "data" / "synthetic" / "work_orders.csv").open(encoding="utf-8") as fh:
        header = next(csv.reader(fh))
    assert tuple(header) == WORK_ORDER_COLUMNS
    wos = load_work_orders()
    assert 140 <= len(wos) <= 160
    assert len({w.id for w in wos}) == len(wos)


def test_work_orders_reference_known_assets_parts_and_sane_values() -> None:
    assets = load_assets()
    spares = load_spares()
    for w in load_work_orders():
        assert w.asset in assets, w.id
        assert date(2024, 1, 1) <= date.fromisoformat(w.date) <= date(2026, 12, 12), w.id
        assert 0 <= w.downtime_hours <= 48, w.id
        for part, qty in w.parts():
            assert part in spares, f"{w.id} uses unknown part {part}"
            assert qty > 0


def test_every_part_number_in_the_manuals_and_sops_exists_in_the_inventory() -> None:
    spares = load_spares()
    for path in KB.rglob("*.md"):
        for part in _PART.findall(path.read_text(encoding="utf-8")):
            assert part in spares, f"{path.name} mentions {part}, which is not in spares_inventory.csv"


def test_critical_spares_named_in_sop_005_are_flagged_critical() -> None:
    spares = load_spares()
    for part in ("KPC-HV-0270", "KPC-HS-0250", "KPC-HP-0045", "KPC-CB-0710", "KPC-AF-0050", "KPC-AV-0110"):
        assert spares[part].critical, part
        assert spares[part].min_stock >= 1


def test_knowledge_base_has_8_to_10_manual_and_sop_excerpts_with_ids_and_loto() -> None:
    docs = [p for p in KB.rglob("*.md") if p.parent.name in ("manuals", "sops")]
    assert 8 <= len(docs) <= 10
    codes = set()
    for p in docs:
        meta, _ = split_front_matter(p.read_text(encoding="utf-8"))
        assert meta.get("document id", "").startswith("KPC-"), p.name
        assert "synthetic" in meta.get("version", "") + meta.get("status", ""), p.name
        codes.add(meta["document id"])
    assert len(codes) == len(docs)
    assert "KPC-SOP-001" in codes  # lockout–tagout


def test_every_work_order_has_a_known_cause_code_and_shift_logs_are_consistent() -> None:
    from yantraproof.data import load_cause_codes, load_people, load_shift_logs, load_work_order_cause_codes

    codes = load_work_order_cause_codes()
    taxonomy = load_cause_codes()
    assert set(codes) == {w.id for w in load_work_orders()}
    assert set(codes.values()) <= set(taxonomy)
    people, assets = load_people(), load_assets()
    notes = load_shift_logs()
    assert len(notes) > 300
    for n in notes:
        assert n.asset in assets and n.logged_by in people and n.shift in "ABC"
        assert "2026-09-01" <= n.date <= "2026-12-15"


def test_generator_reproduces_the_committed_work_orders() -> None:
    path = REPO_ROOT / "scripts" / "generate_synthetic_data.py"
    spec = importlib.util.spec_from_file_location("_kpc_generator", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["_kpc_generator"] = module
    try:
        spec.loader.exec_module(module)
        generated = module.generate()
    finally:
        sys.modules.pop("_kpc_generator", None)
    committed = load_work_orders()
    assert [e["id"] for e in generated] == [w.id for w in committed]
    from yantraproof.data import load_shift_logs, load_work_order_cause_codes

    assert {e["id"]: e["cause_code"] for e in generated} == load_work_order_cause_codes()
    shift = module.generate_shift_logs(generated)
    assert [(r["date"].isoformat(), r["shift"], r["asset"], r["logged_by"], r["note"]) for r in shift] == [
        (n.date, n.shift, n.asset, n.logged_by, n.note) for n in load_shift_logs()
    ]
    for e, w in zip(generated, committed):
        assert (e["date"].isoformat(), e["asset"], e["symptom"], e["cause_found"], e["fix"], e["parts_used"],
                float(e["downtime_hours"]), e["technician"]) == (
            w.date, w.asset, w.symptom, w.cause_found, w.fix, w.parts_used, w.downtime_hours, w.technician
        )
