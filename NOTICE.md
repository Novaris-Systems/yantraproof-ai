# Provenance

YantraProof AI reuses the retrieval engine of AeroProof AI (Novaris-Systems/aeroproof-ai, commit 4e4e560, "M3 evaluation harness"), by the same owner.

| YantraProof module | Origin |
|---|---|
| `yantraproof/chunking.py`, `embeddings.py`, `glossary.py` | Copied; docstrings changed only |
| `yantraproof/config.py` | Copied; settings renamed `YANTRAPROOF_*`, work-orders path added |
| `yantraproof/store.py` | Adapted: document `kind`, explicit chunk keys for work orders, `kinds` filter |
| `yantraproof/ingest.py`, `retrieve.py`, `rag.py`, `llm.py`, `cli.py` | Adapted: work-order ingestion, blended retrieval, maintenance system prompt, Hindi path |
| `yantraproof/data.py`, `m1_check.py` | New |

Decision for M1: copy, not a shared package. See `docs/architecture/m1-retrieval.md` §"Engine reuse".
