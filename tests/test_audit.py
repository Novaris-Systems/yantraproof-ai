import json
from pathlib import Path

import pytest

from yantraproof.audit import AuditLog


def _log(tmp_path: Path, n: int = 4) -> AuditLog:
    log = AuditLog(tmp_path / "audit.jsonl")
    for i in range(n):
        log.append("evt", actor="K. Deshmukh", role="maintenance_lead", wo_id="YP-26-0001", i=i)
    return log


def _lines(log: AuditLog) -> list[str]:
    return log.path.read_text(encoding="utf-8").splitlines()


def test_chain_verifies_and_links(tmp_path: Path) -> None:
    log = _log(tmp_path)
    v = log.verify()
    assert v.ok and v.records == 4
    recs = log.read()
    assert [r["seq"] for r in recs] == [1, 2, 3, 4]
    assert all(recs[i]["prev"] == recs[i - 1]["hash"] for i in range(1, 4))


@pytest.mark.parametrize("damage,reason", [
    ("edit", "line edited"),
    ("delete", "line deleted"),
    ("swap", "reordered"),
    ("insert", "chain broken"),
])
def test_any_change_is_detected_and_blocks_writes(tmp_path: Path, damage: str, reason: str) -> None:
    log = _log(tmp_path)
    lines = _lines(log)
    if damage == "edit":
        rec = json.loads(lines[1]); rec["i"] = 99; lines[1] = json.dumps(rec)
    elif damage == "delete":
        del lines[1]
    elif damage == "swap":
        lines[1], lines[2] = lines[2], lines[1]
    else:  # a forged record with a correct-looking seq but no valid link
        forged = json.loads(lines[1]); forged["event"] = "work_order_approved"; lines.insert(1, json.dumps(forged))
    log.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    v = log.verify()
    assert not v.ok and v.first_bad_line == 2
    with pytest.raises(RuntimeError, match="Refusing to write"):
        log.append("evt", actor="x", role="y")


def test_empty_log_verifies(tmp_path: Path) -> None:
    assert AuditLog(tmp_path / "none.jsonl").verify().ok
