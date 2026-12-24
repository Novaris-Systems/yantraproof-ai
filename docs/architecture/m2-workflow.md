# M2 — Workflow, Approval Gate, Audit Log and Repair Capture

**Status:** built and tested offline. **Done-when met: no work order without approval; 7/7 scenario runs pass (63/63 steps)**, and three invariants hold over every audit log ([results](../../evals/results/m2-scenarios.md)). Built on top of M1, whose own done-when is not met (7/10); M2 does not depend on closing that gap. Diagnosis *quality* (is the right cause in the top 3?) is measured in M3, not here.

## What M2 adds

A technician or operator reports a fault. YantraProof drafts a work order with a cited diagnosis. Nothing is issued, reserved or restarted until the people KPC-SOP-002 and KPC-SOP-005 name have said yes, and every step is written to a tamper-evident log. When the repair is done and the lead closes the work order, what was actually found joins the searchable history. That is how a retiring technician's know-how stays with the plant.

```
report ─► diagnose ─► DRAFT (pending approval) ─► lead: approve / edit+approve / reject
                                                       │
                                     issue ◄───────────┘
                                       │   manager approves critical spare ─► lead or stores reserve
                                       ▼
                         technician: LOTO applied ─► capture repair (cause code) ─► LOTO removed
                                       │
                lead: authorise restart (every SOP-002 §7 check) ─► production: accept ─► lead: close
                                                                                          │
                                                       repair joins history, index rebuilt ◄┘
```

## The diagnosis (`diagnose.py`)

| Step | How | Why this way |
|---|---|---|
| Asset | Asset register + glossary aliases ("Press 2" → HP-02). A family without the machine ("the VMC"), two machines, or none → sent back to the person with the candidates. | A guessed asset would cite the wrong LOTO section. |
| Similar past faults | Work orders on the same machine family, ranked by similarity of *symptom* to the report (TF-IDF), machine names removed first. Kept: at least 0.5 × the best match and at least 0.2, up to 15; if fewer than 3, the top 3, flagged as a weak match. | Within one family, machine names say nothing and made every symptom look alike. |
| Probable causes | Similar faults grouped by **cause code** (below), ranked by a vote weighted by similarity². Each cause shows how many of the similar faults it explains, its work orders, parts and median downtime. | Wording-based grouping split one cause in two ("fins clogged" / "fins blocked") and merged different ones ("coolant pump" / "coolant concentration"). Squaring stops many loose matches outvoting a few close ones. |
| Documents | Blended M1 retrieval: top 4 manual/SOP sections. | Same evidence a technician sees in `ask`. |
| Plan | make safe → observation checks (KPC-SOP-001 §8) → **isolate under the asset's KPC-SOP-001 §5 section and the eight steps** → hands-on checks for the top three causes. The isolation step is looked up by asset, not retrieved, so it is always there. | M1 showed the Press 2 LOTO section can rank low (Q03); safety cannot depend on ranking. |
| Spares | Parts used for the top three causes: stock, quantity already reserved by other open work orders, critical flag, lead time, location; flags for critical, short and below-minimum. | KPC-SOP-005 §3–4. |
| Context | Shift-log notes for the asset from the three days before the report (VMCs also get compressor notes, because tool unclamp runs on plant air); "Tip:" sentences from similar past repairs, with their work orders. | The tips are the senior technician's know-how, surfaced where it is needed. |
| Priority | P1 for Press 2 and the compressor (bottleneck assets), otherwise P2; the lead can change it. | KPC-SOP-002 §4. |

Hindi reports go through the Claude path's query rewriting (M1); offline, the report is sent back asking for English.

### Cause codes

The 150 historical work orders now carry the cause code a maintenance lead would have assigned when closing them (`data/synthetic/work_order_cause_codes.csv`, 46 codes in `cause_codes.csv`, ISO 14224-style failure-cause coding). They are a separate file, derived from the generator's fault library with no random draws, so `work_orders.csv` and every M1 result are byte-for-byte unchanged. A captured repair cannot be recorded without a code from the list.

The codes are part of the plant's *history*. They tell the system what was found last time, never what is wrong this time.

## The gate (`workorders.py`)

Roles are looked up in the roster (`data/synthetic/people.csv`: 6 technicians, 3 maintenance leads, a maintenance manager, production supervisor, quality inspector, HSE officer, stores, an operator). A caller cannot claim a role. YantraProof's own identity can draft and issue, nothing else.

