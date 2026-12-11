"""LLM back-ends.

* ``ExtractiveLLM`` — no model at all. Returns the retrieved passages verbatim
  with citations, manuals/SOPs first and past work orders second. Exists so
  the whole pipeline runs and is tested with no credentials, and so later
  evaluation has a grounded baseline.
* ``AnthropicLLM`` — calls the Claude Messages API with a system prompt that
  restricts the answer to the supplied context, requires citations, puts
  lockout–tagout first, and treats work orders as history rather than
  instructions. It is also the only path for Hindi fault reports: the report
  is first rewritten as an English search query (the offline TF-IDF index is
  English-first), and the answer comes back in Hindi.
  Requires ANTHROPIC_API_KEY and the ``anthropic`` package. Wired, NOT yet
  executed in CI — see README "Status".

Adapted from AeroProof AI (see NOTICE.md): new system prompt, grouped
extractive output, Hindi query rewriting.
"""

from __future__ import annotations

import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .store import Hit

NOT_COVERED = "Not covered by the available manuals, SOPs or work orders."
HINDI_NEEDS_CLAUDE = (
    "Hindi fault reports need the Claude path (YANTRAPROOF_LLM=anthropic with ANTHROPIC_API_KEY set). "
    "The offline retriever is English-first; please restate the fault in English, or enable the Claude path."
)

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")

SYSTEM_PROMPT = """You are YantraProof AI, a decision-support assistant for the maintenance team at
Kaveri Precision Components, a fictional auto-parts plant used in a public prototype.
You answer ONLY from the context passages provided. Rules:

1. Every factual statement must cite its passage as [S<n>] using the labels given.
2. If the context does not contain the answer, say exactly:
   "Not covered by the available manuals, SOPs or work orders." and stop. Do not guess.
3. Never invent settings, limits, part numbers, stock levels, alarm codes or procedures.
4. Past work orders are history. Report them as what was found and done before
   ("on WO-25-0142 the cause was ..."), never as an instruction to repeat the same repair.
5. If you suggest any check that needs a guard, panel, cover, hose or valve opened,
   make lockout-tagout under KPC-SOP-001 the first step and cite it if it is in the context.
   If it is not in the context, still put it first and say the procedure was not retrieved.
6. You recommend; you do not decide. Work orders, spare reservations, setting changes and
   restarts need the maintenance lead's approval. Never suggest bypassing a safety device.
7. Answer in the language of the question (English or Hindi). Keep asset IDs, part numbers,
   alarm codes, numbers and [S<n>] labels exactly as written in the context.
8. Be concise. Use a short list or short paragraphs. No preamble.
"""

QUERY_REWRITE_PROMPT = """Rewrite the maintenance fault report or question below as one short English
search query for a plant maintenance knowledge base. Keep asset IDs, machine names, alarm codes and
numbers exactly. Output only the query, nothing else."""


def is_hindi(text: str) -> bool:
    """True if the text contains Devanagari script (Hindi, Marathi, ...)."""
    return bool(_DEVANAGARI.search(text))


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


def format_context(hits: list[Hit]) -> str:
    blocks = []
    for i, hit in enumerate(hits, start=1):
        c = hit.chunk
        blocks.append(f"[S{i}] {c.citation} ({c.kind}; source: {c.source})\n{c.text}")
    return "\n\n".join(blocks)


class LLM(ABC):
    name: str = "base"

    @abstractmethod
    def answer(self, question: str, hits: list[Hit]) -> LLMResponse: ...

    def to_retrieval_query(self, question: str) -> str | None:
        """English search query for a non-English question, or None if this back-end cannot do it."""
        return None


class ExtractiveLLM(LLM):
    name = "none"

    def answer(self, question: str, hits: list[Hit]) -> LLMResponse:
        if not hits:
            return LLMResponse(NOT_COVERED, model="extractive")
        lines = ["(No LLM configured — returning the most relevant passages verbatim.)", ""]
        groups = (
            ("From the manuals and SOPs:", [i for i, h in enumerate(hits, 1) if h.chunk.kind != "work_order"]),
            ("From past work orders (history, not instructions):", [i for i, h in enumerate(hits, 1) if h.chunk.kind == "work_order"]),
        )
        for header, idxs in groups:
            if not idxs:
                continue
            lines.append(header)
            lines.append("")
            for i in idxs:
                c = hits[i - 1].chunk
                lines.append(f"[S{i}] {c.citation}")
                lines.append(c.text.strip())
                lines.append("")
        return LLMResponse("\n".join(lines).strip(), model="extractive")


class AnthropicLLM(LLM):
    name = "anthropic"

    def __init__(self, model: str, max_tokens: int = 900) -> None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is not set; cannot use the anthropic LLM.")
        try:
            import anthropic  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Install the 'anthropic' package to use the anthropic LLM.") from exc
        self._client = anthropic.Anthropic()
        self._model = model
        self._max_tokens = max_tokens

    def _text(self, msg) -> str:  # pragma: no cover — needs network
        return "".join(block.text for block in msg.content if getattr(block, "type", "") == "text").strip()

    def to_retrieval_query(self, question: str) -> str | None:  # pragma: no cover — needs network
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=100,
            system=QUERY_REWRITE_PROMPT,
            messages=[{"role": "user", "content": question}],
        )
        return self._text(msg) or None

    def answer(self, question: str, hits: list[Hit]) -> LLMResponse:  # pragma: no cover — needs network
        if not hits:
            return LLMResponse(NOT_COVERED, model=self._model)
        user = f"Context passages:\n\n{format_context(hits)}\n\nQuestion: {question}"
        msg = self._client.messages.create(
            model=self._model,
            max_tokens=self._max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user}],
        )
        return LLMResponse(
            self._text(msg),
            model=self._model,
            input_tokens=getattr(msg.usage, "input_tokens", None),
            output_tokens=getattr(msg.usage, "output_tokens", None),
        )


def build_llm(kind: str, model: str, max_tokens: int) -> LLM:
    if kind == "none":
        return ExtractiveLLM()
    if kind == "anthropic":
        return AnthropicLLM(model=model, max_tokens=max_tokens)
    raise ValueError(f"Unknown LLM '{kind}'. Use 'none' or 'anthropic'.")
