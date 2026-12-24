"""Fault report → cited diagnosis (M2, BR-04 and BR-08).

Steps, all offline:

1. **Asset** — from an explicit ``--asset`` or from the report text, using the asset
   register and glossary aliases ("Press 2" → HP-02). If the text names a machine family
   but not the machine ("the VMC"), or two different machines, the report is sent back
   with the candidates instead of guessing.
2. **Similar past faults** — past work orders on the same machine family, ranked by how
   similar their *symptom* is to this report (machine names removed first: within one
   family they carry no information).
3. **Probable causes** — those work orders grouped by the cause code a maintenance lead
   assigned when closing them (``cause_codes.csv``; falls back to the main part replaced,
   or the first clause of "cause found", for an uncoded record). Ranked by a vote weighted
   by similarity² (a few close past faults outweigh several loose ones); every cause shows
   how many of the similar faults it explains and lists their work orders.
4. **Documents** — the most relevant manual sections and SOP clauses (blended retrieval).
5. **Plan** — make safe → observation checks (no LOTO needed, KPC-SOP-001 §8) →
   **isolate under the asset's KPC-SOP-001 §5 section** → hands-on checks per cause. The
   isolation step is attached by construction, whatever retrieval returns.
6. **Spares** — parts used for the leading causes, with stock, reservations already held
   by open work orders, critical flag and lead time (KPC-SOP-005).
7. **Context** — shift-log notes for the asset from the three days before the report
   (and compressor notes for the VMCs, whose tool unclamp runs on plant air), and tips
   that senior technicians wrote into similar past repairs.

Nothing here decides anything. The result becomes a *draft* work order that a
maintenance lead must approve (``workorders.py``).
"""

from __future__ import annotations

import json
import re
import statistics
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, timedelta

import numpy as np

from .config import REPO_ROOT, Settings, get_settings
from .data import (
    Asset,
    CauseCode,
    WorkOrder,
    load_assets,
    load_cause_codes,
    load_shift_logs,
    load_spares,
    load_work_order_cause_codes,
    load_work_orders,
)
from .embeddings import load_embedder
from .glossary import expand
from .ingest import embedder_path
from .llm import is_hindi
from .retrieve import DOCUMENT_KINDS, Retriever

LOTO_DOC = "sop-001-lockout-tagout"
BREAKDOWN_DOC = "sop-002-breakdown-work-orders-restart"
SPARES_DOC = "sop-005-spares-and-stores"
BOTTLENECK_ASSETS = ("HP-02", "AC-01")  # KPC-SOP-002 §4: a stoppage is P1
FAMILIES = {"CNC-A1": "CNC", "CNC-A2": "CNC", "VMC-B1": "VMC", "VMC-B2": "VMC"}
FAMILY_ALIAS_KEYS = {"turning centre": "CNC", "vertical machining centre": "VMC"}
RELATED_ASSETS = {"VMC-B1": ("AC-01",), "VMC-B2": ("AC-01",)}  # tool unclamp needs plant air
MIN_SIMILAR, MAX_SIMILAR, RELATIVE_FLOOR, ABSOLUTE_FLOOR = 3, 15, 0.5, 0.2
SHIFT_WINDOW_DAYS = 3


class NeedsClarification(Exception):
    """The report cannot be diagnosed without more information (e.g. which machine)."""

    def __init__(self, message: str, candidates: list[str] | None = None) -> None:
        super().__init__(message)
        self.candidates = candidates or []


@dataclass
class Cause:
    rank: int
    code: str
    label: str
    count: int
    share: float
    work_orders: list[str]
    parts: list[str]
    median_downtime_h: float


@dataclass
class Step:
    order: int
    kind: str  # make_safe | observe | isolate | hands_on
    text: str
    citations: list[str] = field(default_factory=list)


@dataclass
class SpareLine:
    part_no: str
    description: str
    qty: float
    unit: str
    on_hand: float
    reserved_elsewhere: float
    available: float
    critical: bool
    lead_time_days: int
    location: str
    flags: list[str] = field(default_factory=list)


