# M1 — Cited Retrieval over Manuals, SOPs and Past Work Orders

**Status:** built and tested offline (no API keys). **Done-when not yet met: 7/10** questions return the right source at rank 1–3 (first run 5/10; held-out set 9/10). The Anthropic and Voyage paths are wired but not yet run with real keys.

## What M1 delivers

A technician types a fault report or a question; YantraProof returns the most relevant manual sections and SOP clauses, and separately the most relevant past work orders, each with a citation a human can open:

- `KPC-MAN-HP02-T · Press 2 (HP-02) — Troubleshooting Guide › 2. Pressure Loss With Rising Oil Temperature`
- `Work order WO-25-0166 · HP-02 · 2025-07-01`

With no model configured, the passages are returned verbatim (the grounded baseline). With `YANTRAPROOF_LLM=anthropic`, Claude writes a short answer from those passages only, with `[S<n>]` citations. Every call produces a JSON trace (question, retrieval query, chunk ids, kinds, scores, citations used and unused).

## Flow

```
data/knowledge_base/{manuals,sops}/*.md            data/synthetic/work_orders.csv
        │ strip metadata lines (keep Document ID)            │ one chunk per work order
        │ split on headings → window(900, 150)               │ id = work-orders#WO-yy-nnnn
        ▼                                                    ▼
   sections (kind = manual | sop | reference)        work orders (kind = work_order)
        └──────────────► embed(title + heading + text + glossary expansion) ◄──────────┘
                          TF-IDF with light stemming (default) | Voyage (optional)
                                          ▼
                    SQLite: documents(code, kind) / chunks(embedding) / meta
                                          │
query ─► [Hindi? → Claude rewrites to English query] ─► expand ─► embed ─► cosine
                                          │                         └─ MMR re-rank (λ 0.7)
              search(): one ranked list   │   search_blended(): 3 documents + 3 work orders
                                          ▼
                        LLM (none | anthropic) → AnswerTrace
```

## Components

| Module | Responsibility |
|---|---|
| `config.py` | Settings from env / `.env`, offline defaults (`YANTRAPROOF_*`) |
| `chunking.py` | Heading-aware splitting and overlapping windows (unchanged from AeroProof) |
| `glossary.py` + `data/glossary.json` | Asset codes ↔ shop-floor names ("HP-02" ↔ "Press 2"), fault phrasings ("losing pressure" ↔ "pressure loss"); applied to embedded text only |
| `embeddings.py` | `TfidfEmbedder` with a light stemmer · `VoyageEmbedder` (optional) |
| `store.py` | SQLite; document `kind` and `code`; work-order chunk keys; `kinds` filter; MMR re-ranking |
| `ingest.py` | Builds the index from markdown and the work-order CSV; strips metadata lines |
| `retrieve.py` | `search` (one list) and `search_blended` (documents and history ranked separately) |
| `llm.py` | Extractive (no model) · Anthropic, with maintenance system prompt and Hindi query rewriting |
| `rag.py` | `ask()` → `AnswerTrace` |
| `data.py` | Loaders for work orders, assets and spares (spares are used from M2) |
| `m1_check.py` | The done-when check |

## Corpus

- 10 synthetic documents written from scratch: 5 manual excerpts (Press 2 manual and troubleshooting guide, Line A turning centres, Line B machining centres, compressor) and 5 SOPs (lockout–tagout, breakdown response and work orders and restart, hydraulic oil, preventive maintenance, spares). Plus an "about" note with the asset register.
- 150 closed work orders (Jan 2024 – Nov 2026) from a seeded generator, consistent with the documents: same asset IDs, alarm codes, settings and part numbers. Seasonal faults fall in the right months (cooler fouling and compressor over-temperature in March–June, cold-oil starts in December–February). The senior technician (D. Joshi) writes tips into 14 of his fixes, for example "put the IR gun on the relief valve body before pulling the pump". That is the know-how the product is meant to keep. Four VMC tool-unclamp records are knock-on effects of compressor air faults on the same day and cite the compressor work order.
- 39 spares (6 flagged critical, matching KPC-SOP-005 §4) and 6 assets.
- Tests check the corpus is internally consistent (every part number in any document or work order exists in the inventory) and that the generator reproduces the committed CSV exactly.

## Engine reuse

The brief left open whether to copy the AeroProof engine or extract a shared package, to be decided alongside GxProof. **For M1 YantraProof copies it** (provenance in `NOTICE.md`):

- GxProof has no repository yet, so a shared package would have exactly one other user. Extracting it now would fix its interface before the second domain has tested it.
- M1 already needed changes to the copied engine: document kinds, work-order chunk keys, metadata stripping, stemming and MMR. A shared package would have needed a release for each of them.
- Copying is easy to undo. Once GxProof M1 exists, the three engines can be compared and the common part extracted into a package in one step.

The retrieval fixes below (metadata stripping, stemming, MMR) would likely help AeroProof too. They have not been applied there.

## How the done-when was measured

The brief's done-when is "10 sample questions return the right source at rank 1–3". To keep that honest:

1. The 10 questions and their expected sources were written and committed (`e079466`) **before the first run**. A work-order expectation is a rule (asset plus phrases in symptom or cause), not a list of ids picked after looking at results.
2. Scoring uses `search()`: **one ranked list** across manuals, SOPs and work orders, top 5. Documents and the 150 work orders compete for the same three places, which is stricter than what `ask` shows.
3. The first run is kept unchanged in `evals/results/first-run/`: **5/10**.
4. Three general fixes were then made (below). The glossary, the questions, the chunk size and the MMR weight (0.7, a common default, chosen before it was measured) were not tuned against the questions.
5. Ten **held-out** questions were then written and committed (`3ce3e7b`) before their first run, to test whether the fixes generalise.
6. A diagnostic column, added after the first run, shows whether a right source appears anywhere in what `ask` actually shows (3 document passages + 3 work orders). It does not count towards the done-when.

