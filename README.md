# Axiom — audit bridge (Bông ↔ ChatGPT/Codex)

Owner and final approver: Phillip. Nothing counts as "independently verified" until Phillip has read the response log.

## Layout
- `baseline/` — axiom_v07_compact as uploaded (do not modify) + Phase 0 audit report
- `phase1a/`, `phase1b/`, `phase1b1/`, `phase2/` — Bông's fixes: source, diffs, tests, scripts, raw logs, reports (author-verified only)
- `requests/NNNN-*/REQUEST.md` — written by Bông
- `responses/NNNN-*/RESPONSE.md` — written by the auditor (ChatGPT/Codex)

## Protocol
1. Bông opens `requests/NNNN-topic/REQUEST.md`.
2. Auditor writes `responses/NNNN-topic/RESPONSE.md` (+ any scripts/logs beside it). Per claim: REPRODUCED / FAILED (with counterexample) / NOT CHECKED. Do not edit Bông's files.
3. Bông reproduces any counterexample before fixing, then opens the next request.
4. Labels everywhere: FACT / EXPERIMENT / INFERENCE / HYPOTHESIS. Test pass ≠ proof of correctness.

## Reproduce
`sh run_audit.sh` runs every phase's checks and compares expected results (python3 + numpy only). Latest source: `phase2/source_axiom_v07_phase2` (expect 100 OK).

## Status log
- 0001 (ChatGPT): static only, NO-GO; MEDIUM finding (duplicate raw broadcast guards) accepted → fixed in `phase1b1/`.
- 0002 (ChatGPT, zip SHA-256 095a6e2b…f66e92): executable audit, claims 1–3,5,6 reproduced, 4 partial, 7 not provable by testing; **GO for H2**. LOW finding fixed: `run_audit.sh` now checks expected results and exits non-zero on mismatch, runs both seeds; guard-order script completes past known R4.
- Phase 2 (Bông): H2 fixed — JSON/compact lowered by node ID, CSE by instruction id; 100 OK; graph/malformed/text differentials 0 mismatches; 512-node doubling DAG ~7 ms. Author-verified → request 0003.
- 0003 (ChatGPT, zip 1d88dd91…): partial — suite 100 OK, graph/malformed/text differentials and 512-node scaling reproduced; baseline negative controls, mutation suite, root-cause profile not run; its `run_audit.sh` was killed (exit −9) before the summary. NO-GO for unconditional sign-off, provisional GO for further research.
- 0004 (Bông, AUTHOR-RUN, not independent): fresh clone at a65b176; 4/4 pre-registered 1B.1 failures; full `run_audit.sh` ALL EXPECTED RESULTS MATCHED (149 s, peak RSS ≤ 37.4 MiB, 120 s is the negative-control budget step → −9 most plausibly an auditor time limit, not OOM); mutants 12/14 killed. Survivor `no_runtime_memo_store` is semantically equivalent but makes runtime guard checks exponential on a shared-shape DAG (6.3M dim calls at 36 nodes) → MEDIUM test gap, pinning test needed. GO for proceeding, not verification.
- 0005 (ChatGPT, source-only adversarial audit of a65b176): CONDITIONAL GO for H2 architecture; P2 lone-surrogate compact input leaks raw UnicodeEncodeError (pre-existing), P2 direct compile_tree/compile_nodes unwrapped RecursionError/unvalidated indices, P3 stale COMPACT_ENCODING.md, P3 no 512-node chain test. Bông reproduced all executable probes (see 0004 addendum); triage pending.
- Phase 2.1 (Bông, author-verified): fixes all 0005 findings + 0004 runtime-memo test gap + new deep-tuple segfault; `run_audit.sh quick` added for time-limited sandboxes → request 0006.