@dataclass
class Diagnosis:
    asset: str
    asset_name: str
    report: str
    reported_at: str
    retrieval_query: str
    priority: str
    priority_basis: list[str]
    causes: list[Cause]
    similar_work_orders: list[dict]
    weak_history_match: bool
    documents: list[dict]
    steps: list[Step]
    spares: list[SpareLine]
    estimated_downtime_h: float | None
    shift_notes: list[dict]
    tips: list[dict]
    spares_basis: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)


# --------------------------------------------------------------------------- asset

def _asset_aliases(assets: dict[str, Asset]) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    glossary = json.loads((REPO_ROOT / "data" / "glossary.json").read_text(encoding="utf-8"))
    by_asset = {a: {a, assets[a].floor_name, *glossary.get(a, [])} for a in assets}
    by_family: dict[str, set[str]] = defaultdict(set)
    for key, fam in FAMILY_ALIAS_KEYS.items():
        by_family[fam] |= {key, *glossary.get(key, [])}
    return by_asset, by_family


def _mentions(text: str, alias: str) -> bool:
    return re.search(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", text, re.IGNORECASE) is not None


def detect_asset(text: str, assets: dict[str, Asset], explicit: str | None = None) -> str:
    if explicit:
        if explicit not in assets:
            raise NeedsClarification(f"Unknown asset '{explicit}'.", sorted(assets))
        return explicit
    by_asset, by_family = _asset_aliases(assets)
    named = sorted(a for a, aliases in by_asset.items() if any(_mentions(text, x) for x in aliases))
    if len(named) == 1:
        return named[0]
    if len(named) > 1:
        raise NeedsClarification(f"The report names more than one machine ({', '.join(named)}). Which one has the fault?", named)
    families = [f for f, aliases in by_family.items() if any(_mentions(text, x) for x in aliases)]
    if families:
        cands = sorted(a for a, f in FAMILIES.items() if f in families)
        raise NeedsClarification(f"Which machine: {' or '.join(cands)}?", cands)
    raise NeedsClarification("Which machine has the fault? Name the asset (e.g. HP-02, CNC-A1, VMC-B2, AC-01).", sorted(assets))


# --------------------------------------------------------------------------- causes

def _first_clause(text: str) -> str:
    return re.split(r":\s|;\s|\.\s|\.$", text.strip(), maxsplit=1)[0].strip()


def cause_key(wo: WorkOrder, codes: dict[str, str], taxonomy: dict[str, CauseCode]) -> tuple[str, str]:
    """(group key, label) for what was found on a work order: its cause code when it has one;
    otherwise the main part replaced, or the first clause of "cause found"."""
    code = codes.get(wo.id, "")
    if code in taxonomy:
        return code, taxonomy[code].description
    parts = [p for p, _ in wo.parts() if not p.startswith("KPC-OIL-")]
    clause = _first_clause(wo.cause_found)
    return (parts[0] if parts else clause.lower()), clause


def rank_causes(similar: list[tuple[WorkOrder, float]], codes: dict[str, str], taxonomy: dict[str, CauseCode]) -> list[Cause]:
    groups: dict[str, list[tuple[WorkOrder, float, str]]] = defaultdict(list)
    for wo, sim in similar:
        key, label = cause_key(wo, codes, taxonomy)
        groups[key].append((wo, sim, label))
    total = sum(len(g) for g in groups.values()) or 1
    # Weighted vote: each similar past fault votes for the cause found, with weight similarity²,
    # so a few near-identical faults outweigh several loosely related ones. Ties: count, then key.
    ordered = sorted(groups.items(), key=lambda kv: (-round(sum(s * s for _, s, _ in kv[1]), 6), -len(kv[1]), kv[0]))
    causes = []
    for rank, (key, members) in enumerate(ordered, start=1):
        members.sort(key=lambda m: -m[1])
        causes.append(Cause(
            rank=rank,
            code=key if key in taxonomy else "",
            label=min((m[2] for m in members), key=len),
            count=len(members),
            share=round(len(members) / total, 2),
            work_orders=[wo.id for wo, _, _ in members],
            parts=sorted({p for wo, _, _ in members for p, _ in wo.parts()}),
            median_downtime_h=float(statistics.median(wo.downtime_hours for wo, _, _ in members)),
        ))
    return causes


# --------------------------------------------------------------------------- main

def _all_work_orders(settings: Settings) -> list[WorkOrder]:
    wos = load_work_orders(settings.work_orders_path)
    if settings.captured_work_orders_path.exists():
        wos += load_work_orders(settings.captured_work_orders_path)
    return wos


def _strip_names(text: str, names: set[str]) -> str:
    for name in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?<![A-Za-z0-9]){re.escape(name)}(?![A-Za-z0-9])", " ", text, flags=re.IGNORECASE)
    return text


