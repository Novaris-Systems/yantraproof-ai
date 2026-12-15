# Provenance

YantraProof AI reuses the retrieval engine of AeroProof AI (Novaris-Systems/aeroproof-ai, commit 4e4e560, "M3 evaluation harness"), by the same owner.

| YantraProof module | Origin |
|---|---|
| `yantraproof/chunking.py`, `glossary.py` | Copied; docstrings changed only |
| `yantraproof/embeddings.py` | Adapted: TF-IDF uses a light stemmer (`maintenance_analyzer`) |
| `yantraproof/config.py` | Copied; settings renamed `YANTRAPROOF_*`, work-orders path added |
| `yantraproof/store.py` | Adapted: document `kind` and `code`, explicit chunk keys for work orders, `kinds` filter, MMR re-ranking, schema-safe reset |
| `yantraproof/ingest.py`, `retrieve.py`, `rag.py`, `llm.py`, `cli.py` | Adapted: work-order ingestion, metadata stripping, blended retrieval, maintenance system prompt, Hindi path |
| `yantraproof/data.py`, `m1_check.py`, `tables.py`, `diagnose.py`, `workorders.py`, `m2_scenarios.py` | New |
| `yantraproof/audit.py` | AeroProof's event-replay pattern; hash chain and verification are new |

Decision for M1: copy, not a shared package. See `docs/architecture/m1-retrieval.md`, section "Engine reuse".

No text from any equipment maker's manual is included. The manual excerpts and SOPs under `data/knowledge_base/` were written for this prototype.
