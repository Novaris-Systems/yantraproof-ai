"""Command-line interface (M1).

    python -m yantraproof ingest                    # index manuals, SOPs and work orders
    python -m yantraproof status                    # what is indexed, which back-ends are active
    python -m yantraproof search "<query>"          # top-k chunks with scores (optionally --kind)
    python -m yantraproof ask "<question>"          # retrieve + answer + trace
    python -m yantraproof m1-check                  # the M1 done-when check

M2 workflow (every command is checked against the roster and written to the audit log):

    python -m yantraproof report "<fault>" --by "T. Sawant" [--asset HP-02]
    python -m yantraproof wo list | wo show YP-26-0001
    python -m yantraproof approve YP-26-0001 --by "K. Deshmukh" [--priority P2 --assign "D. Joshi" ...]
    python -m yantraproof reject  YP-26-0001 --by "K. Deshmukh" --reason "..."
    python -m yantraproof issue YP-26-0001
    python -m yantraproof approve-critical YP-26-0001 --part KPC-HV-0270 --by "V. Bhosale"
    python -m yantraproof reserve YP-26-0001 --part KPC-HV-0270 --qty 1 --by "J. Pillai"
    python -m yantraproof loto YP-26-0001 --by "D. Joshi" --state applied --locks L-17
    python -m yantraproof capture YP-26-0001 --by "D. Joshi" --code HYD-RELIEF --cause "..." --fix "..." --parts "KPC-HV-0270 x1" --downtime 4
    python -m yantraproof restart YP-26-0001 --by "K. Deshmukh" --all-checks
    python -m yantraproof accept YP-26-0001 --by "R. Naik"
    python -m yantraproof close YP-26-0001 --by "K. Deshmukh"
    python -m yantraproof audit verify | audit tail
    python -m yantraproof scenarios                 # the M2 done-when scenario runs
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import get_settings


def _cmd_ingest(args: argparse.Namespace) -> int:
    from .ingest import ingest

    report = ingest(get_settings())
    print(f"Indexed {report.documents} documents / {report.chunks} chunks "
          f"(including {report.work_orders} past work orders, one chunk each)")
    print(f"Embedder: {report.embedder}   DB: {report.db_path}")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    from .store import ChunkStore

    s = get_settings()
    print(f"Knowledge base : {s.knowledge_base_dir}")
    print(f"Work orders    : {s.work_orders_path}")
    print(f"Index          : {s.db_path} ({'present' if s.db_path.exists() else 'missing — run ingest'})")
    print(f"Embedder       : {s.embedder}")
    print(f"LLM            : {s.llm}" + (f" ({s.anthropic_model})" if s.llm == "anthropic" else " (extractive, no key needed)"))
    if s.db_path.exists():
        store = ChunkStore(s.db_path)
        for kind, (n_docs, n_chunks) in store.count_by_kind().items():
            print(f"  {kind:<10} {n_docs:>3} document(s)  {n_chunks:>4} chunks")
        for doc_id, source, title, kind, n in store.list_documents():
            if kind != "work_order":
                print(f"    - {doc_id:<40} {n:>3} chunks  {title}")
        store.close()
    return 0


def _cmd_search(args: argparse.Namespace) -> int:
    from .retrieve import Retriever

    r = Retriever(get_settings())
    try:
        hits = r.search(args.query, top_k=args.top_k, kinds=args.kind)
    finally:
        r.close()
    if not hits:
        print("No passages above the minimum score.")
        return 1
    for i, h in enumerate(hits, start=1):
        c = h.chunk
        print(f"[S{i}] score={h.score:.3f}  [{c.kind}] {c.citation}  ({c.chunk_id})")
        preview = c.text.strip().replace("\n", " ")
        print(f"      {preview[:220]}{'…' if len(preview) > 220 else ''}")
    return 0


def _cmd_ask(args: argparse.Namespace) -> int:
    from .rag import ask, save_trace

    trace = ask(args.question, get_settings(), k_documents=args.k_docs, k_work_orders=args.k_work_orders)
    print(trace.answer)
    if trace.retrieved:
        print()
        if trace.retrieval_query != trace.question:
            print(f"Retrieval query: {trace.retrieval_query}")
        print("Sources:")
        for ref in trace.retrieved:
            flag = "" if ref.label in trace.citations_used else "  (retrieved, not cited)"
            print(f"  [{ref.label}] [{ref.kind}] {ref.citation}  score={ref.score}{flag}")
    if args.trace_dir:
        path = save_trace(trace, Path(args.trace_dir))
        print(f"\nTrace written: {path}")
    return 0


def _cmd_m1_check(args: argparse.Namespace) -> int:
    from .m1_check import render_markdown, run, write_results

    heldout = bool(args.questions)
    name = args.name or ("m1-heldout" if heldout else "m1-retrieval")
    report = run(get_settings(), Path(args.questions) if args.questions else None, name=name)
    text = render_markdown(report, title="M1 held-out retrieval check" if heldout else None, criterion=not heldout)
    print(text)
    if not args.no_write:
        md, js = write_results(report, Path(args.out) if args.out else None, markdown=text)
        print(f"Written: {md}\n         {js}")
    return 0 if report.done or not args.strict else 4


def render_diagnosis(diag, wo_id: str) -> str:
    out = [f"DRAFT {wo_id} — awaiting maintenance lead approval (nothing is issued, reserved or restarted yet)",
           f"Asset: {diag.asset} ({diag.asset_name})   Suggested priority: {diag.priority} (KPC-SOP-002 §4)",
           f"Report: {diag.report}", ""]
    if diag.retrieval_query != diag.report:
        out += [f"Retrieval query: {diag.retrieval_query}", ""]
    n = len(diag.similar_work_orders)
    out.append(f"Probable causes (from {n} similar past faults{', WEAK match' if diag.weak_history_match else ''}):")
    for c in diag.causes[:3]:
        out.append(f"  {c.rank}. {c.label} [{c.code or 'uncoded'}] — {c.count}/{n}; e.g. {', '.join(c.work_orders[:3])}; "
                   f"median downtime {c.median_downtime_h:g} h")
    out += ["", "Plan (in this order):"]
    for st in diag.steps:
        out.append(f"  {st.order}. [{st.kind}] {st.text}")
        out.append(f"       cites: {', '.join(st.citations)}")
    if diag.spares:
        out += ["", "Spares for the leading causes (proposed, not reserved):"]
        for sp in diag.spares:
            flag = f"  ⚠ {'; '.join(sp.flags)}" if sp.flags else ""
            out.append(f"  {sp.part_no} {sp.description}: need {sp.qty:g} {sp.unit}, available {sp.available:g} "
                       f"({sp.location}){flag}")
    if diag.tips:
        out += ["", "From senior technicians' past repairs:"]
        out += [f"  {t['tip']} ({', '.join(t['work_orders'])})" for t in diag.tips]
    if diag.shift_notes:
        out += ["", "Shift notes, last 3 days:"]
        out += [f"  {n['date']} {n['shift']} {n['asset']} ({n['logged_by']}): {n['note']}" for n in diag.shift_notes[-6:]]
    out += ["", "Documents:"] + [f"  {d['citation']}  ({d['chunk_id']})" for d in diag.documents]
    return "\n".join(out)


def _desk():
    from .workorders import WorkOrderDesk
    from .llm import build_llm

    s = get_settings()
    llm = build_llm(s.llm, s.anthropic_model, s.max_tokens) if s.llm != "none" else None
    return WorkOrderDesk(s, llm=llm)


def _cmd_report(args: argparse.Namespace) -> int:
    from .diagnose import NeedsClarification

    try:
        wo, diag = _desk().report_fault(args.text, args.by, asset=args.asset, reported_at=args.at)
    except NeedsClarification as exc:
        print(f"Need more information: {exc}")
        if exc.candidates:
            print(f"Re-run with --asset one of: {', '.join(exc.candidates)}")
        return 3
    print(diag.to_json() if args.json else render_diagnosis(diag, wo.wo_id))
    return 0


def _show(wo) -> None:
    print(f"{wo.wo_id}  {wo.asset}  {wo.status}  reported {wo.reported_at} by {wo.reported_by}")
    print(f"  report: {wo.report}")
    if wo.approved_by:
        print(f"  approved by {wo.approved_by}{' with edits ' + str(wo.edits) if wo.edits else ''}{': ' + wo.approval_note if wo.approval_note else ''}")
    if wo.rejected_reason:
        print(f"  rejected: {wo.rejected_reason}")
    print(f"  approved spares: {wo.approved_spares if wo.status != 'pending_approval' else '(not yet approved)'}")
    if wo.reserved:
        print(f"  reserved: {wo.reserved}; critical approved by: {wo.critical_approved}")
    print(f"  LOTO: {wo.loto}{' by ' + ', '.join(wo.loto_by) if wo.loto_by else ''}")
    if wo.repair:
        print(f"  repair: [{wo.repair['cause_code']}] {wo.repair['cause_found']} | {wo.repair['fix']}")
    for who, label in ((wo.restart_authorised_by, "restart authorised by"), (wo.restart_accepted_by, "accepted by"),
                       (wo.closed_by, "closed by")):
        if who:
            print(f"  {label} {who}")
    print(f"  audit events: {wo.events}")


def _cmd_wo(args: argparse.Namespace) -> int:
    desk = _desk()
    if args.action == "list":
        for wo in desk.all().values():
            if not args.status or wo.status == args.status:
                print(f"{wo.wo_id}  {wo.asset:<7} {wo.status:<19} {wo.report[:60]}")
        return 0
    wo = desk.get(args.wo_id or "")
    if wo is None:
        print(f"unknown work order {args.wo_id}", file=sys.stderr)
        return 2
    if args.json:
        import json

        print(json.dumps(wo.to_dict(), indent=2, ensure_ascii=False))
    else:
        _show(wo)
    return 0


def _parse_spares(text: str) -> list[dict]:
    lines = []
    for item in filter(None, (x.strip() for x in text.split(","))):
        part, _, qty = item.partition(":")
        lines.append({"part_no": part.strip(), "qty": float(qty or 1)})
    return lines


def _gated(fn) -> int:
    from .workorders import GateRefused

    try:
        wo = fn()
    except GateRefused as exc:
        print(f"REFUSED — {exc}", file=sys.stderr)
        return 5
    _show(wo)
    return 0


def _cmd_approve(args: argparse.Namespace) -> int:
    edits = {}
    if args.priority:
        edits["priority"] = args.priority
    if args.assign:
        edits["assigned_to"] = args.assign
    if args.spares is not None:
        edits["spares"] = _parse_spares(args.spares)
    if args.downtime is not None:
        edits["estimated_downtime_h"] = args.downtime
    return _gated(lambda: _desk().approve(args.wo_id, args.by, note=args.note or "", edits=edits or None))


def _cmd_restart(args: argparse.Namespace) -> int:
    from .workorders import restart_checks_for

    desk = _desk()
    wo = desk.get(args.wo_id)
    checks = list(args.confirm or [])
    if args.all_checks and wo is not None:
        checks = restart_checks_for(wo.asset)
    return _gated(lambda: desk.authorise_restart(args.wo_id, args.by, checks))


def _cmd_audit(args: argparse.Namespace) -> int:
    from .audit import AuditLog

    log = AuditLog(get_settings().audit_path)
    if args.action == "verify":
        v = log.verify()
        print(f"{'OK' if v.ok else 'BROKEN'} — {v.records} records" + ("" if v.ok else f"; first bad line {v.first_bad_line}: {v.reason}"))
        return 0 if v.ok else 6
    for r in log.read()[-args.n:]:
        extra = {k: v for k, v in r.items() if k not in {"seq", "ts", "event", "actor", "role", "prev", "hash", "draft"}}
        print(f"{r['seq']:>4} {r['ts']} {r['event']:<24} {r['actor']} ({r['role']}) {extra}")
    return 0


def _cmd_scenarios(args: argparse.Namespace) -> int:
    from .m2_scenarios import render_markdown, run_all, write_results

    report = run_all(get_settings())
    text = render_markdown(report)
    print(text)
    if not args.no_write:
        print(f"Written: {write_results(report, text)}")
    return 0 if report["passed"] == report["total"] else 4


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yantraproof", description="YantraProof AI — governed maintenance copilot (public prototype)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ingest", help="build the index from manuals, SOPs and work orders").set_defaults(fn=_cmd_ingest)
    sub.add_parser("status", help="show index and back-end status").set_defaults(fn=_cmd_status)

    p = sub.add_parser("search", help="retrieve top-k chunks for a query")
    p.add_argument("query")
    p.add_argument("--top-k", type=int, default=None)
    p.add_argument("--kind", action="append", choices=["manual", "sop", "reference", "work_order"],
                   help="restrict to a source kind (repeatable)")
    p.set_defaults(fn=_cmd_search)

    p = sub.add_parser("ask", help="retrieve manuals/SOPs and past work orders, answer with citations, emit a trace")
    p.add_argument("question")
    p.add_argument("--k-docs", type=int, default=3, help="manual/SOP passages to retrieve (default 3)")
    p.add_argument("--k-work-orders", type=int, default=3, help="past work orders to retrieve (default 3)")
    p.add_argument("--trace-dir", default=None, help="directory to write the JSON trace into")
    p.set_defaults(fn=_cmd_ask)

    p = sub.add_parser("m1-check", help="run the M1 done-when check (10 questions, right source at rank 1-3)")
    p.add_argument("--out", default=None, help="results directory (default evals/results)")
    p.add_argument("--no-write", action="store_true")
    p.add_argument("--strict", action="store_true", help="exit 4 unless all questions pass")
    p.add_argument("--questions", default=None, help="alternative question file (e.g. evals/m1_heldout_questions.json)")
    p.add_argument("--name", default=None, help="results file stem (default m1-retrieval, or m1-heldout with --questions)")
    p.set_defaults(fn=_cmd_m1_check)

    # ---- M2 workflow ----
    p = sub.add_parser("report", help="report a fault: diagnosis + draft work order (pending approval)")
    p.add_argument("text")
    p.add_argument("--by", required=True, help="who is reporting (must be on the roster)")
    p.add_argument("--asset", default=None)
    p.add_argument("--at", default=None, help="ISO time of the report (default now)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=_cmd_report)

    p = sub.add_parser("wo", help="list or show work orders (replayed from the audit log)")
    p.add_argument("action", choices=["list", "show"])
    p.add_argument("wo_id", nargs="?")
    p.add_argument("--status", default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=_cmd_wo)

    p = sub.add_parser("approve", help="maintenance lead approves (optionally with edits)")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.add_argument("--note", default="")
    p.add_argument("--priority", choices=["P1", "P2", "P3", "P4"])
    p.add_argument("--assign", help="technician to assign")
    p.add_argument("--spares", help='replace the spares list, e.g. "KPC-HV-0270:1,KPC-OIL-046:10"')
    p.add_argument("--downtime", type=float)
    p.set_defaults(fn=_cmd_approve)

    p = sub.add_parser("reject", help="maintenance lead rejects with a reason")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().reject(a.wo_id, a.by, a.reason)))

    p = sub.add_parser("issue", help="issue an approved work order to the shop floor")
    p.add_argument("wo_id")
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().issue(a.wo_id)))

    p = sub.add_parser("approve-critical", help="maintenance manager approves a critical spare")
    p.add_argument("wo_id")
    p.add_argument("--part", required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().approve_critical_spare(a.wo_id, a.part, a.by)))

    p = sub.add_parser("reserve", help="reserve a spare against an approved work order")
    p.add_argument("wo_id")
    p.add_argument("--part", required=True)
    p.add_argument("--qty", type=float, default=1)
    p.add_argument("--by", required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().reserve(a.wo_id, a.part, a.qty, a.by)))

    p = sub.add_parser("loto", help="technician records LOTO applied or removed")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.add_argument("--state", required=True, choices=["applied", "removed"])
    p.add_argument("--locks", default="")
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().record_loto(a.wo_id, a.by, a.state, [x for x in a.locks.split(",") if x])))

    p = sub.add_parser("capture", help="technician records the cause found and the fix")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.add_argument("--code", required=True, help="cause code (see data/synthetic/cause_codes.csv)")
    p.add_argument("--cause", required=True)
    p.add_argument("--fix", required=True)
    p.add_argument("--parts", default="none")
    p.add_argument("--downtime", type=float, required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().capture_repair(a.wo_id, a.by, a.code, a.cause, a.fix, a.parts, a.downtime)))

    p = sub.add_parser("restart", help="maintenance lead authorises restart (KPC-SOP-002 §7 checks)")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.add_argument("--confirm", action="append", help="a check that was done (repeatable)")
    p.add_argument("--all-checks", action="store_true", help="confirm every SOP-002 §7 check for this asset")
    p.set_defaults(fn=_cmd_restart)

    p = sub.add_parser("accept", help="production supervisor accepts the machine back")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().accept_restart(a.wo_id, a.by)))

    p = sub.add_parser("close", help="maintenance lead closes; the repair joins the searchable history")
    p.add_argument("wo_id")
    p.add_argument("--by", required=True)
    p.set_defaults(fn=lambda a: _gated(lambda: _desk().close(a.wo_id, a.by)))

    p = sub.add_parser("audit", help="verify or show the audit log")
    p.add_argument("action", choices=["verify", "tail"])
    p.add_argument("-n", type=int, default=20)
    p.set_defaults(fn=_cmd_audit)

    p = sub.add_parser("scenarios", help="run the M2 scenario runs (done-when)")
    p.add_argument("--no-write", action="store_true")
    p.set_defaults(fn=_cmd_scenarios)

    args = parser.parse_args(argv)
    try:
        return int(args.fn(args))
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except BrokenPipeError:  # output piped into head/less and closed early
        return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
