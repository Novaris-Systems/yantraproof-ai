"""Append-only, hash-chained audit log (BR-06).

One JSON object per line. Nothing is ever rewritten or deleted: the state of
every work order is derived by replaying the log (``workorders.py``), so the
log is the record, not a copy of it.

Each line carries ``seq`` (1, 2, 3 …), ``prev`` (the previous line's hash) and
``hash`` (SHA-256 of the line's own content without ``hash``). Editing,
deleting, inserting or reordering any line breaks the chain, ``verify()``
reports the first bad line, and the approval gate refuses to write to a log
that does not verify.

Pattern from AeroProof AI's audit log (event replay); the hash chain is new.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _digest(record: dict) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Verification:
    ok: bool
    records: int
    first_bad_line: int | None = None
    reason: str = ""


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def verify(self) -> Verification:
        prev, n = GENESIS, 0
        if not self.path.exists():
            return Verification(True, 0)
        with self.path.open(encoding="utf-8") as fh:
            for line_no, line in enumerate(fh, start=1):
                if not line.strip():
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    return Verification(False, n, line_no, "line is not valid JSON")
                n += 1
                if rec.get("seq") != n:
                    return Verification(False, n - 1, line_no, f"expected seq {n}, found {rec.get('seq')} (line deleted, inserted or reordered)")
                if rec.get("prev") != prev:
                    return Verification(False, n - 1, line_no, "prev hash does not match the line before (chain broken)")
                if rec.get("hash") != _digest(rec):
                    return Verification(False, n - 1, line_no, "content does not match its hash (line edited)")
                prev = rec["hash"]
        return Verification(True, n)

    def append(self, event: str, actor: str, role: str, **data: Any) -> dict:
        check = self.verify()
        if not check.ok:
            raise RuntimeError(
                f"Audit log {self.path} failed verification at line {check.first_bad_line}: {check.reason}. "
                "Refusing to write. Restore the log from backup; never repair it in place."
            )
        records = self.read()
        prev = records[-1]["hash"] if records else GENESIS
        record = {"seq": len(records) + 1, "ts": now_iso(), "event": event, "actor": actor, "role": role, **data,
                  "prev": prev}
        record["hash"] = _digest(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        return record
