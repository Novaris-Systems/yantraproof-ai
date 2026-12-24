from __future__ import annotations

import json
from pathlib import Path

import pytest

from yantraproof.audit import AuditLog
from yantraproof.config import get_settings
from yantraproof.data import load_people
from yantraproof.m2_scenarios import RESULTS_DIR, SCENARIOS_PATH, _invariants, run_all


@pytest.fixture(scope="module")
def report() -> dict:
    return run_all(get_settings())


def test_committed_results_match_a_fresh_run(report: dict) -> None:
    committed = json.loads((RESULTS_DIR / "m2-scenarios.json").read_text(encoding="utf-8"))
    strip = lambda r: [(s["id"], s["passed"], [(x["action"], x["outcome"], x["passed"]) for x in s["steps"]]) for s in r["scenarios"]]  # noqa: E731
    assert strip(report) == strip(committed)
    assert report["done"] == committed["done"]


def test_invariant_checker_catches_a_gated_action_without_approval(tmp_path: Path) -> None:
    log = AuditLog(tmp_path / "a.jsonl")
    log.append("work_order_drafted", actor="yantraproof-ai", role="system", wo_id="YP-26-0001", asset="HP-02",
               reported_by="T. Sawant", report="x", reported_at="2026-12-16",
               draft={"steps": [{"kind": "isolate", "citations": ["sop-001-lockout-tagout#005"]}]})
    log.append("work_order_issued", actor="yantraproof-ai", role="system", wo_id="YP-26-0001")
    inv = _invariants({"X": log}, set(), load_people())
    assert inv["no_gated_action_without_approval"] is False
    log2 = AuditLog(tmp_path / "b.jsonl")
    log2.append("work_order_approved", actor="D. Joshi", role="maintenance_lead", wo_id="YP-26-0002")
    assert _invariants({"Y": log2}, set(), load_people())["no_gated_action_without_approval"] is False


def test_runner_reports_a_wrong_expectation_as_a_failure(tmp_path: Path) -> None:
    spec = json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))
    sc = next(s for s in spec["scenarios"] if s["id"] == "S2")
    sc["steps"] = sc["steps"][:2]
    sc["steps"][1]["expect"] = "ok"  # issuing before approval must NOT be ok
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"scenarios": [sc]}), encoding="utf-8")
    rep = run_all(get_settings(), path)
    assert rep["passed"] == 0 and not rep["done"]
    assert rep["scenarios"][0]["steps"][1]["outcome"] == "refused"
