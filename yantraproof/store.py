"""SQLite-backed chunk store.

Every chunk is stored with its source document, the document's *kind*
(``manual``, ``sop``, ``reference`` or ``work_order``), a heading path and a float32
embedding blob, so a retrieved passage can always be traced back to the
exact file and section, or the exact work order, it came from (BR-01).

Chunk ids are stable across re-ingests:

* manual / SOP sections:  ``hp02-troubleshooting#004``  (document id + ordinal)
* past work orders:       ``work-orders#WO-25-0142``    (document id + work-order id)

Similarity search is cosine over L2-normalised vectors. For the current
corpus size a NumPy dot product over all rows is instant; ``search`` is the
single seam where an ANN index (sqlite-vec) can be swapped in later.

Adapted from AeroProof AI's store (see NOTICE.md): adds the ``kind``
column, explicit chunk keys and a ``kinds`` filter on search.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

KINDS = ("manual", "sop", "reference", "work_order")

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    doc_id      TEXT PRIMARY KEY,
    source      TEXT NOT NULL,
    title       TEXT NOT NULL,
    code        TEXT NOT NULL DEFAULT '',
    kind        TEXT NOT NULL,
    sha256      TEXT NOT NULL,
    n_chunks    INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id    TEXT PRIMARY KEY,
    doc_id      TEXT NOT NULL REFERENCES documents(doc_id) ON DELETE CASCADE,
    ordinal     INTEGER NOT NULL,
    heading     TEXT NOT NULL,
    text        TEXT NOT NULL,
    embedding   BLOB NOT NULL,
    head_embedding BLOB,
    dim         INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key         TEXT PRIMARY KEY,
    value       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
"""


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    source: str
    title: str
    code: str
    kind: str
    ordinal: int
    heading: str
    text: str

    @property
    def citation(self) -> str:
        """Human-readable pointer a technician can open: file › section, or the work-order id."""
        if self.kind == "work_order":
            return f"Work order {self.heading}"
        prefix = f"{self.code} · " if self.code else ""
        return f"{prefix}{self.title} › {self.heading}"


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_SELECT = """SELECT c.chunk_id, c.doc_id, d.source, d.title, d.code, d.kind, c.ordinal, c.heading, c.text"""


class ChunkStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(SCHEMA)
        cols = {r[1] for r in self._conn.execute("PRAGMA table_info(documents)").fetchall()}
        ccols = {r[1] for r in self._conn.execute("PRAGMA table_info(chunks)").fetchall()}
        self._stale_schema = not ({"code", "kind"} <= cols and "head_embedding" in ccols)

    # ---- lifecycle -------------------------------------------------------
    def close(self) -> None:
        self._conn.close()

    def reset(self) -> None:
        """Drop and recreate all tables, so an index built by an older schema is replaced cleanly."""
        self._conn.executescript("DROP TABLE IF EXISTS chunks; DROP TABLE IF EXISTS documents; DROP TABLE IF EXISTS meta;")
        self._conn.executescript(SCHEMA)
        self._conn.commit()
        self._stale_schema = False

    # ---- metadata --------------------------------------------------------
    def set_meta(self, key: str, value: str) -> None:
        self._conn.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, value))
        self._conn.commit()

    def get_meta(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    # ---- writes ----------------------------------------------------------
    def add_document(
        self,
        doc_id: str,
        source: str,
        title: str,
        content_sha: str,
        chunks: Iterable[tuple[int, str, str]],
        embeddings: np.ndarray,
        kind: str = "manual",
        chunk_keys: Sequence[str] | None = None,
        code: str = "",
        head_embeddings: np.ndarray | None = None,
    ) -> int:
        """Insert a document and its chunks. ``chunks`` yields (ordinal, heading, text).

        ``chunk_keys`` (optional, one per chunk) replaces the zero-padded ordinal in the
        chunk id — used for work orders so a citation reads ``work-orders#WO-25-0142``.
        """
        if kind not in KINDS:
            raise ValueError(f"unknown document kind '{kind}'; expected one of {KINDS}")
        chunk_list = list(chunks)
        if len(chunk_list) != embeddings.shape[0]:
            raise ValueError("chunk/embedding count mismatch")
        if head_embeddings is not None and head_embeddings.shape != embeddings.shape:
            raise ValueError("head_embeddings must have the same shape as embeddings")
        if chunk_keys is not None:
            if len(chunk_keys) != len(chunk_list):
                raise ValueError("chunk_keys must have one entry per chunk")
            if len(set(chunk_keys)) != len(chunk_keys):
                raise ValueError("chunk_keys must be unique within a document")
        dim = int(embeddings.shape[1])
        self._conn.execute(
            "INSERT OR REPLACE INTO documents(doc_id, source, title, code, kind, sha256, n_chunks) VALUES (?,?,?,?,?,?,?)",
            (doc_id, source, title, code, kind, content_sha, len(chunk_list)),
        )
        self._conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc_id,))
        rows = []
        for i, (ordinal, heading, text) in enumerate(chunk_list):
            key = chunk_keys[i] if chunk_keys is not None else f"{ordinal:03d}"
            rows.append(
                (
                    f"{doc_id}#{key}",
                    doc_id,
                    ordinal,
                    heading,
                    text,
                    embeddings[i].astype(np.float32).tobytes(),
                    None if head_embeddings is None else head_embeddings[i].astype(np.float32).tobytes(),
                    dim,
                )
            )
        self._conn.executemany(
            "INSERT INTO chunks(chunk_id, doc_id, ordinal, heading, text, embedding, head_embedding, dim)"
            " VALUES (?,?,?,?,?,?,?,?)",
            rows,
        )
        self._conn.commit()
        return len(rows)

    # ---- reads -----------------------------------------------------------
    def count(self) -> tuple[int, int]:
        docs = self._conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        chunks = self._conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        return int(docs), int(chunks)

    def count_by_kind(self) -> dict[str, tuple[int, int]]:
        """{kind: (documents, chunks)}"""
        out: dict[str, tuple[int, int]] = {}
        for kind, n_docs, n_chunks in self._conn.execute(
            "SELECT kind, COUNT(*), SUM(n_chunks) FROM documents GROUP BY kind ORDER BY kind"
        ).fetchall():
            out[kind] = (int(n_docs), int(n_chunks or 0))
        return out

    def list_documents(self) -> list[tuple[str, str, str, str, int]]:
        return [
            (r[0], r[1], r[2], r[3], int(r[4]))
            for r in self._conn.execute(
                "SELECT doc_id, source, title, kind, n_chunks FROM documents ORDER BY kind, doc_id"
            ).fetchall()
        ]

    def get_chunk(self, chunk_id: str) -> Chunk | None:
        row = self._conn.execute(
            f"{_SELECT} FROM chunks c JOIN documents d ON d.doc_id = c.doc_id WHERE c.chunk_id = ?",
            (chunk_id,),
        ).fetchone()
        return Chunk(*row) if row else None

    def find_chunks(self, doc_id: str, heading_contains: str) -> list[Chunk]:
        """Chunks of one document whose heading contains the text (case-insensitive), in order."""
        self._check_schema()
        rows = self._conn.execute(
            f"{_SELECT} FROM chunks c JOIN documents d ON d.doc_id = c.doc_id "
            "WHERE c.doc_id = ? AND instr(lower(c.heading), lower(?)) > 0 ORDER BY c.ordinal",
            (doc_id, heading_contains),
        ).fetchall()
        return [Chunk(*r) for r in rows]

    def _check_schema(self) -> None:
        if self._stale_schema:
            raise RuntimeError(f"Index at {self.db_path} was built by an older version. Run: python -m yantraproof ingest")

    def _all_vectors(
        self, kinds: Sequence[str] | None = None
    ) -> tuple[list[Chunk], np.ndarray, np.ndarray | None]:
        """Chunks, their text vectors and their heading vectors (None if the index has none)."""
        self._check_schema()
        sql = f"{_SELECT}, c.embedding, c.dim, c.head_embedding FROM chunks c JOIN documents d ON d.doc_id = c.doc_id"
        params: tuple = ()
        if kinds:
            unknown = set(kinds) - set(KINDS)
            if unknown:
                raise ValueError(f"unknown kind(s) {sorted(unknown)}; expected any of {KINDS}")
            sql += f" WHERE d.kind IN ({','.join('?' for _ in kinds)})"
            params = tuple(kinds)
        sql += " ORDER BY c.doc_id, c.ordinal"
        rows = self._conn.execute(sql, params).fetchall()
        if not rows:
            return [], np.zeros((0, 0), dtype=np.float32), None
        chunks = [Chunk(*r[:9]) for r in rows]
        dim = int(rows[0][10])
        matrix = np.vstack([np.frombuffer(r[9], dtype=np.float32).reshape(1, dim) for r in rows])
        if all(r[11] is not None for r in rows):
            heads = np.vstack([np.frombuffer(r[11], dtype=np.float32).reshape(1, dim) for r in rows])
        else:
            heads = None
        return chunks, matrix, heads

    def search(
        self,
        query_vec: np.ndarray,
        top_k: int = 5,
        min_score: float = 0.0,
        kinds: Sequence[str] | None = None,
        mmr_lambda: float = 1.0,
        mmr_pool: int = 40,
        heading_weight: float = 0.0,
    ) -> list[Hit]:
        """Cosine similarity search, optionally restricted to some document kinds.

        ``mmr_lambda`` < 1 re-ranks the best ``mmr_pool`` candidates by maximal marginal
        relevance: each next result is chosen for ``lambda * relevance - (1 - lambda) *
        similarity to the results already chosen``. With 150 work orders, many of them
        near-identical ("Press 2 losing pressure, oil warm" eight times), plain cosine
        fills the list with copies; MMR keeps the best copy and makes room for the manual
        section and for work orders with a *different* cause. ``Hit.score`` is always the
        relevance below (before the MMR penalty), so scores in an MMR-ordered list need
        not be descending.
        ``mmr_lambda`` = 1.0 gives plain cosine ranking.

        ``heading_weight`` (w) blends in a second field: relevance =
        (1 − w) · cos(query, chunk text) + w · cos(query, document title + section heading).
        A section *about* the query topic ("4. Critical Spares") then beats a section that
        only mentions it in passing. Work orders have no section heading; their heading
        field is the work-order id, asset and date, so they gain on asset names only.
        Redundancy for MMR is always measured on the text vectors.
        """
        if not 0.0 <= mmr_lambda <= 1.0:
            raise ValueError("mmr_lambda must be between 0 and 1")
        if not 0.0 <= heading_weight <= 1.0:
            raise ValueError("heading_weight must be between 0 and 1")
        chunks, matrix, heads = self._all_vectors(kinds)
        if not chunks:
            return []
        q = query_vec.astype(np.float32).reshape(-1)
        if q.shape[0] != matrix.shape[1]:
            raise ValueError(
                f"query dim {q.shape[0]} != index dim {matrix.shape[1]}; re-run ingest with the same embedder"
            )
        scores = matrix @ q
        if heading_weight > 0.0 and heads is not None:
            scores = (1.0 - heading_weight) * scores + heading_weight * (heads @ q)
        order = [int(i) for i in np.argsort(-scores, kind="stable") if float(scores[i]) >= min_score]
        if mmr_lambda >= 1.0 or len(order) <= 1:
            return [Hit(chunks[i], float(scores[i])) for i in order[:top_k]]

        pool = order[: max(mmr_pool, top_k)]
        selected: list[int] = []
        while pool and len(selected) < top_k:
            if not selected:
                best = pool[0]
            else:
                chosen = matrix[selected]
                best, best_val = pool[0], -np.inf
                for i in pool:
                    redundancy = float(np.max(chosen @ matrix[i]))
                    val = mmr_lambda * float(scores[i]) - (1.0 - mmr_lambda) * redundancy
                    if val > best_val:
                        best, best_val = i, val
            selected.append(best)
            pool.remove(best)
        return [Hit(chunks[i], float(scores[i])) for i in selected]
