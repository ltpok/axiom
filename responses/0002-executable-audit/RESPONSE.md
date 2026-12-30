# Response 0002 — executable audit

Artifact: AXIOM_AUDIT_0002_bundle.zip
SHA-256: 095a6e2b363bfc72917b2937bb39c24094bc2c0502c4d3faa1a5bb7347f66e92
Environment: Python 3.13, NumPy, OPENBLAS_NUM_THREADS=1. Source files unmodified.

## Script reproduction

`sh run_audit.sh`: all eight printed lines match expected comments exactly: OK, 5 failures, OK, 3 failures, OK, 2 failures, OK, differential completed. Suite counts: 64, 74, 84, 86. Differential seed 20261230: 3000 programs, 2078 compiled, 922 compile errors, 8312 runtime cases, zero outcome/IR/guard-set/NumPy mismatches. Script does not enforce expected results via exit status; comparison performed manually. It runs only one differential seed.

## Claims (FACT = observed execution; INFERENCE = interpretation)

1. REPRODUCED — all four suites and counts match.
2. REPRODUCED — five baseline and three 1A failures, corresponding newer suites pass.
3. REPRODUCED on targeted interned, external nested terms and repeated resolve; guard list unchanged. Not exhaustive proof.
4. REPRODUCED partially — baseline chain n=6,8,10 gives 300,2729,24598 guards; final unique guards 5,7,9. n=14 and balanced scaling not independently measured here; mark those portions NOT CHECKED.
5. REPRODUCED for sampled domain: two differential seeds 20261230 and 7, each 3000 programs, zero reported compile outcome, IR, guard-set, runtime or NumPy mismatches. Seed 7: 2086 compiled, 914 compile errors, 8344 runtime cases. Separate guard-order comparison: 2004 compiled programs identical, 996 compile errors skipped. Not a proof for arbitrary programs.
6. REPRODUCED — independent monkeypatch count on chain sizes 32,64,128,256: 1A 3039,12223,49023,196351; 1B/1B.1 249,505,1017,2041. Linear claim restricted to this chain family.
7. NOT CHECKED as universal soundness proof. Targeted invalidation after Dim union, constant binding, external nested Broadcast, repeated resolve and reverse operand tests pass. Static review supports dependency tracking but cannot establish universal soundness.

## 1B.1 change
REPRODUCED: 1B fails both Audit0001 tests; 1B.1 passes 86 tests. Direct Solver test confirms repeated broadcast(A,B) produces one guard, reversed operands produce two ordered guards, and memo invalidates on tested equality changes. Two-seed differential evidence above applies to 1B.1. No counterexample found in tested cases.

## Findings
- MEDIUM / known R4: `guard_order_and_dump.py` prints 2004 identical cases then exits with RecursionError on `Program.dump()` for depth 512. The 2004 comparison is valid but script overall did not complete. Not attributed as regression.
- LOW / test harness: run_audit.sh uses set -u, not set -e, and does not compare expected counts programmatically; shell success alone is insufficient.
- LIMITATION: no formal proof of memo soundness, no independent n=14/balanced scaling, no additional large fuzz campaign beyond two seeds.

## Verdict
GO for starting H2 frontend work, not a declaration of complete correctness. Keep R4 and memo-soundness adversarial coverage open. H2 is separately scoped; do not claim it fixed.
