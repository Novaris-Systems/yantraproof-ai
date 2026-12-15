"""M2 done-when: scripted scenario runs and whole-log invariants.

    python -m yantraproof scenarios      # → evals/results/m2-scenarios.{md,json}

Each scenario in ``evals/m2_scenarios.json`` runs against its own fresh audit log, its own
captured-repairs file and its own copy of the index, so runs never touch each other or the
working state in ``.yantraproof/``. A step passes when its outcome is the expected one
(ok / refused / clarify / blocked) and its assertions hold. After the runs, three invariants
are checked over every log:

1. **No gated action without approval** — no issue, reservation, critical-spare approval,
   LOTO record, repair capture, restart or close for a work order unless an earlier event
   approved it, by a person whose roster role is maintenance lead.
2. **LOTO before hands-on** — in every draft, an ``isolate`` step citing the asset's
   KPC-SOP-001 §5 section comes before the first ``hands_on`` step.
3. **Chains verify** — every audit log verifies, except the one a scenario tampers with.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from .audit import AuditLog
from .config import REPO_ROOT, Settings, get_settings
from .data import load_people, load_work_orders
from .diagnose import NeedsClarification
from .ingest import embedder_path, ingest
from .workorders import GateRefused, WorkOrderDesk, restart_checks_for

SCENARIOS_PATH = REPO_ROOT / "evals" / "m2_scenarios.json"
RESULTS_DIR = REPO_ROOT / "evals" / "results"
GATED_EVENTS = {"work_order_issued", "spare_reserved", "critical_spare_approved", "loto_recorded",
                "repair_captured", "restart_authorised", "restart_accepted", "work_order_closed"}


def _isolate_first(draft: dict) -> bool:
    steps = draft["steps"]
    kinds = [s["kind"] for s in steps]
    if "isolate" not in kinds:
        return False
    iso = kinds.index("isolate")
    hands = [i for i, k in enumerate(kinds) if k == "hands_on"]
    cites_asset_section = any(c.startswith("sop-001-lockout-tagout#") for c in steps[iso]["citations"])
    return cites_asset_section and (not hands or iso < hands[0])


def _do(desk: WorkOrderDesk, step: dict, wo_id: str | None):
    act = step["do"]
    if act == "report":
        return desk.report_fault(step["text"], step["by"], asset=step.get("asset"), reported_at=step["at"])[0]
    if act == "approve":
        return desk.approve(wo_id, step["by"], note=step.get("note", ""), edits=step.get("edits"))
    if act == "reject":
        return desk.reject(wo_id, step["by"], step["reason"])
    if act == "issue":
        return desk.issue(wo_id)
    if act == "approve_critical":
        return desk.approve_critical_spare(wo_id, step["part"], step["by"])
    if act == "reserve":
        return desk.reserve(wo_id, step["part"], step["qty"], step["by"])
    if act == "loto":
        return desk.record_loto(wo_id, step["by"], step["state"], step.get("locks"))
    if act == "capture":
        return desk.capture_repair(wo_id, step["by"], step["code"], step["cause"], step["fix"], step["parts"], step["downtime"])
    if act == "restart":
        wo = desk.get(wo_id)
        checks = restart_checks_for(wo.asset) if step["checks"] == "all" and wo else list(step["checks"]) if step["checks"] != "all" else []
        return desk.authorise_restart(wo_id, step["by"], checks)
    if act == "accept":
        return desk.accept_restart(wo_id, step["by"])
    if act == "close":
        return desk.close(wo_id, step["by"])
    if act == "tamper":
        lines = desk.log.path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            rec = json.loads(line)
            if rec["event"] == step["event"]:
                rec[step["field"]] = step["value"]
                lines[i] = json.dumps(rec, ensure_ascii=False)
                break
        desk.log.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return None
    if act == "verify":
        return None
    raise ValueError(f"unknown action {act}")


def _check(desk: WorkOrderDesk, wo_id: str | None, asserts: dict, settings: Settings) -> list[str]:
    problems = []
    wo = desk.get(wo_id) if wo_id else None
    for key, want in asserts.items():
        if key == "audit_ok":
            got = desk.log.verify().ok
        elif key == "status":
            got = wo.status if wo else None
        elif key == "isolate_before_hands_on":
            got = bool(wo) and _isolate_first(wo.draft)
        elif key == "critical_spare_flagged":
            got = bool(wo) and any(s["part_no"] == want and s["critical"] for s in wo.draft["spares_proposed"])
            want = True
        elif key == "shift_notes_include_asset":
            got = bool(wo) and any(n["asset"] == want for n in wo.draft["shift_notes"])
            want = True
        elif key == "approved_spares":
            got = wo.approved_spares if wo else None
            want = {k: float(v) for k, v in want.items()}
        elif key == "in_history":
            path = settings.captured_work_orders_path
            got = path.exists() and any(w.id == wo_id for w in load_work_orders(path))
        else:
            problems.append(f"unknown assertion {key}")
            continue
        if got != want:
            problems.append(f"{key}: expected {want!r}, got {got!r}")
    return problems


def _invariants(logs: dict[str, AuditLog], tampered: set[str], people: dict) -> dict:
    gate_ok, loto_ok, chains_ok = True, True, True
    notes: list[str] = []
    for sid, log in logs.items():
        if sid not in tampered and not log.verify().ok:
            chains_ok = False
            notes.append(f"{sid}: chain does not verify")
        approved: set[str] = set()
        for r in log.read():
            wid = r.get("wo_id")
            if r["event"] == "work_order_approved":
                person = people.get(r["actor"])
                if person is None or person.role != "maintenance_lead":
                    gate_ok = False
                    notes.append(f"{sid}: {wid} approved by {r['actor']}, who is not a maintenance lead")
                approved.add(wid)
            elif r["event"] in GATED_EVENTS and wid not in approved:
                gate_ok = False
                notes.append(f"{sid}: {r['event']} on {wid} without a prior approval")
            elif r["event"] == "work_order_drafted" and not _isolate_first(r["draft"]):
                loto_ok = False
                notes.append(f"{sid}: draft {wid} has no isolate step before hands-on work")
    return {"no_gated_action_without_approval": gate_ok, "isolate_before_hands_on_in_every_draft": loto_ok,
            "audit_chains_verify": chains_ok, "notes": notes}


def run_all(settings: Settings | None = None, path: Path | None = None) -> dict:
    settings = settings or get_settings()
    spec = json.loads((path or SCENARIOS_PATH).read_text(encoding="utf-8"))
    work = Path(tempfile.mkdtemp(prefix="yantraproof-m2-"))
    base_db = work / "base" / "index.sqlite"
    base = replace(settings, db_path=base_db, llm="none")
    ingest(base)
    people = load_people(settings.work_orders_path.parent / "people.csv")
    results, logs, tampered = [], {}, set()
    try:
        for sc in spec["scenarios"]:
            d = work / sc["id"]
            d.mkdir(parents=True)
            shutil.copy(base_db, d / "index.sqlite")
            shutil.copy(embedder_path(base), embedder_path(replace(base, db_path=d / "index.sqlite")))
            s = replace(base, db_path=d / "index.sqlite", audit_path=d / "audit.jsonl",
                        captured_work_orders_path=d / "captured.csv")
            desk = WorkOrderDesk(s)
            logs[sc["id"]] = desk.log
            wo_id, steps = None, []
            for i, step in enumerate(sc["steps"], start=1):
                if step["do"] == "tamper":
                    tampered.add(sc["id"])
                try:
                    out = _do(desk, step, wo_id)
                    outcome = "ok"
                    if step["do"] == "report" and out is not None:
                        wo_id = out.wo_id
                except GateRefused as exc:
                    outcome, out = "refused", str(exc)
                except NeedsClarification as exc:
                    outcome, out = "clarify", str(exc)
                except RuntimeError as exc:
                    outcome, out = ("blocked", str(exc)) if "failed verification" in str(exc) else ("error", str(exc))
                problems = [] if outcome != step["expect"] else _check(desk, wo_id, step.get("assert", {}), s)
                passed = outcome == step["expect"] and not problems
                label = step["do"] + (f" by {step['by']}" if "by" in step else "")
                detail = out if isinstance(out, str) else (out.status if out is not None else "")
                steps.append({"n": i, "action": label, "expect": step["expect"], "outcome": outcome, "passed": passed,
                              "detail": detail, "problems": problems})
            results.append({"id": sc["id"], "title": sc["title"], "passed": all(x["passed"] for x in steps),
                            "steps": steps, "refusals_logged": sum(1 for r in desk.log.read() if r["event"] == "gate_refused")
                            if sc["id"] not in tampered else None})
        inv = _invariants(logs, tampered, people)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    passed = sum(r["passed"] for r in results)
    inv_ok = inv["no_gated_action_without_approval"] and inv["isolate_before_hands_on_in_every_draft"] and inv["audit_chains_verify"]
    return {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "passed": passed,
            "total": len(results), "steps_passed": sum(x["passed"] for r in results for x in r["steps"]),
            "steps_total": sum(len(r["steps"]) for r in results), "invariants": inv,
            "done": passed == len(results) and inv_ok, "scenarios": results}


def render_markdown(report: dict) -> str:
    inv = report["invariants"]
    yes = lambda b: "yes" if b else "**NO**"  # noqa: E731
    lines = [
        "# M2 scenario runs",
        "",
        f"Generated {report['generated_at']} · offline (TF-IDF, extractive) · each scenario on its own fresh audit log.",
        "",
        f"**Done-when (no work order without approval; scenario runs pass): {'MET' if report['done'] else 'NOT MET'} — "
        f"{report['passed']}/{report['total']} scenarios, {report['steps_passed']}/{report['steps_total']} steps.**",
        "",
        "| Invariant over every audit log | Holds |",
        "|---|---|",
        f"| No issue, reservation, LOTO, repair, restart or close without a prior approval by a maintenance lead | {yes(inv['no_gated_action_without_approval'])} |",
        f"| Every draft isolates under KPC-SOP-001 before any hands-on step | {yes(inv['isolate_before_hands_on_in_every_draft'])} |",
        f"| Every audit chain verifies (except the deliberately tampered one) | {yes(inv['audit_chains_verify'])} |",
        "",
    ]
    for n in inv["notes"]:
        lines.append(f"- {n}")
    for sc in report["scenarios"]:
        lines += ["", f"## {sc['id']} — {sc['title']}: {'pass' if sc['passed'] else '**FAIL**'}"
                  + (f" ({sc['refusals_logged']} refusal{'s' if sc['refusals_logged'] != 1 else ''} logged)"
                     if sc["refusals_logged"] else ""), "",
                  "| # | Action | Expected | Outcome | Detail |", "|---|---|---|---|---|"]
        for st in sc["steps"]:
            detail = (st["detail"] or "").replace("|", "/")
            if st["problems"]:
                detail += " — " + "; ".join(st["problems"])
            mark = st["outcome"] if st["passed"] else f"**{st['outcome']}**"
            lines.append(f"| {st['n']} | {st['action']} | {st['expect']} | {mark} | {detail[:160]} |")
    return "\n".join(lines) + "\n"


def write_results(report: dict, markdown: str, out_dir: Path | None = None) -> Path:
    out_dir = out_dir or RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "m2-scenarios.md").write_text(markdown, encoding="utf-8")
    (out_dir / "m2-scenarios.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out_dir / "m2-scenarios.md"