def _similar(report_query: str, asset: str, wos: list[WorkOrder], settings: Settings,
             assets: dict[str, Asset]) -> tuple[list[tuple[WorkOrder, float]], bool]:
    family = FAMILIES.get(asset)
    pool = [w for w in wos if w.asset == asset or (family and FAMILIES.get(w.asset) == family)]
    if not pool:
        return [], True
    # Every work order in the pool is on this machine family already, so machine names carry no
    # information; left in, their glossary aliases make every symptom look alike.
    by_asset, by_family = _asset_aliases(assets)
    names = set().union(*(by_asset[a] for a in {w.asset for w in pool} | {asset}))
    if family:
        names |= by_family.get(family, set())
    embedder = load_embedder(settings.embedder, embedder_path(settings))
    q = embedder.embed([expand(_strip_names(report_query, names))])[0]
    m = embedder.embed([expand(_strip_names(w.symptom, names)) for w in pool])
    sims = m @ q
    order = np.argsort(-sims, kind="stable")
    top = float(sims[order[0]])
    floor = max(ABSOLUTE_FLOOR, RELATIVE_FLOOR * top)
    keep = [(pool[i], float(sims[i])) for i in order if float(sims[i]) >= floor][:MAX_SIMILAR]
    weak = len(keep) < MIN_SIMILAR
    if weak:
        keep = [(pool[i], float(sims[i])) for i in order[:MIN_SIMILAR]]
    return keep, weak


def _cite(chunk) -> dict:
    return {"chunk_id": chunk.chunk_id, "citation": chunk.citation}


