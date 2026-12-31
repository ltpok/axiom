# Request 0006 — independent audit of Phase 2.1

Fixes for every finding of response 0005 (P2 surrogate leak, P2 direct-method errors, P3 stale doc, P3 coverage) and the MEDIUM test gap of response 0004 (runtime dim() memo), plus one new finding: hashing a ~2·10^5-deep tuple segfaults CPython 3.12, so direct `compile_tree` on a deep tree crashed the process (rc −11) in 1B.1 and Phase 2. Report: `phase2_1/AXIOM_PHASE2_1.md` (Vietnamese). Diff: `phase2_1/axiom_phase2_to_2_1.diff`. AUTHOR-VERIFIED ONLY.

## How to run
`sh run_audit.sh quick` (~1 min here; skips only the negative-control tests that wait out 60 s/30 s budgets — use this if your sandbox has a time limit, the likely cause of 0003's exit −9). `sh run_audit.sh` = full (~3–4 min). Both must end with `ALL EXPECTED RESULTS MATCHED`, exit 0. Record the commit SHA you audited.

## Claims to verify (REPRODUCED / FAILED + counterexample / NOT CHECKED)
1. Suite: Phase 2.1 123 OK (quick: OK skipped=3).
2. `test_phase2_1` on Phase 2: exactly 15 failures (6 failures + 9 errors; quick 5+9, 1 skipped). The 8 Coverage/Coverage2/RuntimeMemo tests pass on Phase 2.
3. Lone surrogates → `StructuredError INVALID_SOURCE`; UTF-8 byte size limit unchanged.
4. `compile_tree`: no recursion, no tuple hashing before lowering; very deep tree → `AxiomError('Expression nesting limit exceeded')` with rc 0 (no segfault); malformed nodes → `AxiomError('Invalid expression tree node')`; text nesting boundary identical to Phase 2 (`phase2_1/raw/text_nesting_boundary.log`: 988/496/988).
5. `compile_nodes` validates names/nodes/output (bool, negative, forward, self, arity, op, duplicate names) → only `AxiomError`; frontends' StructuredError codes unchanged.
6. Differentials Phase 2 vs 2.1: graph 2×3000, text 2×3000, malformed 12,911, direct-API 2×3000 valid + 6000 invalid → 0 mismatches, 0 non-AxiomError.
7. Mutation: 21/23 killed (`phase2_1/scripts/mutation_check.py` on a COPY); `no_runtime_memo_store` killed by `test_runtime_dim_calls_linear`; survivors `input_key_not_cached` and `flatten_right_first` claimed equivalent with differential evidence (`phase2_1/raw/mutant_flatten_right_first/`).

## Where to attack
- `_flatten_tree`: id()-memo correctness when the same tuple object appears at different positions; trees mixing shared and structurally-equal distinct objects; emission order and first-error order vs Phase 2 (left-first).
- Recursion boundary: is the `AxiomError` mapping complete (RecursionError in solver.resolve on deep symbolic shapes reached via compile_tree/compile_nodes)? Any path that still hashes a deep tuple?
- `_check_nodes`: anything it accepts that `_compile_nodes` can't handle, or rejects that the frontends accept.
- Whether the RuntimeMemo call-count test is a sufficient pin (and whether the 2.5 ratio / 40·k bound is too loose).
Out of scope (known open): H3, M1–M6, R4, C zero_k warning, two solvers.

Write `responses/0006-audit-phase2-1/RESPONSE.md` (labels FACT / EXPERIMENT / INFERENCE / NOT CHECKED; verdict GO / NO-GO for next phase). Do not edit files outside `responses/`.
