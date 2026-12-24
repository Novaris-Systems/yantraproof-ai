"""The committed M1 results must be what the code produces today.

If retrieval changes, these tests fail until ``python -m yantraproof m1-check``
(and the held-out run) are re-run and the new results committed — so the table
in the README can never drift from the code.
"""

from __future__ import annotations

import json

import pytest

from yantraproof.config import REPO_ROOT, Settings
from yantraproof.ingest import ingest
from yantraproof.m1_check import RESULTS_DIR, render_markdown, run

HELDOUT = REPO_ROOT / "evals" / "m1_heldout_questions.json"
HELDOUT2 = REPO_ROOT / "evals" / "m1_heldout2_questions.json"


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    s = Settings(
        knowledge_base_dir=REPO_ROOT / "data" / "knowledge_base",
        work_orders_path=REPO_ROOT / "data" / "synthetic" / "work_orders.csv",
        db_path=tmp_path_factory.mktemp("m1") / "index.sqlite",
        embedder="tfidf", llm="none", top_k=5, min_score=0.05, mmr_lambda=0.7,
        heading_weight=0.3, table_rows=False,
    )
    ingest(s)
    return s


@pytest.mark.parametrize(
    "questions,name", [(None, "m1-retrieval"), (HELDOUT, "m1-heldout"), (HELDOUT2, "m1-heldout2")]
)
def test_committed_results_match_a_fresh_run(settings: Settings, questions, name: str) -> None:
    committed = json.loads((RESULTS_DIR / f"{name}.json").read_text(encoding="utf-8"))
    fresh = run(settings, questions, name=name)
    assert fresh.total == 10
    assert [(q.id, q.passed, q.rank, q.in_ask_view) for q in fresh.questions] == [
        (q["id"], q["passed"], q["rank"], q["in_ask_view"]) for q in committed["questions"]
    ]
    assert fresh.passed == committed["passed"]
    assert fresh.done == committed["done"]


def test_report_states_the_verdict_plainly(settings: Settings) -> None:
    report = run(settings)
    text = render_markdown(report)
    assert ("MET —" in text) or ("NOT MET —" in text)
    assert f"{report.passed}/{report.total}" in text
    for q in report.questions:
        if not q.passed:
            assert f"| {q.id} |" in text and "**FAIL**" in text
