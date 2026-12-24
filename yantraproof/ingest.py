"""Ingest the controlled knowledge base and the work-order history into the SQLite index.

Two kinds of source go into one index:

* Markdown manual excerpts and SOPs under ``data/knowledge_base/`` — split on
  headings, then into overlapping windows (as in AeroProof); every table row is
  also indexed on its own (``tables.py``).
* Past work orders from ``data/synthetic/work_orders.csv`` — one chunk per
  work order, never split, keyed by the work-order id so a citation reads
  ``work-orders#WO-25-0142``.

Document metadata lines (``**Document ID:** KPC-SOP-001`` …) are taken out
before chunking and the ID is stored with the document for citations.

The document kind comes from the folder: ``manuals/`` → manual, ``sops/`` →
sop, anything else under the knowledge base → reference.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .chunking import chunk_markdown
from .config import REPO_ROOT, Settings, get_settings
from .data import load_assets, load_work_orders
from .embeddings import build_embedder
from .glossary import expand
from .store import ChunkStore, sha256_text
from .tables import table_row_chunks

WORK_ORDERS_DOC_ID = "work-orders"
CAPTURED_DOC_ID = "captured-work-orders"
_TABLE_ROW = " › table row: "
_KIND_BY_FOLDER = {"manuals": "manual", "sops": "sop"}


@dataclass(frozen=True)
class IngestReport:
    documents: int
    chunks: int
    work_orders: int
    embedder: str
    db_path: Path


_META_LINE = re.compile(r"^\*\*([A-Za-z ]+):\*\*\s*(.+?)\s*$")


def split_front_matter(markdown: str) -> tuple[dict[str, str], str]:
    """Pull the ``**Key:** value`` lines between the H1 and the first ``##`` heading out of the text.

    Those lines (Document ID, Version, Owner, Status) describe the document; indexed on their
    own they formed short, title-heavy chunks that outranked real sections. The document ID is
    kept and used in citations instead.
    """
    meta: dict[str, str] = {}
    kept: list[str] = []
    before_first_section = True
    for line in markdown.splitlines():
        if line.startswith("## "):
            before_first_section = False
        m = _META_LINE.match(line) if before_first_section else None
        if m:
            meta[m.group(1).strip().lower()] = m.group(2)
        else:
            kept.append(line)
    return meta, "\n".join(kept) + ("\n" if markdown.endswith("\n") else "")


def _title_of(markdown: str, fallback: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _doc_id(path: Path) -> str:
    return re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")


def _kind_of(path: Path, kb_dir: Path) -> str:
    parts = path.relative_to(kb_dir).parts
    return _KIND_BY_FOLDER.get(parts[0], "reference") if len(parts) > 1 else "reference"


def _display_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def embedder_path(settings: Settings) -> Path:
    return settings.db_path.with_suffix(f".{settings.embedder}.embedder")


def _embed_text_section(title: str, heading: str, body: str) -> str:
    # Title + heading give section context ("Ram Drift") even when the body only uses
    # codes; glossary expansion bridges codes and plain words. Stored text is untouched.
    return expand(f"{title}. {heading}.\n{body}")


def _embed_text_work_order(heading: str, body: str) -> str:
    return expand(f"Past work order {heading}. Repair history.\n{body}")


def _embed_head_section(title: str, heading: str) -> str:
    return expand(f"{title}. {heading}.")


def _embed_head_work_order(heading: str) -> str:
    return expand(f"Past work order {heading}.")


def ingest(settings: Settings | None = None, reset: bool = True) -> IngestReport:
    settings = settings or get_settings()
    kb_dir = settings.knowledge_base_dir
    files = sorted(p for p in kb_dir.rglob("*.md") if p.is_file())
    if not files:
        raise FileNotFoundError(f"No markdown documents found under {kb_dir}")

    # ---- markdown documents ----
    docs: list[tuple[Path, str, str, str, list[tuple[int, str, str]]]] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        meta, body = split_front_matter(text)
        triples = chunk_markdown(body, settings.chunk_chars, settings.chunk_overlap)
        # each table row also becomes its own chunk (see tables.py)
        if settings.table_rows:
            triples += [(len(triples) + i, h, t) for i, (h, t) in enumerate(table_row_chunks(body))]
        docs.append((path, text, meta.get("document id", ""), _kind_of(path, kb_dir), triples))

    def section_text(title: str, heading: str, body: str) -> str:
        # A table row is 5-15 words. With the document title or a section heading such as
        # "2. Press 2 (HP-02)" in front (plus their glossary aliases), the context became most
        # of the vector. A row's text field is the row alone; its title and heading are in the
        # heading field.
        if _TABLE_ROW in heading:
            return expand(body)
        return _embed_text_section(title, heading, body)

    # ---- work orders ----
    work_orders = []
    assets = {}
    if settings.work_orders_path.exists():
        work_orders = load_work_orders(settings.work_orders_path)
        assets_path = settings.work_orders_path.parent / "assets.csv"
        assets = load_assets(assets_path) if assets_path.exists() else {}
    ids = [wo.id for wo in work_orders]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate work-order ids in work_orders.csv")
    wo_triples = [(i, wo.heading, wo.render(assets.get(wo.asset))) for i, wo in enumerate(work_orders)]

    # ---- fit the embedder on everything that will be searched ----
    section_texts = [
        section_text(_title_of(text, path.stem), h, t)
        for path, text, _, _, triples in docs
        for _, h, t in triples
    ]
    wo_texts = [_embed_text_work_order(h, t) for _, h, t in wo_triples]
    captured_texts = []
    if settings.captured_work_orders_path.exists():
        cap_assets = assets or load_assets(settings.work_orders_path.parent / "assets.csv")
        captured_texts = [_embed_text_work_order(w.heading, w.render(cap_assets.get(w.asset)))
                          for w in load_work_orders(settings.captured_work_orders_path)]
    embedder = build_embedder(settings.embedder, settings.voyage_model)
    # Captured repairs are part of the vocabulary, so words that first appear in a repair
    # record ("pitted") are searchable.
    embedder.fit(section_texts + wo_texts + captured_texts)

    store = ChunkStore(settings.db_path)
    if reset:
        store.reset()
    for path, text, code, kind, triples in docs:
        if not triples:
            continue
        title = _title_of(text, path.stem)
        vectors = embedder.embed([section_text(title, h, t) for _, h, t in triples])
        heads = embedder.embed([_embed_head_section(title, h) for _, h, _ in triples])
        store.add_document(
            doc_id=_doc_id(path),
            source=str(path.relative_to(kb_dir)),
            title=title,
            content_sha=sha256_text(text),
            chunks=triples,
            embeddings=vectors,
            kind=kind,
            code=code,
            head_embeddings=heads,
        )
    if wo_triples:
        store.add_document(
            doc_id=WORK_ORDERS_DOC_ID,
            source=_display_path(settings.work_orders_path),
            title="Past work orders",
            content_sha=sha256_text(settings.work_orders_path.read_text(encoding="utf-8")),
            chunks=wo_triples,
            embeddings=embedder.embed(wo_texts),
            kind="work_order",
            chunk_keys=ids,
            head_embeddings=embedder.embed([_embed_head_work_order(h) for _, h, _ in wo_triples]),
        )

    embedder.save(embedder_path(settings))
    index_captured_work_orders(settings, store, embedder)
    store.set_meta("embedder", settings.embedder)
    store.set_meta("chunking", json.dumps({"chars": settings.chunk_chars, "overlap": settings.chunk_overlap}))
    store.set_meta("work_orders", str(len(work_orders)))
    store.set_meta("table_rows", "1" if settings.table_rows else "0")
    n_docs, n_chunks = store.count()
    store.close()
    return IngestReport(n_docs, n_chunks, len(work_orders), settings.embedder, settings.db_path)


def index_captured_work_orders(settings: Settings, store: ChunkStore | None = None, embedder=None) -> int:
    """Index repairs captured through the M2 workflow with the embedder fitted at ingest.

    ``ingest`` calls this after fitting on seed + captured text. Called on its own, it reuses
    the saved embedder, so words that appear only in new repairs are not yet in the
    vocabulary; ``WorkOrderDesk.close`` therefore runs a full ``ingest`` instead.
    """
    path = settings.captured_work_orders_path
    if not path.exists():
        return 0
    from .embeddings import load_embedder

    own_store = store is None
    store = store or ChunkStore(settings.db_path)
    embedder = embedder or load_embedder(settings.embedder, embedder_path(settings))
    wos = load_work_orders(path)
    assets_path = settings.work_orders_path.parent / "assets.csv"
    assets = load_assets(assets_path) if assets_path.exists() else {}
    triples = [(i, wo.heading, wo.render(assets.get(wo.asset))) for i, wo in enumerate(wos)]
    store.add_document(
        doc_id=CAPTURED_DOC_ID,
        source=_display_path(path),
        title="Repairs captured through YantraProof",
        content_sha=sha256_text(path.read_text(encoding="utf-8")),
        chunks=triples,
        embeddings=embedder.embed([_embed_text_work_order(h, t) for _, h, t in triples]),
        kind="work_order",
        chunk_keys=[wo.id for wo in wos],
        head_embeddings=embedder.embed([_embed_head_work_order(h) for _, h, _ in triples]),
    )
    if own_store:
        store.close()
    return len(wos)
