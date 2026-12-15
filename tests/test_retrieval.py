"""End-to-end retrieval tests over the real synthetic corpus.

These run with no network and no API keys (tfidf embedder, extractive LLM).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from yantraproof.config import REPO_ROOT, Settings
from yantraproof.embeddings import _stem
from yantraproof.ingest import ingest, split_front_matter
from yantraproof.llm import HINDI_NEEDS_CLAUDE, NOT_COVERED, is_hindi
from yantraproof.rag import ask, save_trace
from yantraproof.retrieve import Retriever


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    db = tmp_path_factory.mktemp("index") / "index.sqlite"
    s = Settings(
        knowledge_base_dir=REPO_ROOT / "data" / "knowledge_base",
        work_orders_path=REPO_ROOT / "data" / "synthetic" / "work_orders.csv",
        db_path=db,
        embedder="tfidf",
        llm="none",
        top_k=5,
        min_score=0.05,
        mmr_lambda=0.7,
        heading_weight=0.3,
        table_rows=False,
    )
    report = ingest(s)
    assert report.work_orders == 150
    assert report.documents == 12  # 1 reference + 5 manuals + 5 SOPs + the work-order history
    return s


def test_metadata_lines_are_not_indexed_but_the_document_id_is_kept(settings: Settings) -> None:
    meta, body = split_front_matter("# T\n\n**Document ID:** KPC-SOP-001\n**Version:** 1\n\n## 1. Scope\n\n**Bold:** stays\n")
    assert meta == {"document id": "KPC-SOP-001", "version": "1"}
    assert "Document ID" not in body and "**Bold:** stays" in body
    r = Retriever(settings)
    try:
        hit = r.search("lockout tagout eight steps", kinds=["sop"])[0]
    finally:
        r.close()
    assert hit.chunk.code == "KPC-SOP-001"
    assert hit.chunk.citation.startswith("KPC-SOP-001 · ")
    assert hit.chunk.heading != "(introduction)"


def test_work_orders_are_citable_by_their_own_id(settings: Settings) -> None:
    r = Retriever(settings)
    try:
        hits = r.search("compressor oil separator failed, oily air at tools", kinds=["work_order"], top_k=3)
    finally:
        r.close()
    assert hits and all(h.chunk.kind == "work_order" for h in hits)
    top = hits[0].chunk
    wo_id = top.chunk_id.split("#", 1)[1]
    assert top.chunk_id == f"work-orders#{wo_id}" and wo_id.startswith("WO-")
    assert top.text.startswith(wo_id) and "Cause found:" in top.text
    assert top.citation.startswith(f"Work order {wo_id}")


def test_blended_search_returns_documents_and_history_separately(settings: Settings) -> None:
    r = Retriever(settings)
    try:
        b = r.search_blended("Press 2 losing pressure, oil warm", k_documents=3, k_work_orders=3)
    finally:
        r.close()
    assert len(b.documents) == 3 and len(b.work_orders) == 3
    assert all(h.chunk.kind != "work_order" for h in b.documents)
    assert all(h.chunk.kind == "work_order" for h in b.work_orders)
    # MMR: the three work orders shown are not three copies of the same record
    assert len({h.chunk.text.split("Symptom:")[1] for h in b.work_orders}) == 3


def test_ask_extractive_trace_cites_every_passage_and_separates_history(settings: Settings, tmp_path: Path) -> None:
    trace = ask("Who must approve a work order before work starts?", settings)
    assert trace.model == "extractive"
    assert trace.retrieval_query == trace.question
    assert len(trace.retrieved) == 6
    assert trace.citations_used == [f"S{i}" for i in range(1, 7)]
    assert "From past work orders (history, not instructions):" in trace.answer
    assert any(r.citation.startswith("KPC-SOP-002") for r in trace.retrieved)
    path = save_trace(trace, tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["retrieved"][0]["chunk_id"] and data["retrieved"][0]["kind"]


def test_no_hits_returns_not_covered(settings: Settings) -> None:
    strict = Settings(**{**settings.__dict__, "min_score": 0.99})
    trace = ask("quantum chromodynamics lattice spacing", strict)
    assert trace.answer == NOT_COVERED
    assert trace.retrieved == []


def test_hindi_report_offline_is_declined_clearly_not_answered_wrongly(settings: Settings) -> None:
    q = "प्रेस 2 का प्रेशर गिर रहा है, तेल गरम है"
    assert is_hindi(q) and not is_hindi("Press 2 losing pressure")
    trace = ask(q, settings)
    assert trace.answer == HINDI_NEEDS_CLAUDE
    assert trace.retrieved == []


def test_embedder_mismatch_is_detected(settings: Settings) -> None:
    other = Settings(**{**settings.__dict__, "embedder": "voyage"})
    with pytest.raises(RuntimeError, match="built with embedder"):
        Retriever(other)


@pytest.mark.parametrize("a,b", [("grades", "grade"), ("creeping", "creep"), ("drifts", "drift"),
                                 ("approved", "approve"), ("litres", "litre"), ("stopped", "stop")])
def test_light_stemmer_joins_word_forms(a: str, b: str) -> None:
    assert _stem(a) == _stem(b)


@pytest.mark.parametrize("word", ["press", "drill", "hp02", "b-220", "oil", "loss"])
def test_light_stemmer_leaves_codes_and_short_words(word: str) -> None:
    assert _stem(word) == word
