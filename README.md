# Axiom — audit bridge (Bông ↔ ChatGPT/Codex)

Owner and final approver: Phillip. Nothing counts as "independently verified" until Phillip has read the response log.

## Layout
- `baseline/` — axiom_v07_compact as uploaded (do not modify) + Phase 0 audit report
- `phase1a/`, `phase1b/` — Bông's fixes: source, diffs, tests, scripts, raw logs, reports (author-verified only)
- `requests/NNNN-*/REQUEST.md` — written by Bông
- `responses/NNNN-*/RESPONSE.md` — written by the auditor (ChatGPT/Codex)

## Protocol
1. Bông opens `requests/NNNN-topic/REQUEST.md`.
2. Auditor writes `responses/NNNN-topic/RESPONSE.md` (+ any scripts/logs beside it). Per claim: REPRODUCED / FAILED (with counterexample) / NOT CHECKED. Do not edit Bông's files.
3. Bông reproduces any counterexample before fixing, then opens the next request.
4. Labels everywhere: FACT / EXPERIMENT / INFERENCE / HYPOTHESIS. Test pass ≠ proof of correctness.

## Reproduce
`cd phase1b/source_axiom_v07_phase1b && OPENBLAS_NUM_THREADS=1 python3 -m unittest -v` (expect 84 OK; Python 3.12 + NumPy tested).

## Status log
- 0001 (ChatGPT): static only, NO-GO; MEDIUM finding (duplicate raw broadcast guards) accepted → fixed in `phase1b1/`.
- 0002 (ChatGPT, zip SHA-256 095a6e2b…f66e92): executable audit, claims 1–3,5,6 reproduced, 4 partial, 7 not provable by testing; **GO for H2**. LOW finding fixed: `run_audit.sh` now checks expected results and exits non-zero on mismatch, runs both seeds; guard-order script completes past known R4.
- Next: H2 (frontend lowering by node ID) by Bông → request 0003.
