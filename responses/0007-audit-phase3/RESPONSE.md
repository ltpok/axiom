# RESPONSE 0007 — Phase 3 independent audit (quick)

Target snapshot: c7f02923fd97ed361cc6ab56d59e1147fc486d3f, supplied ZIP; git HEAD matched and working tree was clean before audit. No product source edited.

## Verdict: CONDITIONAL GO for the tested scope; full sign-off pending

Independent quick harness exited 0, final line ALL EXPECTED RESULTS MATCHED. Full harness and full 30-mutant campaign not independently run. This is not proof of complete correctness.

## Reproduction results

1. Phase 3 suite: REPRODUCED — 163 tests, OK (skipped=3), from suite log.
2. Phase 2.1 negative control: REPRODUCED — 40 tests, failures=8, errors=29; three Pin tests passed.
3. H3/L5: PARTIAL — covered by passing Phase 3 suite, including failed-trial reporting, denominator exclusion and python -O validation.
4. M1: PARTIAL — named/legacy dump and parity tests passed in Phase 3 suite.
5. M2: PARTIAL — oracle tests passed; independent exhaustive enumeration not performed.
6. M3: PARTIAL — token availability tests passed. Exact tiktoken counts not independently reproduced.
7. M4: PARTIAL — stage timing, spread/noise flag and minimum-sample tests passed. No official benchmark run.
8. M6: PARTIAL — source AST and error-location tests passed; no independent exhaustive raise-site analysis.
9. R4: PARTIAL — deep dump and shallow repr pin passed.
10. L1-L4, L6: PARTIAL — corresponding tests passed. Independently checked all Python Unicode whitespace codepoints for the specific rstrip/isspace equivalence: all matched.
11. F1: REPRODUCED (quick differential + direct counterexample) — direct mixed semantic/malformed tree now reports Unknown input: missing; non-string name reports INVALID_TREE. F1 differential seed 20261230, 1000 programs: 0 undeclared mismatches.
12. Differentials: REPRODUCED (quick only) — graph, direct API, text, malformed, all zero mismatches for seed 20261230 (malformed seed 5), 1000 generated cases. Full two-seed/3000 differential not run.
13. Mutation: NOT CHECKED — no independent 30-mutant campaign. Author's 29/30 and equivalence of survivor remain author-reported.

## Audit limitations

Sandbox injected spreadsheet-runtime startup warnings and orphaned daemon processes inherited subprocess pipes. Terminated two orphan/child daemon processes to unblock negative-control execution; quick harness subsequently completed with expected results. Full mode and independent mutation campaign are still required for unqualified sign-off. No additional product defect found in tested quick scope. F1 ordering contract remains a design decision for Phillip, not auditor approval.
