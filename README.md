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