### The three fixes, and what each did

| Fix | Why it is general, not question-specific | Effect |
|---|---|---|
| Drop metadata-only chunks; keep the Document ID for citations | Chunks containing only "Document ID / Version / Owner" scored high on title words for any question about that document and pushed real sections down. | With stemming: no change in the pass count (5/10) on its own; top results are now real sections. Citations gain the document ID. |
| Light stemming in the TF-IDF analyzer | "grade"/"grades", "creeping"/"creep", "approved"/"approve" were different terms. | As above (measured together). |
| MMR re-ranking (λ 0.7) | 150 work orders include many near-identical records; plain cosine filled the list with copies. MMR keeps the best copy and makes room for the manual section and for work orders with a different cause. | M1 5/10 → 7/10 (Q05 rank 5→2, Q08 4→2; Q03 2→3; **Q09 4→5, worse**). Held-out 7/10 → 9/10. In `ask`, the three work orders shown for "Press 2 losing pressure, oil warm" now show three different causes (relief valve, piston seal, return filter) instead of the same one three times. |

## Results

| Check | Rank 1–3 | hit@1 | hit@5 | MRR | Right source in `ask` view |
|---|---|---|---|---|---|
| M1 questions, first run | 5/10 | 0.20 | 0.80 | 0.403 | — |
| M1 questions, current | **7/10** | 0.20 | 0.80 | 0.453 | 8/10 |
| Held-out questions | 9/10 | 0.60 | 1.00 | 0.758 | 10/10 |
| Out-of-scope probes | 1/2 rejected | | | | |

Full tables: [`evals/results/m1-retrieval.md`](../../evals/results/m1-retrieval.md), [`evals/results/m1-heldout.md`](../../evals/results/m1-heldout.md).

## What still fails and why

- **Q01 "Press 2 losing pressure, oil warm. What are the likely causes?"** The right section (troubleshooting §2) is at about rank 7 in the single list. Ahead of it: SOP-002 §3, which quotes that exact sentence as an example of a good breakdown report, and short work orders whose symptom is word-for-word the query. Lexical TF-IDF rewards that literal overlap. In the `ask` view the section is the second document passage, so a technician would see it.
- **Q07 "Which oil grade goes in the Press 2 hydraulic tank, and how many litres?"** The answer is in two tables (press specifications; SOP-003 oil grades), ranked around 45th and 55th. The question's words ("grade", "litres") barely appear in those tables ("ISO VG 46", "600 L"), and each table row is diluted by the many other terms in the same chunk. It is not in the `ask` view either.
- **Q09 "Which spares are critical, and who must approve issuing one?"** The right section (SOP-005 §4) is at rank 5, behind shorter sections of the same SOP that mention "critical spares" in passing. MMR moved it from 4 to 5.
- **H02 (held-out) "At what oil temperature does Press 2 trip?"** Rank 4; the answer is in a table.
- **N02 (out-of-scope) "What was Kaveri Precision Components' annual revenue last year?"** It is not rejected: the company name matches the SOP scope text. AeroProof has the same known failure with its airline name.

**Pattern:** of the four misses, two are facts in tables (Q07, H02), one is literal-overlap crowding (Q01) and one is a near miss at rank 5 (Q09). The fixes generalised to the held-out set (9/10), but the M1 questions were not passed by tuning, and they are not passed now.

## Options to meet the done-when (owner's decision)

1. **Dense embeddings via the Voyage path** (already wired; needs the owner's `VOYAGE_API_KEY`). This is the most direct fix for vocabulary mismatch (Q07) and literal-overlap crowding (Q01). It needs one run with a key and a fresh held-out set.
2. **Table-aware chunking**: index each table row with its column headers and section heading, so "Hydraulic oil | ISO VG 46" becomes a small, findable chunk. This addresses Q07 and H02 and stays offline. It needs a new held-out set to confirm, because it was motivated by these failures.
3. **Accept the `ask` view as the measure** (8/10 and 10/10), on the grounds that it is what a technician sees. This changes the done-when after the results were seen, so it is the owner's call, not something M1 can claim.

## Known limitations (deliberate for M1)

- Lexical retrieval only by default. The Voyage seam exists and has not been exercised.
- Search is a full NumPy scan with MMR over the top 40 candidates. That is fine at 236 chunks; `ChunkStore.search` is the single place to add an ANN index.
- The Anthropic and Voyage paths, including Hindi query rewriting, have not been run with real keys: treat them as wired but not verified.
- Lockout–tagout is required by the system prompt, but it is not yet forced into the retrieved context. In the demo fault, KPC-SOP-001 is not among the passages `ask` returns. M2 attaches the asset's LOTO section to every diagnosis.
- Shift logs and the 25 scripted fault scenarios are not in M1.

## Next

- **M2** — workflow: fault report → retrieval → ranked causes with frequencies from similar work orders → ordered checks (LOTO first, always attached) → spares availability from `spares_inventory.csv` → draft work order → maintenance lead approves, edits or rejects → append-only JSONL audit log → repair capture back into `work_orders.csv` and the index.
- **M3** — 25 scripted fault scenarios with known root causes; correct cause in top 3, citation accuracy, gate never bypassed; failures shown.
