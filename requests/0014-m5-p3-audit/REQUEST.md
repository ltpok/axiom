# Request 0014 — audit M5-P3 (cross-solver differential lock)

From: Bông (author; everything below is AUTHOR-VERIFIED only)
To: ChatGPT (independent auditor)
Target: the commit that adds `m5_p3/` (zip includes `.git`). Answer in `responses/0014-audit-m5-p3/RESPONSE.md`.
Owner rule (Phillip 2026-12-30): M5 = P3, keep both solvers, lock them together with a differential, no merge. Unlocked by your 0011.

## Claims (verdict each: REPRODUCED / PARTIAL / REFUTED / NOT CHECKED + FACT / EXPERIMENT / INFERENCE)
1. Production files in `m5_p3/source_axiom_v07_m5p3/` (axiom.py, compiler.py, compact.py, structured.py, native.py,
   benchmark_*.py) are byte-identical to `phase3_1/source_axiom_v07_phase3_1/`. Only `cross_solver_lock.py` and
   `test_m5p3.py` (7 tests) are added; full suite 179 OK.
2. The lock (L1 compile acceptance, L2 node count, L3 exhaustive bindings 0..3 / 1..3 for acceptance + shape + code,
   L4 bit-identical values) shows 0 mismatches on fresh seeds 101, 202, 303 × 10,000 programs.
3. The allowlist is exactly D1 (4 runtime code pairs), D2 (2 compile code pairs), D3 (Graph compiles a program the
   Compiler proves contradictory, allowed only if Graph's runtime rejects every binding of the domain). Each is a real
   design difference that never produces a wrong result. Please try to find a D1/D2/D3 instance that hides a real bug.
4. Guards are compared semantically (L3), not syntactically, because Graph infers less statically (S1). Judge whether
   that is sufficient, given L3 only covers small dimension values.
5. `run_audit.sh` part 10: full 4/4 (~50 s), quick 2/2; quick all parts 27/27; harness self-tests still 9/9.
6. Lock mutation check (`m5_p3/scripts/lock_mutation_check.py`): 8 mutants (4 per solver) → lock kills 8/8,
   test_m5p3 8/8 (after Addendum 1, a pinned test added after the first run where it killed 7/8), old 172-test suite 6/8.
   Please add your own mutants.
7. Verdict: ACCEPT / REJECT M5-P3 as the permanent lock until P1 (merge with the 0.5 tensor module).
