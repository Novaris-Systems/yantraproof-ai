# YantraProof AI

Governed breakdown and maintenance copilot — an independent initiative by Novaris Systems

> **Status: public prototype, not a client delivery.** Built in milestones; each milestone is a reviewed pull request. All data is synthetic (fictional plant "Kaveri Precision Components", Pune). Nothing here is a production system, and nothing here should be used to maintain a real machine.

YantraProof AI turns a technician's fault report into a cited diagnosis path and a draft work order; nothing reaches the shop floor until a maintenance lead approves it. Each completed repair is captured back into the knowledge base, so a retiring technician's know-how stays with the plant. It is the third vertical in the "Proof" series after AeroProof AI and GxProof AI and reuses the AeroProof engine ([NOTICE.md](NOTICE.md)).

| Component | Milestone | State |
|---|---|---|
| Retrieval over manuals, SOPs and past work orders with cited answers | M1 | **Built; done-when not met** — 7/10 questions return the right source at rank 1–3 (first run 5/10; fresh held-out set 7/10). Offline keyword search has levelled off; next step needs an owner decision. See [results](evals/results/m1-retrieval.md) and [design note](docs/architecture/m1-retrieval.md). |
| Workflow + approval gate + append-only audit log + repair capture | M2 | **Built; done-when met** — no work order without approval; 7/7 scenario runs pass (63/63 steps). See [results](evals/results/m2-scenarios.md) and [design note](docs/architecture/m2-workflow.md). |
| Evaluation harness over 25 fault scenarios | M3 | Not started |
| Website demo (scripted walkthrough) | M4 | Not started |

## M1 results (offline: TF-IDF, no API keys)

| Check | Right source at rank 1–3 | hit@1 | MRR | Right source anywhere in what `ask` shows |
|---|---|---|---|---|
| [M1 questions](evals/results/m1-retrieval.md) — first run, before any tuning (12 Dec) | 5/10 | 0.20 | 0.403 | — |
| [M1 questions](evals/results/m1-retrieval.md) — current | **7/10** | 0.50 | 0.645 | 8/10 |
| [Held-out set 1](evals/results/m1-heldout.md) — used for development since 16 Dec | 10/10 | 0.60 | 0.767 | 10/10 |
| [Held-out set 2](evals/results/m1-heldout2.md) — never used for tuning | **7/10** | 0.60 | 0.658 | 8/10 |

