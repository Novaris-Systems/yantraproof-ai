"""Retrieval-augmented answer with a full trace record.

Every call produces an ``AnswerTrace``: the question, the query actually
used for retrieval (different only for Hindi questions on the Claude path),
the exact chunks retrieved (ids, kinds, scores, sources), the model and the
answer. Traces are what the M3 evaluation harness will score and what the M2
approval gate will attach to a draft work order.

Adapted from AeroProof AI (see NOTICE.md): blended retrieval (documents and
work orders ranked separately) and the Hindi path.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .config import Settings, get_settings
from .llm import HINDI_NEEDS_CLAUDE, build_llm, is_hindi
from .retrieve import Retriever

_CITATION = re.compile(r"\[S(\d+)\]")


@dataclass(frozen=True)
class RetrievedRef:
    label: str
    chunk_id: str
    kind: str
    source: str
    citation: str
    score: float


@dataclass
class AnswerTrace:
    question: str
    retrieval_query: str
    answer: str
    model: str
    embedder: str
    retrieved: list[RetrievedRef]
    citations_used: list[str]
    uncited_labels: list[str]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, ensure_ascii=False)


def ask(
    question: str,
    settings: Settings | None = None,
    k_documents: int = 3,
    k_work_orders: int = 3,
) -> AnswerTrace:
    settings = settings or get_settings()
    llm = build_llm(settings.llm, settings.anthropic_model, settings.max_tokens)

    retrieval_query = question
    if is_hindi(question):
        rewritten = llm.to_retrieval_query(question)
        if not rewritten:
            return AnswerTrace(
                question=question, retrieval_query="", answer=HINDI_NEEDS_CLAUDE,
                model=getattr(llm, "_model", "extractive"), embedder=settings.embedder,
                retrieved=[], citations_used=[], uncited_labels=[],
            )
        retrieval_query = rewritten

    retriever = Retriever(settings)
    try:
        hits = retriever.search_blended(retrieval_query, k_documents=k_documents, k_work_orders=k_work_orders).all()
    finally:
        retriever.close()

    response = llm.answer(question, hits)
    refs = [
        RetrievedRef(
            label=f"S{i}",
            chunk_id=h.chunk.chunk_id,
            kind=h.chunk.kind,
            source=h.chunk.source,
            citation=h.chunk.citation,
            score=round(h.score, 4),
        )
        for i, h in enumerate(hits, start=1)
    ]
    used = sorted({f"S{m}" for m in _CITATION.findall(response.text)}, key=lambda s: int(s[1:]))
    unused = [r.label for r in refs if r.label not in used]
    return AnswerTrace(
        question=question,
        retrieval_query=retrieval_query,
        answer=response.text,
        model=response.model,
        embedder=settings.embedder,
        retrieved=refs,
        citations_used=used,
        uncited_labels=unused,
    )


def save_trace(trace: AnswerTrace, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    stamp = trace.timestamp.replace(":", "").replace("+00:00", "Z")
    path = directory / f"trace-{stamp}.json"
    path.write_text(trace.to_json(), encoding="utf-8")
    return path
