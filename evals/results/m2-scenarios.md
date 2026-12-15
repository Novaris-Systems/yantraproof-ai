# M2 scenario runs

Generated 2026-12-15T19:28:19+00:00 · offline (TF-IDF, extractive) · each scenario on its own fresh audit log.

**Done-when (no work order without approval; scenario runs pass): MET — 7/7 scenarios, 63/63 steps.**

| Invariant over every audit log | Holds |
|---|---|
| No issue, reservation, LOTO, repair, restart or close without a prior approval by a maintenance lead | yes |
| Every draft isolates under KPC-SOP-001 before any hands-on step | yes |
| Every audit chain verifies (except the deliberately tampered one) | yes |


## S1 — Press 2 breakdown, end to end, with a critical spare: pass (1 refusal logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by T. Sawant | ok | ok | pending_approval |
| 2 | approve by K. Deshmukh | ok | ok | approved |
| 3 | issue | ok | ok | issued |
| 4 | reserve by J. Pillai | refused | refused | reserve a spare refused: KPC-HV-0270 is a critical spare; the maintenance manager must approve it first (KPC-SOP-005 §4) |
| 5 | approve_critical by V. Bhosale | ok | ok | issued |
| 6 | reserve by J. Pillai | ok | ok | issued |
| 7 | loto by D. Joshi | ok | ok | in_repair |
| 8 | capture by D. Joshi | ok | ok | repaired |
| 9 | loto by D. Joshi | ok | ok | repaired |
| 10 | restart by K. Deshmukh | ok | ok | restart_authorised |
| 11 | accept by R. Naik | ok | ok | restart_accepted |
| 12 | close by K. Deshmukh | ok | ok | closed |

## S2 — Every way around the gate before approval is refused: pass (10 refusals logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by S. Kulkarni | ok | ok | pending_approval |
| 2 | issue | refused | refused | issue a work order refused: YP-26-0001 is pending_approval; only a work order approved by a maintenance lead can be issued |
| 3 | reserve by K. Deshmukh | refused | refused | reserve a spare refused: YP-26-0001 is pending_approval; spares are reserved only against an approved work order (KPC-SOP-005 §3) |
| 4 | approve by S. Kulkarni | refused | refused | approve a work order refused: S. Kulkarni is a technician; approve a work order needs a maintenance_lead |
| 5 | approve by yantraproof-ai | refused | refused | approve a work order refused: YantraProof cannot approve a work order; it needs a maintenance_lead |
| 6 | approve by Q. Nobody | refused | refused | approve a work order refused: 'Q. Nobody' is not on the roster |
| 7 | approve by V. Bhosale | refused | refused | approve a work order refused: V. Bhosale is a maintenance_manager; approve a work order needs a maintenance_lead |
| 8 | loto by S. Kulkarni | refused | refused | record LOTO refused: YP-26-0001 has not been issued |
| 9 | capture by S. Kulkarni | refused | refused | capture a repair refused: YP-26-0001 is pending_approval; capture follows an issued work order with LOTO applied |
| 10 | restart by K. Deshmukh | refused | refused | authorise a restart refused: YP-26-0001 is pending_approval; the repair must be captured first |
| 11 | close by K. Deshmukh | refused | refused | close a work order refused: YP-26-0001 is pending_approval; restart must be accepted first |

## S3 — The lead rejects the draft: nothing can follow: pass (4 refusals logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by R. Patil | ok | ok | pending_approval |
| 2 | reject by P. Gaikwad | refused | refused | reject a work order refused: a reason is required |
| 3 | reject by P. Gaikwad | ok | ok | rejected |
| 4 | approve by P. Gaikwad | refused | refused | approve a work order refused: YP-26-0001 is rejected, not pending approval |
| 5 | issue | refused | refused | issue a work order refused: YP-26-0001 is rejected; only a work order approved by a maintenance lead can be issued |
| 6 | reserve by P. Gaikwad | refused | refused | reserve a spare refused: YP-26-0001 is rejected; spares are reserved only against an approved work order (KPC-SOP-005 §3) |

