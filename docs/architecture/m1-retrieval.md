# M1 — Cited Retrieval over Manuals, SOPs and Past Work Orders

**Status:** built and tested offline (no API keys). **Done-when not met: 7/10** questions return the right source at rank 1–3 (first run 5/10). On questions never used for tuning (held-out set 2), 7/10. Offline keyword retrieval has levelled off here (second round, 16 Dec, below); closing the gap needs meaning-based embeddings (Voyage, owner's key) or an owner decision on the measure. The Anthropic and Voyage paths are wired but not yet run with real keys.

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
query ─► [Hindi? → Claude rewrites to English query] ─► expand ─► embed
          relevance = 0.7 × cos(text) + 0.3 × cos(title + heading) ─► MMR re-rank (λ 0.7)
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
| `store.py` | SQLite; document `kind` and `code`; work-order chunk keys; `kinds` filter; heading field; MMR re-ranking |
| `tables.py` | Optional: every markdown table row as its own chunk (off by default; measured worse, see second round) |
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

## Second round (16 Dec 2026)

The owner had not yet picked an option, so the offline routes were tried first, under stricter rules:

1. A **second held-out set** (G01–G10, four of them answered by tables) was written and committed (`3662ea3`) before any new code existed. Its baseline on the 12 Dec system: 7/10.
2. Two general changes were built: a **heading field** (relevance = 0.7 × text + 0.3 × document title and section heading, a standard title-boost; weight fixed at 0.3 before measuring) and **table-row chunks** (`tables.py`).
3. Four variants were compared on the 20 questions already used (M1 set + held-out set 1), the development set. Rule set beforehand: highest total wins; on a tie, the simpler variant.
4. Held-out set 2 was then run **once**, on the chosen variant.

| Variant | M1 set | Held-out 1 | Development total |
|---|---|---|---|
| 12 Dec system (no change) | 7/10 | 9/10 | 16/20 |
| Heading field | 7/10 | 10/10 | **17/20** |
| Table rows | 6/10 | 8/10 | 14/20 |
| Table rows + heading field | 8/10 | 9/10 | **17/20** |

Tie at 17/20, so the simpler variant was chosen: **heading field on, table rows off**. Table rows on their own made things worse: a five-word row is dominated by whatever context is added to it, and the asset-register rows ("HP-02 · Press 2 · …") then outrank real answers for any Press 2 question. The code stays, switched off, for a later dense-embedding test.

Held-out set 2, run once: **7/10 before, 7/10 after**. Ranking quality improved (hit@1 0.40 → 0.60, MRR 0.558 → 0.658) but the pass count did not. The baseline run is kept in `evals/results/before-heading-table/`.

## Results

| Check | Rank 1–3 | hit@1 | hit@5 | MRR | Right source in `ask` view |
|---|---|---|---|---|---|
| M1 questions, first run (12 Dec) | 5/10 | 0.20 | 0.80 | 0.403 | — |
| M1 questions, 12 Dec fixes | 7/10 | 0.20 | 0.80 | 0.453 | 8/10 |
| **M1 questions, current** | **7/10** | 0.50 | 0.90 | 0.645 | 8/10 |
| Held-out set 1 (used for development since 16 Dec, so no longer unbiased) | 10/10 | 0.60 | 1.00 | 0.767 | 10/10 |
| **Held-out set 2 (never used for tuning)** | **7/10** | 0.60 | 0.80 | 0.658 | 8/10 |
| Out-of-scope probes | 1/2 rejected | | | | |

Full tables: [`m1-retrieval.md`](../../evals/results/m1-retrieval.md), [`m1-heldout.md`](../../evals/results/m1-heldout.md), [`m1-heldout2.md`](../../evals/results/m1-heldout2.md).

## What still fails and why

M1 set:

- **Q03 "How do I release stored energy on Press 2 before opening a hydraulic line?"** It passed at rank 3 before the heading field and now falls out of the top 5. The Press 2 manual sections have "Press 2 … Hydraulic Press" in their titles, so they gain more from the heading field than the LOTO SOP's "5.1 Press 2 (HP-02)" does. This regression was accepted with the variant; M2 attaches the asset's LOTO section to every diagnosis regardless of rank.
- **Q07 "Which oil grade goes in the Press 2 hydraulic tank, and how many litres?"** Rank 4 (was about 46th). The answer sits in tables whose words ("ISO VG 46", "600 L") barely overlap with the question's ("grade", "litres").
- **Q09 "Which spares are critical, and who must approve issuing one?"** Rank 5, behind shorter sections of the same SOP that mention "critical spares" in passing.
- Q01, which failed on 12 Dec because work orders repeated the operator's exact words, now passes at rank 1.

Held-out set 2:

- **G03** (oil cleanliness code; a table) rank 4. **G04** ("padlock … cut it off" vs the SOP's "removing another person's lock") and **G09** ("spilled … dispose" vs "Spills and Disposal", with "lathe" pulling in turning-centre sections) are not in the top 5. Both are wording gaps that keyword matching cannot bridge.
- **N02** (out-of-scope, company revenue) is still not rejected, as in AeroProof.

**Pattern:** keyword retrieval with these fixes finds the right source in the top 3 for roughly 7 in 10 fresh questions, and in what `ask` shows for about 8 in 10. The remaining misses are differences of wording, not of indexing.

## Options to meet the done-when (owner's decision)

1. **Dense embeddings via the Voyage path** (wired; needs the owner's `VOYAGE_API_KEY`). This is the direct fix for wording gaps (G04, G09, Q07). It needs one run with a key and a third held-out set.
2. **Accept the `ask` view as the measure** (8/10 on the M1 set and on held-out set 2), on the grounds that it is what a technician sees. GxProof's M1 put a similar choice to the owner (ranking within source type). Because this changes the measure after the results were seen, it is the owner's call.

Table-aware chunking, listed as an option on 12 Dec, was tried and measured worse (above).

## Known limitations (deliberate for M1)

- Lexical retrieval only by default. The Voyage seam exists and has not been exercised.
- Search is a full NumPy scan with MMR over the top 40 candidates. That is fine at 236 chunks; `ChunkStore.search` is the single place to add an ANN index.
- The heading field and MMR weights (0.3, 0.7) are common defaults, fixed before measuring and not tuned.
- The Anthropic and Voyage paths, including Hindi query rewriting, have not been run with real keys: treat them as wired but not verified.
- Lockout–tagout is required by the system prompt, but `ask` does not force it into the retrieved context (and Q03 shows the Press 2 LOTO section can rank low). The M2 diagnosis attaches the asset's LOTO section structurally.
- Shift logs and the 25 scripted fault scenarios are not in M1.

## Next

- **M2** — workflow: fault report → retrieval → ranked causes with frequencies from similar work orders → ordered checks (LOTO first, always attached) → spares availability from `spares_inventory.csv` → draft work order → maintenance lead approves, edits or rejects → append-only JSONL audit log → repair capture back into `work_orders.csv` and the index.
- **M3** — 25 scripted fault scenarios with known root causes; correct cause in top 3, citation accuracy, gate never bypassed; failures shown.
