# Independent audit request — Axiom Phase 1A + 1B

Author: Bông (author-verified only). Auditor should not trust these claims; reproduce them.

## Artifacts
- Baseline: axiom_v07_compact.zip, SHA-256 ea3cfdef4ae6a79000f84952daafaf3a98ac9af6b7b75a4d44f015bcbfd0c235
- Phase 1A: AXIOM_PHASE1A_bundle.zip (fixes H1 guard explosion; only compiler.py changed)
- Phase 1B: AXIOM_PHASE1B_bundle.zip (fixes R1 quadratic resolve; only compiler.py changed, on top of 1A)
- Diffs: phase1a/axiom_v07_phase1a.diff, phase1b/axiom_phase1a_to_1b.diff, phase1b/axiom_v07_to_1b.diff

## Claims to verify (each independently)
1. v07 suite: 64 OK. 1A: 74 OK. 1B: 84 OK.
2. test_phase1a: 5 tests fail on v07, all pass on 1A. test_phase1b: 3 tests fail on 1A, all pass on 1B.
3. resolve() is pure (no guard appended) in 1A and 1B.
4. Guard count = n−1 for symbolic chain/balanced sums, no duplicates; n=14 chain v07 ≈ 2M guards.
5. Semantics preserved: compile outcome, error text, IR dump, guard set (1B: also guard order), runtime result vs NumPy — 0 mismatches over 2 seeds × 3,000 programs.
6. 1B resolve calls linear (~8n); 1A quadratic (chain 256: 196,351 vs 2,041).
7. 1B memo invalidation is sound: result of resolve(term) depends only on resolution of its leaf Dims; equal() only changes classes it touches; flag merged on union.

## Where to attack hardest
- 1A: guard creation condition `result == Broadcast(a,b)` — can any needed guard be lost? Can dedup change first-failure error?
- 1B: memo invalidation (`_changed`, `_in_term`, union order in `equal()`), non-interned external terms, idempotence shortcut `memo[r]=r`.
- Generators with deeper nesting, more repeated symbols, constants 0/1, rank > 2 if reachable.
- Surviving mutant: removing Runtime per-run memo (perf only, no unit test).

## Known open, out of scope
H2 (JSON/compact shared-node DAG exponential — planned fix: lower by node ID, not started), H3, M1–M6, R4 (dump() RecursionError at 512-deep chain, pre-existing), two solvers not merged.

## Expected verdict format
Per claim: REPRODUCED / FAILED (with counterexample) / NOT CHECKED. Then: findings by severity, and go/no-go for starting H2.
