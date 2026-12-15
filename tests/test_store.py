from pathlib import Path

import numpy as np
import pytest

from yantraproof.store import ChunkStore


def _unit(v):
    v = np.array(v, dtype=np.float32)
    return v / np.linalg.norm(v)


def test_store_roundtrip_and_cosine_order(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    vecs = np.vstack([_unit([1, 0, 0]), _unit([0, 1, 0]), _unit([1, 1, 0])])
    n = store.add_document(
        "doc-a", "a.md", "Doc A", "sha", [(0, "h0", "t0"), (1, "h1", "t1"), (2, "h2", "t2")], vecs,
        kind="manual", code="KPC-MAN-A",
    )
    assert n == 3
    assert store.count() == (1, 3)

    hits = store.search(_unit([1, 0.1, 0]), top_k=3)
    assert [h.chunk.chunk_id for h in hits] == ["doc-a#000", "doc-a#002", "doc-a#001"]
    assert hits[0].chunk.heading == "h0"
    assert hits[0].chunk.citation == "KPC-MAN-A · Doc A › h0"

    assert len(store.search(_unit([1, 0, 0]), top_k=3, min_score=0.9)) == 1
    assert store.get_chunk("doc-a#001").text == "t1"
    assert store.get_chunk("missing") is None

    store.set_meta("embedder", "tfidf")
    assert store.get_meta("embedder") == "tfidf"
    store.reset()
    assert store.count() == (0, 0)
    store.close()


def test_work_order_keys_kinds_filter_and_citation(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    store.add_document("man", "m.md", "Manual", "s1", [(0, "1. Scope", "x")], np.array([_unit([1, 0])]), kind="manual")
    store.add_document(
        "work-orders", "wo.csv", "Past work orders", "s2",
        [(0, "WO-25-0001 · HP-02 · 2025-01-02", "a"), (1, "WO-25-0004 · HP-02 · 2025-01-03", "b")],
        np.array([_unit([1, 0.2]), _unit([0.2, 1])]), kind="work_order", chunk_keys=["WO-25-0001", "WO-25-0004"],
    )
    assert store.get_chunk("work-orders#WO-25-0004").text == "b"
    assert store.count_by_kind() == {"manual": (1, 1), "work_order": (1, 2)}

    only_wo = store.search(_unit([1, 0]), top_k=5, kinds=["work_order"])
    assert {h.chunk.kind for h in only_wo} == {"work_order"}
    assert only_wo[0].chunk.citation == "Work order WO-25-0001 · HP-02 · 2025-01-02"

    with pytest.raises(ValueError, match="unknown kind"):
        store.search(_unit([1, 0]), kinds=["invoice"])
    with pytest.raises(ValueError, match="unknown document kind"):
        store.add_document("x", "x", "x", "s", [(0, "h", "t")], np.array([_unit([1, 0])]), kind="invoice")
    with pytest.raises(ValueError, match="unique"):
        store.add_document("y", "y", "y", "s", [(0, "h", "t"), (1, "h", "u")], np.array([_unit([1, 0])] * 2),
                           kind="work_order", chunk_keys=["K", "K"])
    store.close()


def test_mmr_promotes_a_different_result_over_a_near_duplicate(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    dup = _unit([1, 0.05, 0])
    vecs = np.vstack([_unit([1, 0, 0]), dup, _unit([0.7, 0.7, 0])])
    store.add_document("d", "d.md", "D", "s", [(0, "a", "a"), (1, "a-copy", "a2"), (2, "b", "b")], vecs)
    q = _unit([1, 0.3, 0])
    plain = [h.chunk.heading for h in store.search(q, top_k=2, mmr_lambda=1.0)]
    diverse = [h.chunk.heading for h in store.search(q, top_k=2, mmr_lambda=0.5)]
    assert plain == ["a-copy", "a"]          # two near-identical chunks fill the list
    assert diverse[0] == "a-copy" and diverse[1] == "b"  # MMR keeps the best copy, then the different one
    with pytest.raises(ValueError):
        store.search(q, mmr_lambda=1.5)
    store.close()


def test_dim_mismatch_raises(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    store.add_document("d", "d.md", "D", "sha", [(0, "h", "t")], np.ones((1, 4), dtype=np.float32) / 2)
    with pytest.raises(ValueError, match="query dim"):
        store.search(np.ones(3, dtype=np.float32))
    store.close()


def test_index_from_an_older_schema_is_detected_and_rebuilt(tmp_path: Path) -> None:
    import sqlite3

    db = tmp_path / "old.sqlite"
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE documents (doc_id TEXT PRIMARY KEY, source TEXT, title TEXT, sha256 TEXT, n_chunks INTEGER);"
        "CREATE TABLE chunks (chunk_id TEXT PRIMARY KEY, doc_id TEXT, ordinal INTEGER, heading TEXT, text TEXT, embedding BLOB, dim INTEGER);"
    )
    con.close()
    store = ChunkStore(db)
    with pytest.raises(RuntimeError, match="older version"):
        store.search(np.ones(2, dtype=np.float32))
    store.reset()
    store.add_document("d", "d.md", "D", "s", [(0, "h", "t")], np.array([_unit([1, 0])]))
    assert store.search(_unit([1, 0]))[0].chunk.text == "t"
    store.close()


def test_heading_field_lifts_the_section_that_is_about_the_query(tmp_path: Path) -> None:
    store = ChunkStore(tmp_path / "idx.sqlite")
    text = np.vstack([_unit([1, 0.2, 0]), _unit([0.9, 0.1, 0.4])])
    heads = np.vstack([_unit([0, 0, 1]), _unit([1, 0, 0])])  # second section's heading is about the query
    store.add_document("d", "d.md", "D", "s", [(0, "passing mention", "a"), (1, "about it", "b")], text,
                       head_embeddings=heads)
    q = _unit([1, 0, 0])
    assert [h.chunk.heading for h in store.search(q, top_k=2)] == ["passing mention", "about it"]
    blended = store.search(q, top_k=2, heading_weight=0.3)
    assert [h.chunk.heading for h in blended] == ["about it", "passing mention"]
    assert blended[0].score == pytest.approx(0.7 * float(text[1] @ q) + 0.3 * 1.0, abs=1e-5)
    with pytest.raises(ValueError):
        store.search(q, heading_weight=-0.1)
    with pytest.raises(ValueError, match="same shape"):
        store.add_document("e", "e.md", "E", "s", [(0, "h", "t")], text[:1], head_embeddings=heads)
    store.close()
