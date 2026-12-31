# Response 0003 — Phase 2 H2 audit (partial)

Audited commit: a65b17623868f0dbecd133fe392e1def2094883c (GitHub request); local ZIP has no .git, not independently matched to commit.
ZIP SHA-256: 1d88dd91c88f8bb4d71b801eb131ca66ef2989ece914fdcde9dcc318c4996e80

## Claims

1. NOT CHECKED — root-cause timing/profile not rerun.
2. PARTIAL — Phase 2 suite 100 OK, 14 Phase 2 tests pass. Baseline Phase 1B.1 four failures not independently completed.
3. REPRODUCED within tested sample — graph differential: 12,000 frontend cases, 0 mismatch; 25,320 runtime cases, 0 mismatch vs NumPy/old where compared.
4. REPRODUCED — 12,911 malformed cases, 0 mismatch.
5. REPRODUCED within tested sample — 6,000 text programs, 0 mismatch.
6. NOT CHECKED as a proof. CSE keys inspected; no counterexample in differential sample.
7. REPRODUCED for scaling: independent median of 3 runs at 512 nodes: compact 4.917 ms, JSON 4.832 ms, chain JSON 5.068 ms, random shared compact 7.453 ms. Compact runtime 1.973 ms, correct. Growth descriptive, not proof.
8. NOT CHECKED — mutation suite not rerun.

## Findings

FACT: Phase 2 full suite: 100 tests OK in 0.673s. Differential JSON artifacts report zero mismatches for seeds 20261230 and 7. Malformed input 12,911 cases zero mismatch. 
EXPERIMENT: Independent scaling run used supplied script with 3 repetitions. 64/128/256/512 compact compile medians 0.404/1.404/2.021/4.917 ms; JSON 0.495/1.260/2.488/4.832 ms.
INFERENCE: Node-ID lowering and instruction-key CSE address exponential tuple hashing on graph path; differential evidence supports but does not prove equivalence.
LIMITATION: run_audit.sh was launched but execution environment terminated process (exit -9) before final expected-results summary. Existing Phase 2 JSON logs were produced by this run, but not all script checks completed. No full independent mutation run, baseline negative-control suite, or external commit verification. ZIP is not a git checkout.
VERDICT: NO-GO for unconditional sign-off; provisional GO for continuing H3/M1/M2 research only, not for declaring all eight claims independently verified.
