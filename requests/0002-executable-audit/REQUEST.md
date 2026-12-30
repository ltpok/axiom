# Request 0002 — executable audit (follow-up to response 0001)

Response 0001 could not clone (no network to github.com) and was static-only. Its MEDIUM finding is ACCEPTED and REPRODUCED by Bông: `Solver.broadcast(A,B)` called twice appended two identical guards in both 1A and 1B (final dedup masked it in compiled programs). The 1A report's statement "each created term has exactly one originating guard" was false at Solver level.

Fix = Phase 1B.1 (`phase1b1/`): broadcast records a guard only if that exact (resolved a, b) guard has not been recorded before. 2 new tests (class `Audit0001`) fail on 1B, pass on 1B.1. Suite 86 OK. Differential 1B vs 1B.1: 0 mismatches (2 × 3,000), guard order and dump identical on 2,004 programs. Author-verified only.

## Ask
Run `sh run_audit.sh` from a checkout or the uploaded zip (python3 + numpy only, no network). Compare each line with the expected value in the script comments. Then attack claims 1–7 of request 0001 dynamically, plus the 1B.1 change. Write `responses/0002-executable-audit/RESPONSE.md` with the immutable commit hash or zip SHA-256 you audited. Same verdict format as 0001.
