"""Query the index and return traceable hits.

Two ways to search:

* ``search`` — one ranked list across manuals, SOPs and work orders (or a
  subset via ``kinds``). This is what the M1 retrieval check scores.

Relevance blends the chunk text with its title and section heading
(``YANTRAPROOF_HEADING_WEIGHT``, default 0.3). Both re-rank with maximal marginal relevance (``YANTRAPROOF_MMR_LAMBDA``,
default 0.7) so near-duplicate work orders do not fill every place; see
``ChunkStore.search``.
* ``search_blended`` — the documents (manuals, SOPs, reference) and the
  repair history ranked separately and returned as two lists, so an answer
  always shows what the manual says *and* what was found last time, even when
  one source type dominates the scores. This is what ``ask`` uses.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import Settings, get_settings
from .embeddings import load_embedder
from .glossary import expand
from .ingest import embedder_path
from .store import ChunkStore, Hit

DOCUMENT_KINDS = ("manual", "sop", "reference")
HISTORY_KINDS = ("work_order",)


@dataclass(frozen=True)
class BlendedHits:
    documents: list[Hit]
    work_orders: list[Hit]

    def all(self) -> list[Hit]:
        return [*self.documents, *self.work_orders]


class Retriever:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        if not self.settings.db_path.exists():
            raise FileNotFoundError(
                f"Index not found at {self.settings.db_path}. Run: python -m yantraproof ingest"
            )
        self.store = ChunkStore(self.settings.db_path)
        indexed_with = self.store.get_meta("embedder")
        if indexed_with and indexed_with != self.settings.embedder:
            raise RuntimeError(
                f"Index was built with embedder '{indexed_with}' but YANTRAPROOF_EMBEDDER='{self.settings.embedder}'. "
                "Re-run ingest or change the setting."
            )
        self.embedder = load_embedder(self.settings.embedder, embedder_path(self.settings))

    def _vec(self, query: str):
        return self.embedder.embed([expand(query)])[0]

    def search(
        self,
        query: str,
        top_k: int | None = None,
        min_score: float | None = None,
        kinds: tuple[str, ...] | list[str] | None = None,
    ) -> list[Hit]:
        return self.store.search(
            self._vec(query),
            top_k=top_k or self.settings.top_k,
            min_score=self.settings.min_score if min_score is None else min_score,
            kinds=kinds,
            mmr_lambda=self.settings.mmr_lambda,
            heading_weight=self.settings.heading_weight,
        )

    def search_blended(
        self, query: str, k_documents: int = 3, k_work_orders: int = 3, min_score: float | None = None
    ) -> BlendedHits:
        vec = self._vec(query)
        floor = self.settings.min_score if min_score is None else min_score
        return BlendedHits(
            documents=self.store.search(vec, top_k=k_documents, min_score=floor, kinds=DOCUMENT_KINDS,
                                        mmr_lambda=self.settings.mmr_lambda,
                                        heading_weight=self.settings.heading_weight),
            work_orders=self.store.search(vec, top_k=k_work_orders, min_score=floor, kinds=HISTORY_KINDS,
                                          mmr_lambda=self.settings.mmr_lambda,
                                          heading_weight=self.settings.heading_weight),
        )

    def close(self) -> None:
        self.store.close()
