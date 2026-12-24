"""Approval-gate unit tests. Each test gets its own audit log and captured-repairs file."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from yantraproof.config import REPO_ROOT, Settings
from yantraproof.ingest import embedder_path, ingest
from yantraproof.workorders import RESTART_CHECKS, GateRefused, WorkOrderDesk, restart_checks_for

AT = "2026-12-16T08:30:00+05:30"


@pytest.fixture(scope="module")
def base(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    s = Settings(
        knowledge_base_dir=REPO_ROOT / "data" / "knowledge_base",
        work_orders_path=REPO_ROOT / "data" / "synthetic" / "work_orders.csv",
        db_path=tmp_path_factory.mktemp("idx") / "index.sqlite",
        embedder="tfidf", llm="none", top_k=5, min_score=0.05, mmr_lambda=0.7, heading_weight=0.3, table_rows=False,
    )
    ingest(s)
    return s


@pytest.fixture()
def desk(base: Settings, tmp_path: Path) -> WorkOrderDesk:
    db = tmp_path / "index.sqlite"
    shutil.copy(base.db_path, db)
    s = replace(base, db_path=db, audit_path=tmp_path / "audit.jsonl", captured_work_orders_path=tmp_path / "cap.csv")
    shutil.copy(embedder_path(base), embedder_path(s))
    return WorkOrderDesk(s)


def _press(desk: WorkOrderDesk) -> str:
    wo, _ = desk.report_fault("Press 2 losing pressure, oil warm", "T. Sawant", reported_at=AT)
    return wo.wo_id


def test_draft_is_pending_and_written_by_the_system(desk: WorkOrderDesk) -> None:
    wid = _press(desk)
    recs = desk.log.read()
    assert [r["event"] for r in recs] == ["fault_reported", "work_order_drafted"]
    assert recs[1]["actor"] == "yantraproof-ai" and recs[1]["role"] == "system"
    assert desk.get(wid).status == "pending_approval"
    assert wid == "YP-26-0001"


@pytest.mark.parametrize("person", ["D. Joshi", "V. Bhosale", "R. Naik", "J. Pillai", "yantraproof-ai", "Q. Nobody", ""])
def test_only_a_maintenance_lead_can_approve(desk: WorkOrderDesk, person: str) -> None:
    wid = _press(desk)
    with pytest.raises(GateRefused):
        desk.approve(wid, person)
    assert desk.get(wid).status == "pending_approval"
    assert desk.log.read()[-1]["event"] == "gate_refused"


def test_no_double_decision_and_no_decision_after_reject(desk: WorkOrderDesk) -> None:
    wid = _press(desk)
    desk.approve(wid, "K. Deshmukh")
    with pytest.raises(GateRefused, match="not pending"):
        desk.approve(wid, "P. Gaikwad")
    with pytest.raises(GateRefused, match="not pending"):
        desk.reject(wid, "P. Gaikwad", "late")
    wid2 = desk.report_fault("Compressor tripped on high discharge temperature", "R. Patil", reported_at=AT)[0].wo_id
    desk.reject(wid2, "S. More", "duplicate of an open job")
    for f in (lambda: desk.approve(wid2, "S. More"), lambda: desk.issue(wid2)):
        with pytest.raises(GateRefused):
            f()


def test_edits_cannot_touch_the_plan_or_assign_a_non_technician(desk: WorkOrderDesk) -> None:
    wid = _press(desk)
    for edits in ({"steps": []}, {"assigned_to": "R. Naik"}, {"priority": "P9"}, {"spares": [{"part_no": "KPC-XX-0000", "qty": 1}]}):
        with pytest.raises(GateRefused):
            desk.approve(wid, "K. Deshmukh", edits=edits)
    wo = desk.approve(wid, "K. Deshmukh", edits={"priority": "P2", "spares": [{"part_no": "KPC-HF-0010", "qty": 1}]})
    assert wo.approved_spares == {"KPC-HF-0010": 1.0} and wo.edits["priority"] == "P2"


def test_reservations_respect_approval_quantity_critical_flag_and_stock(desk: WorkOrderDesk) -> None:
    wid = _press(desk)
    desk.approve(wid, "K. Deshmukh")
    with pytest.raises(GateRefused, match="critical"):
        desk.reserve(wid, "KPC-HV-0270", 1, "J. Pillai")
    with pytest.raises(GateRefused):
        desk.approve_critical_spare(wid, "KPC-HV-0270", "K. Deshmukh")  # a lead is not the manager
    desk.approve_critical_spare(wid, "KPC-HV-0270", "V. Bhosale")
    with pytest.raises(GateRefused, match="exceed"):
        desk.reserve(wid, "KPC-HV-0270", 2, "J. Pillai")
    desk.reserve(wid, "KPC-HV-0270", 1, "J. Pillai")
    # the only cartridge is now held by the first work order
    wid2 = _press(desk)
    desk.approve(wid2, "K. Deshmukh")
    desk.approve_critical_spare(wid2, "KPC-HV-0270", "V. Bhosale")
    with pytest.raises(GateRefused, match="available"):
        desk.reserve(wid2, "KPC-HV-0270", 1, "J. Pillai")
    second_draft = desk.get(wid2).draft
    line = next(s for s in second_draft["spares_proposed"] if s["part_no"] == "KPC-HV-0270")
    assert line["available"] == 0 and any("not enough" in f for f in line["flags"])


def test_full_lifecycle_adds_the_repair_to_searchable_history(desk: WorkOrderDesk) -> None:
    from yantraproof.retrieve import Retriever

    wid = _press(desk)
    desk.approve(wid, "K. Deshmukh")
    desk.issue(wid)
    with pytest.raises(GateRefused, match="LOTO"):
        desk.capture_repair(wid, "D. Joshi", "HYD-RELIEF", "c", "f", "none", 1)
    desk.record_loto(wid, "D. Joshi", "applied", ["L-1"])
    desk.capture_repair(wid, "D. Joshi", "HYD-RELIEF", "Relief poppet pitted, valve body 30 °C over block.",
                        "Replaced cartridge, reset 270 bar.", "KPC-HV-0270 x1", 4)
    with pytest.raises(GateRefused, match="LOTO is still applied"):
        desk.authorise_restart(wid, "K. Deshmukh", restart_checks_for("HP-02"))
    desk.record_loto(wid, "D. Joshi", "removed")
    with pytest.raises(GateRefused, match="not confirmed"):
        desk.authorise_restart(wid, "K. Deshmukh", restart_checks_for("HP-02")[:-1])
    desk.authorise_restart(wid, "K. Deshmukh", restart_checks_for("HP-02"))
    with pytest.raises(GateRefused):
        desk.close(wid, "K. Deshmukh")
    desk.accept_restart(wid, "R. Naik")
    assert desk.close(wid, "K. Deshmukh").status == "closed"
    r = Retriever(desk.settings)
    try:
        top = r.search("relief poppet pitted valve body 30 °C over block", kinds=["work_order"], top_k=1)[0]
    finally:
        r.close()
    assert top.chunk.chunk_id == f"captured-work-orders#{wid}"
    assert desk.log.verify().ok


def test_restart_checks_match_sop_002_section_7() -> None:
    sop = (REPO_ROOT / "data" / "knowledge_base" / "sops" / "sop-002-breakdown-work-orders-restart.md").read_text(encoding="utf-8")
    section = sop.split("## 7.")[1].split("## 8.")[0]
    for checks in RESTART_CHECKS.values():
        for check in checks:
            assert check in section, check
