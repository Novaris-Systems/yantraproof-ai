from __future__ import annotations

import pytest

from yantraproof.config import REPO_ROOT, Settings
from yantraproof.data import WorkOrder, load_assets
from yantraproof.diagnose import NeedsClarification, detect_asset, diagnose, rank_causes
from yantraproof.ingest import ingest

AT = "2026-12-16T08:30:00+05:30"


@pytest.fixture(scope="module")
def settings(tmp_path_factory: pytest.TempPathFactory) -> Settings:
    s = Settings(
        knowledge_base_dir=REPO_ROOT / "data" / "knowledge_base",
        work_orders_path=REPO_ROOT / "data" / "synthetic" / "work_orders.csv",
        db_path=tmp_path_factory.mktemp("idx") / "index.sqlite",
        captured_work_orders_path=tmp_path_factory.mktemp("cap") / "none.csv",
        embedder="tfidf", llm="none", top_k=5, min_score=0.05, mmr_lambda=0.7, heading_weight=0.3, table_rows=False,
    )
    ingest(s)
    return s


@pytest.mark.parametrize("text,asset", [
    ("Press 2 losing pressure", "HP-02"), ("hydraulic press ram creeping", "HP-02"), ("compressor hot", "AC-01"),
    ("VMC-B2 alarm B-220", "VMC-B2"), ("lathe A1 coolant pump", "CNC-A1"), ("CNC-A2 turret alarm", "CNC-A2"),
])
def test_asset_detection(text: str, asset: str) -> None:
    assert detect_asset(text, load_assets()) == asset


@pytest.mark.parametrize("text,cands", [
    ("VMC tool unclamp alarm", ["VMC-B1", "VMC-B2"]), ("lathe turret will not clamp", ["CNC-A1", "CNC-A2"]),
    ("Press 2 and compressor both down", ["AC-01", "HP-02"]), ("machine making a noise", None),
])
def test_ambiguous_or_missing_asset_is_sent_back_not_guessed(text: str, cands) -> None:
    with pytest.raises(NeedsClarification) as exc:
        detect_asset(text, load_assets())
    if cands:
        assert exc.value.candidates == cands


@pytest.mark.parametrize("text,asset", [
    ("Press 2 losing pressure, oil warm", None), ("CNC-A1 coolant pump humming, no flow", None),
    ("VMC-B1 alarm B-230 ATC arm not at origin", None), ("Compressor tripped on high discharge temperature", None),
    ("tool unclamp alarm", "VMC-B2"),
])
def test_every_plan_isolates_under_the_assets_loto_section_before_hands_on(settings: Settings, text, asset) -> None:
    d = diagnose(text, AT, asset=asset, settings=settings)
    kinds = [s.kind for s in d.steps]
    assert kinds[0] == "make_safe" and "isolate" in kinds
    iso = kinds.index("isolate")
    assert all(i > iso for i, k in enumerate(kinds) if k == "hands_on")
    from yantraproof.retrieve import Retriever

    r = Retriever(settings)
    try:
        heads = [r.store.get_chunk(c).heading for c in d.steps[iso].citations]
    finally:
        r.close()
    assert any(h.startswith("5. Asset Energy Sources") and d.asset in h for h in heads)


def test_demo_fault_diagnosis_content(settings: Settings) -> None:
    d = diagnose("Press 2 losing pressure, oil warm", AT, settings=settings)
    assert d.asset == "HP-02" and d.priority == "P1"
    assert d.causes and all(c.code for c in d.causes)
    assert sum(c.count for c in d.causes) == len(d.similar_work_orders)
    crit = {s.part_no for s in d.spares if s.critical}
    assert crit and all(any("KPC-SOP-005" in f for f in s.flags) for s in d.spares if s.critical)
    assert all(t["tip"].startswith("Tip: ") and t["work_orders"] for t in d.tips)
    assert all("2026-12-13" <= n["date"] <= "2026-12-16" and n["asset"] == "HP-02" for n in d.shift_notes)


def test_vmc_diagnosis_includes_compressor_shift_notes(settings: Settings) -> None:
    d = diagnose("VMC-B2 alarm B-220 tool unclamp not confirmed", AT, settings=settings)
    assert {n["asset"] for n in d.shift_notes} <= {"VMC-B2", "AC-01"}
    assert any(n["asset"] == "AC-01" for n in d.shift_notes)


def test_hindi_report_without_claude_path_asks_for_english(settings: Settings) -> None:
    with pytest.raises(NeedsClarification, match="Claude path"):
        diagnose("प्रेस 2 का प्रेशर गिर रहा है", AT, settings=settings)


def _wo(i: int, code_part: str) -> WorkOrder:
    return WorkOrder(f"W{i}", "2026-01-01", "HP-02", "s", "c", "f", f"{code_part} x1", 1.0, "t")


def test_votes_are_weighted_by_similarity_squared_and_grouped_by_code() -> None:
    from yantraproof.data import CauseCode

    tax = {"A": CauseCode("A", "cause A", "HP"), "B": CauseCode("B", "cause B", "HP")}
    sims = [(_wo(1, "KPC-HV-0270"), 0.9), (_wo(2, "KPC-HV-0270"), 0.9),
            (_wo(3, "KPC-HF-0010"), 0.5), (_wo(4, "KPC-HF-0010"), 0.5), (_wo(5, "KPC-HF-0010"), 0.5)]
    codes = {"W1": "A", "W2": "A", "W3": "B", "W4": "B", "W5": "B"}
    causes = rank_causes(sims, codes, tax)
    # 2 × 0.81 = 1.62 beats 3 × 0.25 = 0.75, although B has more records
    assert [(c.code, c.count) for c in causes] == [("A", 2), ("B", 3)]
    assert causes[0].label == "cause A" and causes[1].share == 0.6
