"""M1 done-when check: 10 sample questions must return a right source at rank 1–3.

    python -m yantraproof m1-check            # prints the table, writes evals/results/m1-retrieval.{md,json}

Scoring uses ``Retriever.search`` — one ranked list over manuals, SOPs and
work orders together (top 5, default score floor). That is stricter than the
blended retrieval ``ask`` uses, because documents and work orders compete for
the same three places.

Expected sources are declared in ``evals/m1_retrieval_questions.json``:

* a manual/SOP section — ``{"doc": "<doc id>", "heading_contains": "<text>"}``
* a past work order — ``{"work_orders": {"assets": [...], "any_of": [...]}}``:
  any work order on one of those assets whose symptom or cause found contains
  one of the phrases. Declared as a rule, not a list of ids, so the expected
  set was not picked by looking at search results.

Out-of-scope probes are reported separately and do not affect the pass mark.
The full evaluation harness (25 fault scenarios, citation accuracy, approval
gate) is M3.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .config import REPO_ROOT, Settings, get_settings
from .data import WorkOrder, load_work_orders
from .retrieve import Retriever
from .store import Hit

QUESTIONS_PATH = REPO_ROOT / "evals" / "m1_retrieval_questions.json"
RESULTS_DIR = REPO_ROOT / "evals" / "results"
PASS_RANK = 3
SEARCH_K = 5


@dataclass
class QuestionResult:
    id: str
    question: str
    passed: bool
    rank: int | None
    expected: str
    top: list[dict] = field(default_factory=list)


@dataclass
class ProbeResult:
    id: str
    question: str
    rejected: bool
    top: list[dict] = field(default_factory=list)


@dataclass
class M1Report:
    generated_at: str
    embedder: str
    passed: int
    total: int
    metrics: dict
    questions: list[QuestionResult]
    probes: list[ProbeResult]

    @property
    def done(self) -> bool:
        return self.passed == self.total


def _matches(hit: Hit, spec: dict, work_orders: dict[str, WorkOrder]) -> bool:
    c = hit.chunk
    if "work_orders" in spec:
        if c.kind != "work_order":
            return False
        wo = work_orders.get(c.chunk_id.split("#", 1)[1])
        if wo is None:
            return False
        rule = spec["work_orders"]
        text = f"{wo.symptom} {wo.cause_found}".lower()
        return wo.asset in rule["assets"] and any(p.lower() in text for p in rule["any_of"])
    return c.doc_id == spec["doc"] and spec["heading_contains"].lower() in c.heading.lower()


def _describe(spec: dict) -> str:
    if "work_orders" in spec:
        r = spec["work_orders"]
        return f"work order on {'/'.join(r['assets'])} mentioning {' | '.join(repr(p) for p in r['any_of'])}"
    return f"{spec['doc']} › “{spec['heading_contains']}”"


def _top(hits: list[Hit], n: int = 3) -> list[dict]:
    return [{"rank": i, "chunk_id": h.chunk.chunk_id, "citation": h.chunk.citation, "score": round(h.score, 3)}
            for i, h in enumerate(hits[:n], start=1)]


def run(settings: Settings | None = None, questions_path: Path | None = None) -> M1Report:
    settings = settings or get_settings()
    spec = json.loads((questions_path or QUESTIONS_PATH).read_text(encoding="utf-8"))
    work_orders = {wo.id: wo for wo in load_work_orders(settings.work_orders_path)}
    r = Retriever(settings)
    results: list[QuestionResult] = []
    probes: list[ProbeResult] = []
    try:
        for q in spec["questions"]:
            hits = r.search(q["question"], top_k=SEARCH_K)
            rank = next(
                (i for i, h in enumerate(hits, start=1) if any(_matches(h, e, work_orders) for e in q["expected"])),
                None,
            )
            results.append(QuestionResult(
                id=q["id"], question=q["question"], passed=bool(rank and rank <= PASS_RANK), rank=rank,
                expected=" or ".join(_describe(e) for e in q["expected"]), top=_top(hits),
            ))
        for p in spec.get("out_of_scope_probes", []):
            hits = r.search(p["question"], top_k=SEARCH_K)
            probes.append(ProbeResult(id=p["id"], question=p["question"], rejected=not hits, top=_top(hits, 2)))
    finally:
        r.close()

    n = len(results) or 1
    metrics = {
        "hit@1": round(sum(1 for x in results if x.rank == 1) / n, 2),
        "hit@3": round(sum(1 for x in results if x.rank and x.rank <= 3) / n, 2),
        "hit@5": round(sum(1 for x in results if x.rank) / n, 2),
        "mrr": round(sum(1 / x.rank for x in results if x.rank) / n, 3),
        "out_of_scope_rejected": f"{sum(p.rejected for p in probes)}/{len(probes)}",
    }
    return M1Report(
        generated_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        embedder=settings.embedder,
        passed=sum(x.passed for x in results),
        total=len(results),
        metrics=metrics,
        questions=results,
        probes=probes,
    )


def render_markdown(report: M1Report) -> str:
    verdict = "MET" if report.done else "NOT MET"
    lines = [
        "# M1 retrieval check",
        "",
        f"Generated {report.generated_at} · embedder `{report.embedder}` · single ranked search over manuals, SOPs and work orders (top {SEARCH_K}).",
        "",
        f"**Done-when (10 sample questions return the right source at rank 1–3): {verdict} — {report.passed}/{report.total}.**",
        "",
        f"hit@1 {report.metrics['hit@1']:.2f} · hit@3 {report.metrics['hit@3']:.2f} · hit@5 {report.metrics['hit@5']:.2f} · MRR {report.metrics['mrr']:.3f}",
        "",
        "| ID | Question | Result | Rank | Top result |",
        "|---|---|---|---|---|",
    ]
    for q in report.questions:
        top = q.top[0]["citation"] if q.top else "—"
        lines.append(f"| {q.id} | {q.question} | {'pass' if q.passed else '**FAIL**'} | {q.rank or '—'} | {top} |")
    lines += ["", "Expected sources:", ""]
    for q in report.questions:
        lines.append(f"- {q.id}: {q.expected}")
    if report.probes:
        lines += [
            "",
            f"## Out-of-scope probes (informational, not part of the pass mark): {report.metrics['out_of_scope_rejected']} rejected",
            "",
            "| ID | Question | Rejected? | Top result returned |",
            "|---|---|---|---|",
        ]
        for p in report.probes:
            top = f"{p.top[0]['citation']} (score {p.top[0]['score']})" if p.top else "—"
            lines.append(f"| {p.id} | {p.question} | {'yes' if p.rejected else '**no**'} | {top} |")
    return "\n".join(lines) + "\n"


def write_results(report: M1Report, out_dir: Path | None = None) -> tuple[Path, Path]:
    out_dir = out_dir or RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / "m1-retrieval.md"
    js = out_dir / "m1-retrieval.json"
    md.write_text(render_markdown(report), encoding="utf-8")
    payload = asdict(report)
    payload["done"] = report.done
    js.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return md, js