Why the remaining questions fail, and what was tried, is in the [design note](docs/architecture/m1-retrieval.md#what-still-fails-and-why): the misses are wording gaps ("padlock" vs "lock") that keyword search cannot bridge. `tests/test_m1_check.py` fails if the committed results stop matching what the code produces.

## Quick start

Requires Python 3.10+. No API keys needed for the default configuration.

```bash
git clone https://github.com/Novaris-Systems/yantraproof-ai.git
cd yantraproof-ai
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m yantraproof ingest              # index manuals, SOPs and 150 work orders → .yantraproof/index.sqlite
python -m yantraproof status
python -m yantraproof ask "Press 2 losing pressure, oil warm"
python -m yantraproof search "compressor high discharge temperature" --kind work_order
python -m yantraproof m1-check            # the M1 done-when check → evals/results/m1-retrieval.md
python -m yantraproof m1-check --questions evals/m1_heldout_questions.json
python -m pytest -q
```

### M2: from fault report to closed work order

```bash
python -m yantraproof report "Press 2 losing pressure, oil warm" --by "T. Sawant"   # draft YP-26-0001, pending approval
python -m yantraproof issue YP-26-0001                                    # REFUSED: not approved
python -m yantraproof approve YP-26-0001 --by "K. Deshmukh" --note "Relief valve first"
python -m yantraproof issue YP-26-0001
python -m yantraproof approve-critical YP-26-0001 --part KPC-HV-0270 --by "V. Bhosale"
python -m yantraproof reserve YP-26-0001 --part KPC-HV-0270 --qty 1 --by "J. Pillai"
python -m yantraproof loto YP-26-0001 --by "D. Joshi" --state applied --locks L-17
python -m yantraproof capture YP-26-0001 --by "D. Joshi" --code HYD-RELIEF --cause "..." --fix "..." --parts "KPC-HV-0270 x1" --downtime 4
python -m yantraproof loto YP-26-0001 --by "D. Joshi" --state removed
python -m yantraproof restart YP-26-0001 --by "K. Deshmukh" --all-checks
python -m yantraproof accept YP-26-0001 --by "R. Naik"
python -m yantraproof close YP-26-0001 --by "K. Deshmukh"                 # repair joins the searchable history
python -m yantraproof audit verify
python -m yantraproof scenarios                                           # the M2 done-when → evals/results/m2-scenarios.md
```

The people are a synthetic roster (`data/synthetic/people.csv`); each command checks the person's role there. Work-order state lives only in the hash-chained audit log `.yantraproof/audit.jsonl`, which is never committed.

`ask` shows the three best manual/SOP passages and, separately, the three best past work orders — labelled as history, not instructions — each with a citation a technician can open (`KPC-MAN-HP02-T › 2. Pressure Loss With Rising Oil Temperature`, `Work order WO-25-0166 · HP-02 · 2025-07-01`).

To answer with Claude instead of returning passages verbatim: `pip install anthropic`, copy `.env.example` to `.env`, set `YANTRAPROOF_LLM=anthropic` and your `ANTHROPIC_API_KEY`. The system prompt restricts answers to retrieved passages, requires `[S<n>]` citations, puts lockout–tagout first for any hands-on check, and treats work orders as history. **Hindi fault reports** use this path only: the report is rewritten as an English search query (the offline index is English-first) and the answer comes back in Hindi. Without the Claude path, a Hindi report gets a clear "needs the Claude path" message rather than a wrong answer. The Claude and Voyage paths are wired but have not yet been run with real keys.

## What is in the repository

```
yantraproof/                application package
  chunking, glossary, embeddings, store, ingest, retrieve, llm, rag   retrieval engine (from AeroProof, adapted)
  data                     loaders for work orders, assets, spares, roster, shift logs, cause codes
  m1_check                 M1 done-when check
  diagnose                 fault report → asset, ranked causes, LOTO-first plan, spares, context (M2)
  workorders               work orders and the approval gate, replayed from the audit log (M2)
  audit                    append-only, hash-chained audit log (M2)
  m2_scenarios             M2 done-when scenario runs and invariants
  cli
data/knowledge_base/       synthetic manual excerpts (5) and SOPs (5), incl. KPC-SOP-001 lockout–tagout
data/synthetic/            work_orders.csv (150), spares_inventory.csv (39 parts), assets.csv (6 assets),
                           people.csv (roster), shift_logs.csv (587 notes), cause_codes.csv (46) + work_order_cause_codes.csv
data/glossary.json         asset codes ↔ shop-floor names, fault phrasings (used for retrieval expansion only)
scripts/generate_synthetic_data.py   seeded generator for the CSVs (reproducible; a test checks it)
evals/                     M1 and held-out questions; results (including the untouched first run)
docs/                      business requirements; one design note per milestone
tests/                     pytest suite, offline
```

Shift logs arrived with M2. The 25 scripted fault scenarios from the brief are M3.

## Responsible-AI boundaries

- Synthetic data only. Kaveri Precision Components, its people, assets, settings, part numbers and work orders are invented. Manual excerpts were written from scratch; no equipment maker's text was copied. Any resemblance to a real company is coincidental.
- Decision support, not authority. No work order, spare reservation or restart is issued without the approvals KPC-SOP-002 and KPC-SOP-005 require. The gate checks roles against the roster, logs every refusal, and is tested against bypass attempts (M2).
- Safety first. Hands-on checks start with lockout–tagout under KPC-SOP-001; the system never suggests bypassing a safety device.
- Evaluation failures are published, not only passes.

## Project ownership

[Novaris Systems](https://novarissystems.in) · Project Owner: Ruba Anwar, Founder & Brand Director

---

Connect. Structure. Transform. Scale.