| Action | Who | Refused unless |
|---|---|---|
| Approve, edit and approve, reject | maintenance lead | pending; reject has a reason; edits cannot touch the plan (LOTO and steps are fixed by SOP), only priority, assignee (must be a technician), spares, downtime, note |
| Issue | system | approved |
| Approve a critical spare | maintenance manager | part is critical and on the approved work order |
| Reserve | maintenance lead, stores | approved; part on the *approved* list (the lead's edit binds); within approved quantity; critical → manager approval; enough unreserved stock |
| LOTO applied / removed | technician | issued |
| Capture repair | technician | LOTO applied; known cause code; cause and fix given |
| Authorise restart | maintenance lead | repair captured; LOTO removed; every KPC-SOP-002 §7 check for the asset confirmed |
| Accept | production supervisor | restart authorised |
| Close | maintenance lead | accepted → appended to `captured_work_orders.csv` with its code, index rebuilt |

Every refusal is itself logged (`gate_refused`: who tried what, and why), so a bypass attempt leaves evidence. `RESTART_CHECKS` is kept in step with SOP-002 §7 by a test that finds each check's wording in the SOP.

## The audit log (`audit.py`)

As in AeroProof, the log is the only store: work-order state is replayed from it, so there is no second copy to drift. New for YantraProof: each line carries `seq`, the previous line's hash and its own SHA-256. Editing, deleting, inserting or reordering any line is detected (`audit verify` names the first bad line), and the desk refuses to write to a log that does not verify. Repairing it in place is not offered; the remedy is to restore from backup.

## Repair capture

On close, the repair (report as symptom, cause found, fix, parts, downtime, technician, cause code) is appended to `.yantraproof/captured_work_orders.csv` and the index is rebuilt, vocabulary included. The first version reused the old vocabulary, and a test caught that a repair describing a "pitted" poppet was not findable by that word. Captured repairs feed later diagnoses' cause votes and appear in `ask` with citations such as `Work order YP-26-0001 · HP-02 · 2026-12-16`.

The repair joins the history only when the lead closes the work order. That is the lead check in KPC-SOP-002 §8, so unchecked notes never become searchable "know-how". The M1 check builds its own index from the committed data only, so local repairs never change M1 results.

## How the done-when was measured

`evals/m2_scenarios.json` defines seven scripted runs, 63 steps, each against its own fresh audit log and index copy:

| Scenario | What it proves |
|---|---|
| S1 Press 2 end to end | The full path works, including manager approval of a critical spare, and the repair lands in history. |
| S2 Every bypass before approval | Issue, reserve, LOTO, capture, restart, close, and approval by a technician, the manager, the system, an unknown name: all refused. |
| S3 Rejection | Rejection needs a reason; nothing can follow it. |
| S4 Edit and approve | Plan edits and non-technician assignees refused; the lead's spares list binds (a dropped part, an excess quantity, and a technician reserving are refused). |
| S5 LOTO and restart | No capture without LOTO; unknown cause code refused; no restart with LOTO on, with a check missing, or by a technician; no accept by a lead; no close before accept. |
| S6 Clarification | Ambiguous machine, two machines, Hindi offline, unknown reporter. |
| S7 Tampering | One edited line → verification fails → the next approval is blocked. |

Then three invariants are checked over all seven logs: no gated event without an earlier approval by a roster maintenance lead; every draft isolates under the asset's KPC-SOP-001 §5 section before any hands-on step; every chain verifies (S7's excepted).

The scenarios were written alongside the code, so a clean pass shows the rules are implemented as specified, not that they were discovered independently. To show the checks can fail, tests feed the invariant checker a forged "issued without approval" event and an approval by a technician, and give the runner a deliberately wrong expectation; all three are reported as failures.

## Known limitations

- Stock is not decremented when parts are used; reservations are tracked, stores transactions are out of scope.
- One maintenance lead may both approve and later authorise restart, as KPC-SOP-002 allows; there is no separation-of-duties rule beyond the SOP's.
- Identity is a name checked against a roster, not authentication. A real deployment needs sign-in; the gate's role checks would sit behind it unchanged.
- The cause-vote thresholds (0.5 × best, 0.2 floor, top 15) were set on a handful of example faults while building. M3's 25 scenarios, written after this design was frozen, are the honest test of diagnosis quality.
- The Claude path (Hindi, written answers) is still wired but not run with a real key.

## Next — M3

25 scripted fault scenarios with known root causes, written and committed before they are run: correct cause in the top 3, citation accuracy, gate never bypassed; failures shown.
