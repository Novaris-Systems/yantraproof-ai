"""Index markdown table rows as chunks of their own.

Manual specifications, oil grades, temperature limits and PM schedules sit in
markdown tables. Inside a 900-character section chunk, one row ("Hydraulic oil
| ISO VG 46 …") is diluted by every other row, so a question about that single
fact ranks the section low. Each data row is therefore also indexed on its own,
with its column names and its section heading:

    heading: "2. Specifications › table row: Hydraulic oil"
    text:    "Item: Hydraulic oil; Value: ISO VG 46 anti-wear hydraulic oil (HLP 46)"

The section chunk is kept as well, so nothing that was findable before is lost.
A row chunk cites the same document and section as its table. Its text field is
the row alone (a title or heading would swamp five words); the document title
and section heading reach it through the heading field (``ChunkStore.search``).
"""

from __future__ import annotations

import re

from .chunking import split_sections

_ROW = re.compile(r"^\s*\|(.+)\|\s*$")
_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_MARKUP = re.compile(r"\*\*|`")


def _cells(line: str) -> list[str]:
    m = _ROW.match(line)
    return [_MARKUP.sub("", c).strip() for c in m.group(1).split("|")] if m else []


def table_row_chunks(markdown: str) -> list[tuple[str, str]]:
    """Return (heading, text) for every data row of every table in the document."""
    out: list[tuple[str, str]] = []
    for section in split_sections(markdown):
        lines = section.text.splitlines()
        i = 0
        while i < len(lines) - 1:
            header = _cells(lines[i])
            if header and _SEPARATOR.match(lines[i + 1]):
                j = i + 2
                while j < len(lines) and _ROW.match(lines[j]):
                    cells = _cells(lines[j])
                    if any(cells):
                        pairs = [f"{h}: {c}" for h, c in zip(header, cells) if c]
                        label = cells[0] or (cells[1] if len(cells) > 1 else "")
                        out.append((f"{section.heading} › table row: {label}", "; ".join(pairs)))
                    j += 1
                i = j
            else:
                i += 1
    return out
