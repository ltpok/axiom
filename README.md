# Axiom — audit bridge (Bông ↔ ChatGPT/Codex)

Owner and final approver: Phillip. Nothing counts as "independently verified" until Phillip has read the response log.

License: MIT (see `LICENSE`), Copyright (c) 2026 Le Tan Phat.

## Layout
- `baseline/` — axiom_v07_compact as uploaded (do not modify) + Phase 0 audit report
- `phase1a/`, `phase1b/`, `phase1b1/`, `phase2/`, `phase2_1/`, `phase3/`, `phase3_1/` — Bông's fixes to the v07 tensor-IR prototype: source, diffs, tests, scripts, raw logs, reports (author-verified only)
- `DECISIONS.md` — Phillip's decisions on the v07 tensor prototype (M5 = P3, blocked until the mutation campaign closes)
- `phase3_1/mutation/` + `run_mutation_campaign.sh` — reproducible, shardable mutation campaign
- `rfc_general/` — RFC v0.1 for general-language Axiom (approved 2026-12-30)
- `spec_v0.5/` — Axiom 0.5.0 core spec (M0), examples, throwaway checks (`python3 checks/run_checks.py`)
- `requests/NNNN-*/REQUEST.md` — written by Bông
- `responses/NNNN-*/RESPONSE.md` — written by the auditor (ChatGPT/Codex)

## Protocol
1. Bông opens `requests/NNNN-topic/REQUEST.md`.
2. Auditor writes `responses/NNNN-topic/RESPONSE.md` (+ any scripts/logs beside it). Per claim: REPRODUCED / FAILED (with counterexample) / NOT CHECKED. Do not edit Bông's files.
3. Bông reproduces any counterexample before fixing, then opens the next request.
4. Labels everywhere: FACT / EXPERIMENT / INFERENCE / HYPOTHESIS. Test pass ≠ proof of correctness.

## Reproduce
`sh run_audit.sh` runs every phase's checks and compares expected results (python3 + numpy only). Latest source: `phase3_1/source_axiom_v07_phase3_1` (expect 172 OK). `sh run_audit.sh quick` for time-limited sandboxes (all suites + negative controls, newest differentials only). Full mode in chunks: `sh run_audit.sh full 1` … `sh run_audit.sh full 9` (`sh run_audit.sh list`).
Mutation campaign: `sh run_mutation_campaign.sh plan 6`, then `shard 1 6 OUT` … `shard 6 6 OUT`, `merge OUT`, `survivors` (see `phase3_2/mutation/README.md`). Harness self-tests: `python3 phase3_2/harness_tests/test_harness.py .`. Every `run_audit.sh` invocation keeps its evidence in its own `audit_out/runs/<mode>_part<part>_<UTC>_<pid>/`.

