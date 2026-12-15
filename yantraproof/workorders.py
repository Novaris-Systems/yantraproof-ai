"""Work orders and the approval gate (M2; BR-05, BR-06, BR-07).

The audit log (``audit.py``) is the only store: every report, draft, decision, reservation,
repair record and refusal is an event, and a work order's state is replayed from its events.

Who may do what (KPC-SOP-002, KPC-SOP-005, KPC-SOP-001), checked against the roster
(``data/synthetic/people.csv``), not against a role the caller claims:

| Action | Allowed role(s) | Pre-conditions |
|---|---|---|
| report a fault | anyone on the roster | — |
| draft a work order | the system only | a reported fault |
| approve / edit-and-approve / reject | maintenance lead | draft pending; reject needs a reason |
| issue to the shop floor | the system, on request | approved |
| approve a critical spare | maintenance manager | approved; part is on the work order and critical |
| reserve a spare | maintenance lead, stores | approved; part and quantity on the approved work order; critical → manager approval; stock |
| record LOTO applied / removed | technician | issued |
| capture the repair | technician | issued; LOTO applied; a known cause code |
| authorise restart | maintenance lead | repair captured; LOTO removed; every SOP-002 §7 check confirmed |
| accept the machine | production supervisor | restart authorised |
| close | maintenance lead | restart accepted → the repair joins the searchable history |

YantraProof itself can only report-intake, draft and issue. It cannot approve, reserve or
authorise anything: those calls need a person whose roster role allows them. Every refusal is
itself logged (``gate_refused``), so attempts to go around the gate leave evidence.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

from .audit import AuditLog
from .config import Settings, get_settings
from .data import WorkOrder, append_work_order, load_cause_codes, load_people, load_spares
from .diagnose import Diagnosis, diagnose

SYSTEM = "yantraproof-ai"
PLANT_TZ = timezone(timedelta(hours=5, minutes=30), "IST")  # Kaveri Precision Components, Pune
SYSTEM_ROLE = "system"

# KPC-SOP-002 §7 asset-specific return-to-service checks (a test keeps this in step with the SOP text).
RESTART_CHECKS = {
    "HP-02": [
        "five trial strokes in setting mode",
        "rated pressure confirmed on gauge PG-1",
        "light-curtain test with the test rod",
        "ram drift test if the hydraulic circuit was opened",
        "first-off part checked by the quality inspector",
    ],
    "CNC": ["dry run of the program", "first-piece inspection by the quality inspector"],
    "VMC": ["dry run of the program", "first-piece inspection by the quality inspector"],
    "AC-01": ["one full load–unload cycle observed", "no leaks", "discharge temperature stable below 90 °C"],
}
EDITABLE = {"priority", "assigned_to", "spares", "estimated_downtime_h", "note"}


def restart_checks_for(asset: str) -> list[str]:
    return RESTART_CHECKS.get(asset) or RESTART_CHECKS[asset.split("-")[0]]


class GateRefused(Exception):
    """The approval gate refused an action. The refusal has been written to the audit log."""


@dataclass
class WorkOrderState:
    wo_id: str
    asset: str
    status: str  # pending_approval | approved | rejected | issued | in_repair | repaired | restart_authorised | restart_accepted | closed
    reported_by: str
    report: str
    reported_at: str
    draft: dict
    approved_by: str | None = None
    approval_note: str = ""
    edits: dict = field(default_factory=dict)
    rejected_reason: str = ""
    issued: bool = False
    critical_approved: dict[str, str] = field(default_factory=dict)  # part -> manager
    reserved: dict[str, float] = field(default_factory=dict)
    loto: str = "none"  # none | applied | removed
    loto_by: list[str] = field(default_factory=list)
    repair: dict | None = None
    restart_authorised_by: str | None = None
    restart_accepted_by: str | None = None
    closed_by: str | None = None
    events: list[int] = field(default_factory=list)  # audit seq numbers

    @property
    def approved_spares(self) -> dict[str, float]:
        lines = self.edits.get("spares", self.draft.get("spares_proposed", []))
        return {line["part_no"]: float(line["qty"]) for line in lines}

    def to_dict(self) -> dict:
        return asdict(self)


class WorkOrderDesk:
    def __init__(self, settings: Settings | None = None, llm=None) -> None:
        self.settings = settings or get_settings()
        self.log = AuditLog(self.settings.audit_path)
        syn = self.settings.work_orders_path.parent
        self.people = load_people(syn / "people.csv")
        self.spares = load_spares(syn / "spares_inventory.csv")
        self.cause_codes = load_cause_codes(syn / "cause_codes.csv")
        self.llm = llm

    # ------------------------------------------------------------------ helpers
    def _role(self, person: str) -> str:
        p = self.people.get(person.strip())
        return p.role if p else "unknown"

    def _refuse(self, action: str, actor: str, wo_id: str | None, reason: str) -> None:
        self.log.append("gate_refused", actor=actor or "(none)", role=self._role(actor or ""), action=action,
                        wo_id=wo_id, reason=reason)
        raise GateRefused(f"{action} refused: {reason}")

    def _require(self, action: str, actor: str, roles: tuple[str, ...], wo_id: str | None) -> str:
        if not actor or not actor.strip():
            self._refuse(action, actor, wo_id, "a named person is required")
        if actor.strip() == SYSTEM:
            self._refuse(action, actor, wo_id, f"YantraProof cannot {action}; it needs a {' or '.join(roles)}")
        role = self._role(actor)
        if role == "unknown":
            self._refuse(action, actor, wo_id, f"'{actor}' is not on the roster")
        if role not in roles:
            self._refuse(action, actor, wo_id, f"{actor} is a {role}; {action} needs a {' or '.join(roles)}")
        return role

    def _wo(self, action: str, actor: str, wo_id: str) -> WorkOrderState:
        wo = self.get(wo_id)
        if wo is None:
            self._refuse(action, actor, wo_id, f"unknown work order {wo_id}")
        return wo

    def _open_reservations(self, exclude: str | None = None) -> dict[str, float]:
        held: dict[str, float] = {}
        for wo in self.all().values():
            if wo.wo_id != exclude and wo.status not in ("closed", "rejected"):
                for part, qty in wo.reserved.items():
                    held[part] = held.get(part, 0.0) + qty
        return held

    # ------------------------------------------------------------------ replay
    def all(self) -> dict[str, WorkOrderState]:
        out: dict[str, WorkOrderState] = {}
        for r in self.log.read():
            ev, wid = r["event"], r.get("wo_id")
            if ev == "work_order_drafted":
                out[wid] = WorkOrderState(wid, r["asset"], "pending_approval", r["reported_by"], r["report"],
                                          r["reported_at"], r["draft"], events=[r["seq"]])
                continue
            wo = out.get(wid)
            if wo is None:
                continue
            wo.events.append(r["seq"])
            if ev == "work_order_approved":
                wo.status, wo.approved_by, wo.approval_note = "approved", r["actor"], r.get("note", "")
                wo.edits = r.get("edits", {})
            elif ev == "work_order_rejected":
                wo.status, wo.rejected_reason = "rejected", r["reason"]
            elif ev == "work_order_issued":
                wo.status, wo.issued = "issued", True
            elif ev == "critical_spare_approved":
                wo.critical_approved[r["part_no"]] = r["actor"]
            elif ev == "spare_reserved":
                wo.reserved[r["part_no"]] = wo.reserved.get(r["part_no"], 0.0) + float(r["qty"])
            elif ev == "loto_recorded":
                wo.loto = r["state"]
                if r["state"] == "applied":
                    wo.loto_by.append(r["actor"])
                    wo.status = "in_repair"
            elif ev == "repair_captured":
                wo.status, wo.repair = "repaired", r["repair"]
            elif ev == "restart_authorised":
                wo.status, wo.restart_authorised_by = "restart_authorised", r["actor"]
            elif ev == "restart_accepted":
                wo.status, wo.restart_accepted_by = "restart_accepted", r["actor"]
            elif ev == "work_order_closed":
                wo.status, wo.closed_by = "closed", r["actor"]
        return out

    def get(self, wo_id: str) -> WorkOrderState | None:
        return self.all().get(wo_id)

    # ------------------------------------------------------------------ intake and draft
    def report_fault(self, text: str, reported_by: str, asset: str | None = None,
                     reported_at: str | None = None) -> tuple[WorkOrderState, Diagnosis]:
        if self._role(reported_by) == "unknown":
            self._refuse("report a fault", reported_by, None, f"'{reported_by}' is not on the roster")
        # Report times are in plant time, so a 1 a.m. breakdown in Pune is dated that day.
        # (Audit-log timestamps stay in UTC.)
        at = reported_at or datetime.now(PLANT_TZ).isoformat(timespec="seconds")
        diag = diagnose(text, at, asset=asset, settings=self.settings, reserved=self._open_reservations(), llm=self.llm)
        self.log.append("fault_reported", actor=reported_by, role=self._role(reported_by), asset=diag.asset,
                        report=text, reported_at=at)
        year = at[2:4]
        n = sum(1 for r in self.log.read() if r["event"] == "work_order_drafted") + 1
        wo_id = f"YP-{year}-{n:04d}"
        draft = {
            "asset": diag.asset,
            "asset_name": diag.asset_name,
            "priority": diag.priority,
            "priority_basis": diag.priority_basis,
            "probable_causes": [asdict(c) for c in diag.causes[:3]],
            "steps": [asdict(s) for s in diag.steps],
            "spares_proposed": [{"part_no": s.part_no, "qty": s.qty, "unit": s.unit, "critical": s.critical,
                                 "available": s.available, "flags": s.flags} for s in diag.spares],
            "estimated_downtime_h": diag.estimated_downtime_h,
            "evidence": [d["chunk_id"] for d in diag.documents],
            "similar_work_orders": [w["id"] for w in diag.similar_work_orders],
            "shift_notes": diag.shift_notes,
            "tips": diag.tips,
            "assigned_to": None,
        }
        self.log.append("work_order_drafted", actor=SYSTEM, role=SYSTEM_ROLE, wo_id=wo_id, asset=diag.asset,
                        reported_by=reported_by, report=text, reported_at=at, draft=draft)
        return self.get(wo_id), diag

    # ------------------------------------------------------------------ the lead's decision
    def approve(self, wo_id: str, by: str, note: str = "", edits: dict | None = None) -> WorkOrderState:
        action = "approve a work order" if not edits else "edit and approve a work order"
        self._require(action, by, ("maintenance_lead",), wo_id)
        wo = self._wo(action, by, wo_id)
        if wo.status != "pending_approval":
            self._refuse(action, by, wo_id, f"{wo_id} is {wo.status}, not pending approval")
        edits = edits or {}
        unknown = set(edits) - EDITABLE
        if unknown:
            self._refuse(action, by, wo_id, f"fields {sorted(unknown)} cannot be edited (steps and LOTO are fixed by SOP)")
        if "priority" in edits and edits["priority"] not in ("P1", "P2", "P3", "P4"):
            self._refuse(action, by, wo_id, "priority must be P1–P4 (KPC-SOP-002 §4)")
        if "assigned_to" in edits and self._role(edits["assigned_to"]) != "technician":
            self._refuse(action, by, wo_id, f"{edits['assigned_to']} is not a technician on the roster")
        if "spares" in edits:
            for line in edits["spares"]:
                if line["part_no"] not in self.spares:
                    self._refuse(action, by, wo_id, f"unknown part {line['part_no']}")
        self.log.append("work_order_approved", actor=by, role="maintenance_lead", wo_id=wo_id, note=note, edits=edits)
        return self.get(wo_id)

    def reject(self, wo_id: str, by: str, reason: str) -> WorkOrderState:
        self._require("reject a work order", by, ("maintenance_lead",), wo_id)
        wo = self._wo("reject a work order", by, wo_id)
        if wo.status != "pending_approval":
            self._refuse("reject a work order", by, wo_id, f"{wo_id} is {wo.status}, not pending approval")
        if not reason.strip():
            self._refuse("reject a work order", by, wo_id, "a reason is required")
        self.log.append("work_order_rejected", actor=by, role="maintenance_lead", wo_id=wo_id, reason=reason)
        return self.get(wo_id)

    # ------------------------------------------------------------------ gated actions
    def issue(self, wo_id: str) -> WorkOrderState:
        wo = self._wo("issue a work order", SYSTEM, wo_id)
        if wo.status != "approved":
            self._refuse("issue a work order", SYSTEM, wo_id,
                         f"{wo_id} is {wo.status}; only a work order approved by a maintenance lead can be issued")
        self.log.append("work_order_issued", actor=SYSTEM, role=SYSTEM_ROLE, wo_id=wo_id, approved_by=wo.approved_by)
        return self.get(wo_id)

    def approve_critical_spare(self, wo_id: str, part_no: str, by: str) -> WorkOrderState:
        self._require("approve a critical spare", by, ("maintenance_manager",), wo_id)
        wo = self._wo("approve a critical spare", by, wo_id)
        if wo.status in ("pending_approval", "rejected", "closed"):
            self._refuse("approve a critical spare", by, wo_id, f"{wo_id} is {wo.status}")
        sp = self.spares.get(part_no)
        if sp is None or not sp.critical:
            self._refuse("approve a critical spare", by, wo_id, f"{part_no} is not a critical spare")
        if part_no not in wo.approved_spares:
            self._refuse("approve a critical spare", by, wo_id, f"{part_no} is not on the approved work order")
        self.log.append("critical_spare_approved", actor=by, role="maintenance_manager", wo_id=wo_id, part_no=part_no)
        return self.get(wo_id)

    def reserve(self, wo_id: str, part_no: str, qty: float, by: str) -> WorkOrderState:
        role = self._require("reserve a spare", by, ("maintenance_lead", "stores"), wo_id)
        wo = self._wo("reserve a spare", by, wo_id)
        if wo.status in ("pending_approval", "rejected", "closed"):
            self._refuse("reserve a spare", by, wo_id,
                         f"{wo_id} is {wo.status}; spares are reserved only against an approved work order (KPC-SOP-005 §3)")
        allowed = wo.approved_spares
        if part_no not in allowed:
            self._refuse("reserve a spare", by, wo_id, f"{part_no} is not on the approved work order")
        if wo.reserved.get(part_no, 0.0) + qty > allowed[part_no]:
            self._refuse("reserve a spare", by, wo_id, f"{qty:g} would exceed the approved quantity {allowed[part_no]:g}")
        sp = self.spares[part_no]
        if sp.critical and part_no not in wo.critical_approved:
            self._refuse("reserve a spare", by, wo_id,
                         f"{part_no} is a critical spare; the maintenance manager must approve it first (KPC-SOP-005 §4)")
        available = sp.on_hand - self._open_reservations().get(part_no, 0.0)
        if qty > available:
            self._refuse("reserve a spare", by, wo_id, f"only {available:g} {sp.unit} of {part_no} available")
        self.log.append("spare_reserved", actor=by, role=role, wo_id=wo_id, part_no=part_no, qty=qty)
        return self.get(wo_id)

    def record_loto(self, wo_id: str, by: str, state: str, locks: list[str] | None = None) -> WorkOrderState:
        self._require("record LOTO", by, ("technician",), wo_id)
        wo = self._wo("record LOTO", by, wo_id)
        if state not in ("applied", "removed"):
            self._refuse("record LOTO", by, wo_id, "state must be 'applied' or 'removed'")
        if not wo.issued:
            self._refuse("record LOTO", by, wo_id, f"{wo_id} has not been issued")
        if state == "removed" and wo.loto != "applied":
            self._refuse("record LOTO", by, wo_id, "no LOTO applied on this work order")
        self.log.append("loto_recorded", actor=by, role="technician", wo_id=wo_id, state=state, locks=locks or [])
        return self.get(wo_id)

    def capture_repair(self, wo_id: str, by: str, cause_code: str, cause_found: str, fix: str,
                       parts_used: str, downtime_hours: float) -> WorkOrderState:
        self._require("capture a repair", by, ("technician",), wo_id)
        wo = self._wo("capture a repair", by, wo_id)
        if wo.status not in ("in_repair",):
            self._refuse("capture a repair", by, wo_id,
                         f"{wo_id} is {wo.status}; capture follows an issued work order with LOTO applied")
        if cause_code not in self.cause_codes:
            self._refuse("capture a repair", by, wo_id, f"unknown cause code {cause_code!r}")
        if not cause_found.strip() or not fix.strip():
            self._refuse("capture a repair", by, wo_id, "cause found and fix are required (KPC-SOP-002 §8)")
        self.log.append("repair_captured", actor=by, role="technician", wo_id=wo_id, repair={
            "cause_code": cause_code, "cause_found": cause_found, "fix": fix, "parts_used": parts_used or "none",
            "downtime_hours": float(downtime_hours), "technician": by})
        return self.get(wo_id)

    def authorise_restart(self, wo_id: str, by: str, checks_confirmed: list[str]) -> WorkOrderState:
        self._require("authorise a restart", by, ("maintenance_lead",), wo_id)
        wo = self._wo("authorise a restart", by, wo_id)
        if wo.status != "repaired":
            self._refuse("authorise a restart", by, wo_id, f"{wo_id} is {wo.status}; the repair must be captured first")
        if wo.loto == "applied":
            self._refuse("authorise a restart", by, wo_id, "LOTO is still applied (KPC-SOP-001 step 8)")
        missing = [c for c in restart_checks_for(wo.asset) if c not in checks_confirmed]
        if missing:
            self._refuse("authorise a restart", by, wo_id, f"KPC-SOP-002 §7 checks not confirmed: {missing}")
        self.log.append("restart_authorised", actor=by, role="maintenance_lead", wo_id=wo_id, checks=checks_confirmed)
        return self.get(wo_id)

    def accept_restart(self, wo_id: str, by: str) -> WorkOrderState:
        self._require("accept the machine", by, ("production_supervisor",), wo_id)
        wo = self._wo("accept the machine", by, wo_id)
        if wo.status != "restart_authorised":
            self._refuse("accept the machine", by, wo_id, f"{wo_id} is {wo.status}; restart not authorised")
        self.log.append("restart_accepted", actor=by, role="production_supervisor", wo_id=wo_id)
        return self.get(wo_id)

    def close(self, wo_id: str, by: str) -> WorkOrderState:
        self._require("close a work order", by, ("maintenance_lead",), wo_id)
        wo = self._wo("close a work order", by, wo_id)
        if wo.status != "restart_accepted":
            self._refuse("close a work order", by, wo_id, f"{wo_id} is {wo.status}; restart must be accepted first")
        rep = wo.repair or {}
        record = WorkOrder(
            id=wo_id, date=wo.reported_at[:10], asset=wo.asset, symptom=wo.report,
            cause_found=rep["cause_found"], fix=rep["fix"], parts_used=rep["parts_used"],
            downtime_hours=rep["downtime_hours"], technician=rep["technician"],
        )
        append_work_order(self.settings.captured_work_orders_path, record, rep["cause_code"])
        from .ingest import ingest

        # Rebuild the index (about a second at this size) so the repair, including any words
        # the corpus has never used, is searchable at once.
        ingest(self.settings)
        self.log.append("work_order_closed", actor=by, role="maintenance_lead", wo_id=wo_id,
                        history_record=record.id, cause_code=rep["cause_code"])
        return self.get(wo_id)
