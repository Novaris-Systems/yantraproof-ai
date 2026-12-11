"""Command-line interface (M1).

    python -m yantraproof ingest                    # index manuals, SOPs and work orders
    python -m yantraproof status                    # what is indexed, which back-ends are active
    python -m yantraproof search "<query>"          # top-k chunks with scores (optionally --kind)
    python -m yantraproof ask "<question>"          # retrieve + answer + trace
    python -m yantraproof m1-check                  # the M1 done-when check

Workflow, approval gate and audit log commands arrive with M2.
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