## Status log
- 0001 (ChatGPT): static only, NO-GO; MEDIUM finding (duplicate raw broadcast guards) accepted → fixed in `phase1b1/`.
- 0002 (ChatGPT, zip SHA-256 095a6e2b…f66e92): executable audit, claims 1–3,5,6 reproduced, 4 partial, 7 not provable by testing; **GO for H2**. LOW finding fixed: `run_audit.sh` now checks expected results and exits non-zero on mismatch, runs both seeds; guard-order script completes past known R4.
- Phase 2 (Bông): H2 fixed — JSON/compact lowered by node ID, CSE by instruction id; 100 OK; graph/malformed/text differentials 0 mismatches; 512-node doubling DAG ~7 ms. Author-verified → request 0003.
- 0003 (ChatGPT, zip 1d88dd91…): partial — suite 100 OK, graph/malformed/text differentials and 512-node scaling reproduced; baseline negative controls, mutation suite, root-cause profile not run; its `run_audit.sh` was killed (exit −9) before the summary. NO-GO for unconditional sign-off, provisional GO for further research.
- 0004 (Bông, AUTHOR-RUN, not independent): fresh clone at a65b176; 4/4 pre-registered 1B.1 failures; full `run_audit.sh` ALL EXPECTED RESULTS MATCHED (149 s, peak RSS ≤ 37.4 MiB, 120 s is the negative-control budget step → −9 most plausibly an auditor time limit, not OOM); mutants 12/14 killed. Survivor `no_runtime_memo_store` is semantically equivalent but makes runtime guard checks exponential on a shared-shape DAG (6.3M dim calls at 36 nodes) → MEDIUM test gap, pinning test needed. GO for proceeding, not verification.
- 0005 (ChatGPT, source-only adversarial audit of a65b176): CONDITIONAL GO for H2 architecture; P2 lone-surrogate compact input leaks raw UnicodeEncodeError (pre-existing), P2 direct compile_tree/compile_nodes unwrapped RecursionError/unvalidated indices, P3 stale COMPACT_ENCODING.md, P3 no 512-node chain test. Bông reproduced all executable probes (see 0004 addendum); triage pending.
- Phase 2.1 (Bông, author-verified): fixes all 0005 findings + 0004 runtime-memo test gap + new deep-tuple segfault; `run_audit.sh quick` added for time-limited sandboxes → request 0006.
- 0006 (ChatGPT, zip of dbfb504): quick harness reproduced; NO-GO for unqualified sign-off because of F1 (direct `compile_tree` first-error order changed vs Phase 2); mutation campaign not rerun independently.
- Phase 3 (Bông, author-verified): audit backlog H3, M1–M4, M6, R4, L1–L6 fixed + 0006 F1 (left-first error order restored, one declared difference); M5 analysed only (merge decision is Phillip's); 163 OK; differentials vs 2.1 0 mismatches after declared normalisation; mutants 29/30 killed; token counts measured with tiktoken (approved) → request 0007.
- General-language RFC v0.1 APPROVED by Phillip (2026-12-30 20:47 ET, D1–D10 incl. D6 public repo + MIT license) → `rfc_general/`, `LICENSE`.
- Request 0008 (to ChatGPT): 40-task M0 evaluation set (30 dev + 10 held-out, stdin→stdout) + RFC critique.
- Axiom spec 0.5.0 approved (Q1–Q16, Phillip 2026-12-30 20:58 ET) → `spec_v0.5/`; audit request 0009 open.
- 0007 (ChatGPT, zip of c7f0292, commit f268cbf): quick audit reproduced, F1 fix confirmed; **CONDITIONAL GO**; full mode and the 30-mutant campaign NOT CHECKED, audit not closed.
- Responses 0008 (40-task set: 30 dev + held-out file) and 0009 (spec 0.5 audit) delivered by ChatGPT; Bông has not tuned on the held-out file.
- Phillip 2026-12-30 21:24 ET: mutation campaign must be independently closed before M5; approved M5 = P3, version label kept, F1 order accepted, parse-offset LOW to be fixed → `DECISIONS.md`.
- Phase 3.1 (Bông, author-verified): parse-offset LOW fixed (172 OK; differentials vs 3 with the full named dump, 0 mismatches beyond the declared offset shift); Phase 3's "equivalent survivor" `v07_min_iterations_removed` REFUTED (not equivalent without `cc`) and killed by a new test; shardable mutation campaign: 98 units, current 59 killed / 2 survived / 7 n/a, p3claim 29/30, 0 deviations from pre-registration; `run_audit.sh` full mode in 9 parts → request 0010.
- 0010 (ChatGPT, zip of 63c35e0, commit 1a2ac77): observed mutation results match Bông's claims exactly (98/98; current 59/2/7, p3claim 29/1; survivors as stated) but **closure of 0007: NO, M5 stays locked**: 4 audit-infrastructure defects (merge accepts duplicates; full part 2 accepts stale JSON after a failed differential; crashes counted as kills; quick/full overwrite evidence).
- Phase 3.2 (Bông, author-verified, HARNESS ONLY, production source byte-identical): all 4 defects reproduced with the auditor's method, 9 harness self-test probes (all FAIL on 3.1, all PASS on 3.2), harness mutants 7/9 killed (2 redundant second defenses), clean rerun in separate run dirs → request 0011.
- Spec 0.5.1 (answers 0009) APPROVED by Phillip 2026-12-31 13:17 ET with conditions: one diagnostic per failed compile chosen by phase order + AST traversal rule (programs may still contain many errors); Python baseline doc must match in information, not only tokens; Graph IR 0.5.1 needs an explicit 0.5.0 migration rule. Implemented in `spec_v0.5.1/` (author-verified: 107/107 + 28/28 + 11/11 checks) → request 0012.
- Dev tasks (0008): Phillip CONDITIONAL APPROVE — keep all 30, clarify prompts, "007" handled lexically, purposeful edge tests, held-out sealed → request 0013 (ChatGPT revises; Bông's review in `m0_tasks/`). M5 still locked.
- Audit 0011 (ChatGPT, target e0a609f): **close audit 0007 = YES**; M5 may start as P3 (subject to separate spec gate). Audit 0012: spec 0.5.1 **NO-GO** for M1 freeze (HIGH K1: graph diagnostic ids submitted vs canonical; F3 not fixed; F2/F5/F7/C1/C7 partial). 0013: ChatGPT revised all 30 dev tasks (131 tests, purpose on each); files imported verbatim from owner upload, see `responses/IMPORTED_0011_0013_FROM_OWNER_UPLOAD.md`. Freeze pending Phillip's review.
- M5-P3 (Bông, author-verified, production source byte-identical to 3.1): both solvers kept, permanent cross-solver lock (`m5_p3/cross_solver_lock.py`, `test_m5p3.py`, `run_audit.sh` part 10); 179 OK; 0 mismatches on fresh seeds 101/202/303 × 10,000 programs; lock mutants 8/8 caught (old suite 6/8); declared differences D1–D3 → request 0014.
- Spec 0.5.2 (answers 0012; no language change, Graph IR schema stays 0.5.1) APPROVED by Phillip 2026-12-31 15:42 ET: graph renumbered to canonical ids before semantic diagnostics (K1/F3/F2), lambda parameter shares an unknown expected type (F7/C7), LL(2) note informative (C1), comment probe 552/552 (F5) → request 0015 (incl. independent K2 information-parity check).
- Dev tasks: Bông's review of 0013 in `m0_tasks/DEV_TASKS_REVISED_REVIEW.md` → request 0013b (tiny fix round). **Freeze rule (Phillip 15:42):** dev set FROZEN once Bông verifies 0013b. Held-out sealed.