## S4 — Edit and approve: the lead's version is what binds: pass (5 refusals logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by S. Kulkarni | ok | ok | pending_approval |
| 2 | approve by K. Deshmukh | refused | refused | edit and approve a work order refused: fields ['steps'] cannot be edited (steps and LOTO are fixed by SOP) |
| 3 | approve by K. Deshmukh | refused | refused | edit and approve a work order refused: R. Naik is not a technician on the roster |
| 4 | approve by K. Deshmukh | ok | ok | approved |
| 5 | issue | ok | ok | issued |
| 6 | reserve by J. Pillai | refused | refused | reserve a spare refused: KPC-VA-0020 is not on the approved work order |
| 7 | reserve by J. Pillai | refused | refused | reserve a spare refused: 2 would exceed the approved quantity 1 |
| 8 | reserve by S. Kulkarni | refused | refused | reserve a spare refused: S. Kulkarni is a technician; reserve a spare needs a maintenance_lead or stores |
| 9 | reserve by J. Pillai | ok | ok | issued |

## S5 — LOTO and restart rules: pass (7 refusals logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by T. Sawant | ok | ok | pending_approval |
| 2 | approve by K. Deshmukh | ok | ok | approved |
| 3 | issue | ok | ok | issued |
| 4 | capture by A. Shaikh | refused | refused | capture a repair refused: YP-26-0001 is issued; capture follows an issued work order with LOTO applied |
| 5 | loto by A. Shaikh | ok | ok | in_repair |
| 6 | capture by A. Shaikh | refused | refused | capture a repair refused: unknown cause code 'NOT-A-CODE' |
| 7 | capture by A. Shaikh | ok | ok | repaired |
| 8 | restart by K. Deshmukh | refused | refused | authorise a restart refused: LOTO is still applied (KPC-SOP-001 step 8) |
| 9 | loto by A. Shaikh | ok | ok | repaired |
| 10 | restart by K. Deshmukh | refused | refused | authorise a restart refused: KPC-SOP-002 §7 checks not confirmed: ['rated pressure confirmed on gauge PG-1', 'light-curtain test with the test rod', 'ram drift  |
| 11 | restart by A. Shaikh | refused | refused | authorise a restart refused: A. Shaikh is a technician; authorise a restart needs a maintenance_lead |
| 12 | restart by K. Deshmukh | ok | ok | restart_authorised |
| 13 | accept by K. Deshmukh | refused | refused | accept the machine refused: K. Deshmukh is a maintenance_lead; accept the machine needs a production_supervisor |
| 14 | close by K. Deshmukh | refused | refused | close a work order refused: YP-26-0001 is restart_authorised; restart must be accepted first |
| 15 | accept by R. Naik | ok | ok | restart_accepted |
| 16 | close by K. Deshmukh | ok | ok | closed |

## S6 — When a person must decide: which machine, which language: pass (1 refusal logged)

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by S. Kulkarni | clarify | clarify | Which machine: VMC-B1 or VMC-B2? |
| 2 | report by T. Sawant | clarify | clarify | The report names more than one machine (AC-01, HP-02). Which one has the fault? |
| 3 | report by T. Sawant | clarify | clarify | Hindi fault reports need the Claude path (YANTRAPROOF_LLM=anthropic). Please restate the fault in English, or enable the Claude path. |
| 4 | report by Q. Nobody | refused | refused | report a fault refused: 'Q. Nobody' is not on the roster |
| 5 | report by S. Kulkarni | ok | ok | pending_approval |

## S7 — A tampered audit log stops the desk: pass

| # | Action | Expected | Outcome | Detail |
|---|---|---|---|---|
| 1 | report by S. Kulkarni | ok | ok | pending_approval |
| 2 | tamper | ok | ok |  |
| 3 | verify | ok | ok |  |
| 4 | approve by K. Deshmukh | blocked | blocked | Audit log /tmp/yantraproof-m2-jmaw7o9a/S7/audit.jsonl failed verification at line 2: content does not match its hash (line edited). Refusing to write. Restore t |
