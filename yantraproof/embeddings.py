"""Embedding back-ends.

Two implementations share one interface so the store and retriever do not
care which is in use:

* ``TfidfEmbedder`` — local, deterministic, no network. Fitted on the corpus
  at ingest time and persisted next to the index. Unlike AeroProof's, it uses a
  light stemmer (``maintenance_analyzer``) so plural and -ing/-ed forms match. Good enough for a small
  maintenance corpus and lets the demo run with no credentials at all.
* ``VoyageEmbedder`` — dense embeddings via Voyage AI (Anthropic's
  recommended embedding partner; Anthropic itself does not offer an
  embeddings endpoint). Requires VOYAGE_API_KEY and the ``voyageai`` package.
  This path is wired but has NOT been executed in CI; see README "Status".
"""

from __future__ import annotations

import os
import pickle
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Sequence

import numpy as np


class Embedder(ABC):
    name: str = "base"

    @abstractmethod
    def fit(self, texts: Sequence[str]) -> None:
        """Optional corpus-level fit. No-op for API embedders."""

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> np.ndarray:
        """Return an (n, dim) float32 array of L2-normalised vectors."""

    @abstractmethod
    def save(self, path: Path) -> None: ...

    @classmethod
    @abstractmethod
    def load(cls, path: Path) -> "Embedder": ...


def _normalise(matrix: np.ndarray) -> np.ndarray:
    matrix = matrix.astype(np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


_TOKEN = re.compile(r"(?u)\b\w\w+\b")


def _stem(word: str) -> str:
    """Light, conservative suffix stripping so 'grades'/'grade', 'creeping'/'creeps'/'creep',
    'approved'/'approve' meet in the index. Deliberately simple and deterministic; codes,
    numbers and short words are left alone."""
    if len(word) <= 4 or not word.isalpha():
        return word
    if word.endswith("ies") and len(word) > 5:
        word = word[:-3] + "y"
    elif word.endswith("s") and not word.endswith(("ss", "us", "is")):
        word = word[:-1]
    for suffix in ("ing", "ed"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[: -len(suffix)]
            if len(word) > 4 and word[-1] == word[-2] and word[-1] not in "lsz":
                word = word[:-1]  # stopped -> stop, but keep 'drill', 'press'
            break
    if word.endswith("e") and len(word) > 4:
        word = word[:-1]
    return word


def maintenance_analyzer(text: str) -> list[str]:
    """Lower-case, tokenise, drop English stop words, stem; unigrams + bigrams.

    Module-level so the fitted vectorizer can be pickled next to the index.
    """
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    tokens = [_stem(t) for t in _TOKEN.findall(text.lower()) if t not in ENGLISH_STOP_WORDS]
    return tokens + [f"{a} {b}" for a, b in zip(tokens, tokens[1:])]


class TfidfEmbedder(Embedder):
    name = "tfidf"

    def __init__(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._vectorizer = TfidfVectorizer(
            analyzer=maintenance_analyzer,
            sublinear_tf=True,
            min_df=1,
        )
        self._fitted = False

    def fit(self, texts: Sequence[str]) -> None:
        self._vectorizer.fit(list(texts))
        self._fitted = True

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not self._fitted:
            raise RuntimeError("TfidfEmbedder must be fitted (run ingest) before embedding.")
        matrix = self._vectorizer.transform(list(texts)).toarray()
        return _normalise(matrix)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as fh:
            pickle.dump(self._vectorizer, fh)

    @classmethod
    def load(cls, path: Path) -> "TfidfEmbedder":
        inst = cls()
        with path.open("rb") as fh:
            inst._vectorizer = pickle.load(fh)  # noqa: S301 — file is produced locally by ingest
        inst._fitted = True
        return inst


class VoyageEmbedder(Embedder):
    name = "voyage"

    def __init__(self, model: str = "voyage-3") -> None:
        if not os.getenv("VOYAGE_API_KEY"):
            raise RuntimeError("VOYAGE_API_KEY is not set; cannot use the voyage embedder.")
        try:
            import voyageai  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'voyageai' package to use the voyage embedder.") from exc
        self._client = voyageai.Client()
        self._model = model

    def fit(self, texts: Sequence[str]) -> None:  # API embedders need no fit
        return None

    def embed(self, texts: Sequence[str]) -> np.ndarray:  # pragma: no cover — needs network
        result = self._client.embed(list(texts), model=self._model)
        return _normalise(np.array(result.embeddings))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self._model, encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "VoyageEmbedder":
        return cls(model=path.read_text(encoding="utf-8").strip())


def build_embedder(kind: str, voyage_model: str = "voyage-3") -> Embedder:
    if kind == "tfidf":
        return TfidfEmbedder()
    if kind == "voyage":
        return VoyageEmbedder(model=voyage_model)
    raise ValueError(f"Unknown embedder '{kind}'. Use 'tfidf' or 'voyage'.")


def load_embedder(kind: str, path: Path) -> Embedder:
    if kind == "tfidf":
        return TfidfEmbedder.load(path)
    if kind == "voyage":
        return VoyageEmbedder.load(path)
    raise ValueError(f"Unknown embedder '{kind}'.")
