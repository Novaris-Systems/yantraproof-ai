"""Runtime configuration, loaded from environment variables / .env.

Nothing here requires an API key. The defaults run fully offline so the
prototype can be exercised without credentials; the Anthropic path is
enabled only when ANTHROPIC_API_KEY is present and YANTRAPROOF_LLM=anthropic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

REPO_ROOT = Path(__file__).resolve().parent.parent


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    return value if value not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    # Paths
    knowledge_base_dir: Path = field(
        default_factory=lambda: Path(_env("YANTRAPROOF_KB_DIR", str(REPO_ROOT / "data" / "knowledge_base")))
    )
    work_orders_path: Path = field(
        default_factory=lambda: Path(
            _env("YANTRAPROOF_WORK_ORDERS", str(REPO_ROOT / "data" / "synthetic" / "work_orders.csv"))
        )
    )
    db_path: Path = field(
        default_factory=lambda: Path(_env("YANTRAPROOF_DB_PATH", str(REPO_ROOT / ".yantraproof" / "index.sqlite")))
    )
    # M2 runtime state (never committed): the audit log is the system of record for work orders;
    # repairs closed by a maintenance lead are appended to the captured work-order file and indexed.
    audit_path: Path = field(
        default_factory=lambda: Path(_env("YANTRAPROOF_AUDIT_PATH", str(REPO_ROOT / ".yantraproof" / "audit.jsonl")))
    )
    captured_work_orders_path: Path = field(
        default_factory=lambda: Path(
            _env("YANTRAPROOF_CAPTURED_WORK_ORDERS", str(REPO_ROOT / ".yantraproof" / "captured_work_orders.csv"))
        )
    )

    # Chunking (manuals and SOPs; each work order is always one chunk)
    chunk_chars: int = field(default_factory=lambda: int(_env("YANTRAPROOF_CHUNK_CHARS", "900")))
    chunk_overlap: int = field(default_factory=lambda: int(_env("YANTRAPROOF_CHUNK_OVERLAP", "150")))

    # Embeddings: "tfidf" (local, no key) or "voyage" (needs VOYAGE_API_KEY)
    embedder: str = field(default_factory=lambda: _env("YANTRAPROOF_EMBEDDER", "tfidf"))
    voyage_model: str = field(default_factory=lambda: _env("VOYAGE_MODEL", "voyage-3"))

    # LLM: "none" (extractive, no key) or "anthropic" (needs ANTHROPIC_API_KEY)
    llm: str = field(default_factory=lambda: _env("YANTRAPROOF_LLM", "none"))
    anthropic_model: str = field(default_factory=lambda: _env("ANTHROPIC_MODEL", "claude-sonnet-5-5"))
    max_tokens: int = field(default_factory=lambda: int(_env("YANTRAPROOF_MAX_TOKENS", "900")))

    # Retrieval
    top_k: int = field(default_factory=lambda: int(_env("YANTRAPROOF_TOP_K", "5")))
    min_score: float = field(default_factory=lambda: float(_env("YANTRAPROOF_MIN_SCORE", "0.05")))
    # Diversity re-ranking (maximal marginal relevance). 1.0 = plain cosine ranking.
    mmr_lambda: float = field(default_factory=lambda: float(_env("YANTRAPROOF_MMR_LAMBDA", "0.7")))
    # Weight of the title + section-heading field in relevance (0 = text only). Fixed at 0.3
    # before it was first measured; see docs/architecture/m1-retrieval.md.
    heading_weight: float = field(default_factory=lambda: float(_env("YANTRAPROOF_HEADING_WEIGHT", "0.3")))
    # Also index every markdown table row as its own chunk (tables.py). Off by default:
    # measured worse on the development questions (docs/architecture/m1-retrieval.md).
    table_rows: bool = field(default_factory=lambda: _env("YANTRAPROOF_TABLE_ROWS", "0") not in ("0", "false", "no"))


def get_settings() -> Settings:
    return Settings()
