# YantraProof AI — Business Requirements (baseline)

Public prototype by Novaris Systems. Demo scenario: Kaveri Precision Components, a fictional auto-parts machining and press shop in Pune with two CNC lines, a 250-tonne hydraulic press (Press 2) and a plant air compressor.

## Problem

Breakdowns on a bottleneck machine stop the plant, and the knowledge needed to fix them quickly is spread across manuals, SOPs and the memory of a few senior technicians, some of whom are close to retirement. When they leave, the know-how goes with them unless repairs are recorded in a form the next technician can find.

## Requirements

| ID | Requirement | Milestone | Status (16 Dec 2026) |
|---|---|---|---|
| BR-01 | Every statement shown to a technician is traceable to a manual section, SOP clause or past work order that a human can open. | M1 | Met for retrieval and diagnosis citations; accuracy measured in M3 |
| BR-02 | The default configuration runs offline on a laptop with no credentials. | M1 | Met |
| BR-03 | Hindi fault reports are accepted on the optional Claude path; the offline path is English-first and says so. | M1 | Wired, not run with a key; offline sends Hindi back |
| BR-04 | Any proposed hands-on check starts with lockout–tagout under KPC-SOP-001. The system never suggests bypassing a safety device. | M1 (prompt), M2 (enforced) | Met: isolation step attached by construction; invariant checked |
| BR-05 | No work order, spare reservation, setting change or restart instruction without a maintenance lead's approval (KPC-SOP-002 §5–7, KPC-SOP-005 §3–4). | M2 | Met: gate + scenario runs |
| BR-06 | Every proposal and every human decision is recorded in an append-only audit log. | M2 | Met: hash-chained, verified, tamper scenario |
| BR-07 | After a repair, the technician records the actual cause and fix; the record joins the searchable history. | M2 | Met: capture on close, index rebuilt |
| BR-08 | Proposed causes are ranked, cited, and checked against the history of similar faults; spares availability is shown. | M2 | Built; ranking quality is M3 |
| BR-09 | The system is evaluated on scripted fault scenarios with known root causes: correct cause in top 3, citation accuracy, approval gate never bypassed. Failures are published. | M3 | M3 |
| BR-10 | All data is synthetic; the company is fictional; no equipment maker's manual text is copied. | All | Met |

## Milestones and done-when

| M | Deliverable | Done when |
|---|---|---|
| M1 | Retrieval over manuals, SOPs, work orders with cited answers | 10 sample questions return the right source at rank 1–3 |
| M2 | Workflow + approval gate + audit log + repair capture | No work order without approval; scenario runs pass |
| M3 | Evaluation harness over 25 fault scenarios | Results table in repo, failures shown |
| M4 | Website demo: scripted walkthrough page | Live, labelled "public prototype" |

One milestone per pull request; the project owner reviews each before the next starts.