def diagnose(
    report: str,
    reported_at: str,
    asset: str | None = None,
    settings: Settings | None = None,
    reserved: dict[str, float] | None = None,
    llm=None,
) -> Diagnosis:
    """Build a cited diagnosis. ``reserved`` = quantities already reserved by open work orders."""
    settings = settings or get_settings()
    reserved = reserved or {}
    assets = load_assets(settings.work_orders_path.parent / "assets.csv")
    spares = load_spares(settings.work_orders_path.parent / "spares_inventory.csv")

    query = report
    if is_hindi(report):
        rewritten = llm.to_retrieval_query(report) if llm is not None else None
        if not rewritten:
            raise NeedsClarification(
                "Hindi fault reports need the Claude path (YANTRAPROOF_LLM=anthropic). "
                "Please restate the fault in English, or enable the Claude path."
            )
        query = rewritten
    asset_id = detect_asset(query, assets, asset)
    a = assets[asset_id]

    # history
    similar, weak = _similar(query, asset_id, _all_work_orders(settings), settings, assets)
    syn = settings.work_orders_path.parent
    codes = load_work_order_cause_codes(syn / "work_order_cause_codes.csv", settings.captured_work_orders_path)
    causes = rank_causes(similar, codes, load_cause_codes(syn / "cause_codes.csv"))

    # documents and fixed SOP anchors
    retriever = Retriever(settings)
    try:
        doc_hits = retriever.search(f"{a.floor_name} {asset_id} {query}", top_k=4, kinds=DOCUMENT_KINDS)
        store = retriever.store
        loto_asset = [c for c in store.find_chunks(LOTO_DOC, asset_id)]
        loto_no_lock = store.find_chunks(LOTO_DOC, "8. Checks That Do Not Need LOTO")
        loto_steps = store.find_chunks(LOTO_DOC, "4. The Eight Steps")
        make_safe = store.find_chunks(BREAKDOWN_DOC, "5. Work Order Approval")
        priority_ref = store.find_chunks(BREAKDOWN_DOC, "4. Priority Classes")
        critical_ref = store.find_chunks(SPARES_DOC, "4. Critical Spares")
    finally:
        retriever.close()
    if not loto_asset:
        raise RuntimeError(f"No KPC-SOP-001 isolation section found for {asset_id}; refusing to draft a plan without one.")

    documents = [{**_cite(h.chunk), "kind": h.chunk.kind, "score": round(h.score, 3)} for h in doc_hits]
    doc_ids = [d["chunk_id"] for d in documents]
    observe_refs = [d["chunk_id"] for d in documents if d["kind"] == "manual"][:2] or doc_ids[:1]

    steps: list[Step] = []

    def add(kind: str, text: str, cites: list[str]) -> None:
        steps.append(Step(len(steps) + 1, kind, text, cites))

    add("make_safe", "If the fault is a safety risk, stop the machine with its normal controls and keep people clear. "
        "This make-safe action may be taken before approval and is recorded on the work order afterwards.",
        [c.chunk_id for c in make_safe])
    add("observe", "Observation checks from outside the guards (gauges, HMI, sound, infrared temperature); no LOTO needed "
        "as long as no guard is opened. Use the checks in the cited sections.",
        [c.chunk_id for c in loto_no_lock] + observe_refs)
    add("isolate", f"Before ANY hands-on check: isolate {asset_id} under KPC-SOP-001 — follow the eight steps, lock and tag "
        f"every isolation point for {a.floor_name}, release stored energy, verify zero energy.",
        [c.chunk_id for c in loto_asset] + [c.chunk_id for c in loto_steps])
    for c in causes[:3]:
        add("hands_on", f"Check for: {c.label} — found in {c.count} of {len(similar)} similar past faults "
            f"({', '.join(c.work_orders[:3])}).", [f"work-order:{w}" for w in c.work_orders[:3]] + observe_refs[:1])

    # spares for the leading causes
    lines: dict[str, SpareLine] = {}
    for c in causes[:3]:
        for wo_id in c.work_orders:
            wo = next(w for w, _ in similar if w.id == wo_id)
            for part, qty in wo.parts():
                sp = spares.get(part)
                if sp is None:
                    continue
                held = reserved.get(part, 0.0)
                line = lines.get(part)
                if line is None or qty > line.qty:
                    flags = []
                    avail = sp.on_hand - held
                    if sp.critical:
                        flags.append("critical spare: issue needs maintenance manager approval (KPC-SOP-005 §4)")
                    if avail < qty:
                        flags.append(f"not enough in stock: {avail:g} {sp.unit} available, lead time {sp.lead_time_days} days")
                    elif avail - qty < sp.min_stock:
                        flags.append(f"issue takes stock below minimum ({sp.min_stock:g} {sp.unit})")
                    lines[part] = SpareLine(part, sp.description, qty, sp.unit, sp.on_hand, held, avail, sp.critical,
                                            sp.lead_time_days, sp.location, flags)
    spare_lines = sorted(lines.values(), key=lambda s: (not s.critical, s.part_no))

    # context
    day = date.fromisoformat(reported_at[:10])
    related = {asset_id, *RELATED_ASSETS.get(asset_id, ())}
    notes = [
        asdict(n) for n in load_shift_logs(settings.work_orders_path.parent / "shift_logs.csv")
        if n.asset in related and day - timedelta(days=SHIFT_WINDOW_DAYS) <= date.fromisoformat(n.date) <= day
    ]
    tips: dict[str, list[str]] = defaultdict(list)
    for wo, _ in similar:
        m = re.search(r"Tip: .*$", wo.fix)
        if m:
            tips[m.group(0).strip()].append(wo.id)

    priority = "P1" if asset_id in BOTTLENECK_ASSETS else "P2"
    return Diagnosis(
        asset=asset_id,
        asset_name=f"{a.floor_name} — {a.description}",
        report=report,
        reported_at=reported_at,
        retrieval_query=query,
        priority=priority,
        priority_basis=[c.chunk_id for c in priority_ref],
        causes=causes,
        similar_work_orders=[{"id": w.id, "date": w.date, "asset": w.asset, "symptom": w.symptom,
                              "similarity": round(s, 3)} for w, s in similar],
        weak_history_match=weak,
        documents=documents,
        steps=steps,
        spares=spare_lines,
        estimated_downtime_h=causes[0].median_downtime_h if causes else None,
        shift_notes=notes,
        tips=[{"tip": t, "work_orders": ids} for t, ids in tips.items()],
        spares_basis=[c.chunk_id for c in critical_ref],
    )
