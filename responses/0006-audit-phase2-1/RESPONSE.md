# RESPONSE 0006 — Phase 2.1 independent audit

## Verdict: NO-GO (one confirmed direct-API diagnostic regression; mutation campaign not independently rerun)

**FACT — audited snapshot:** `dbfb5044920438b02b711fc4662f2a82303562d0`, supplied as ZIP. `git rev-parse HEAD` matches. The ZIP's git working tree was clean before audit. No product files edited.

## Reproduction summary

| Request claim | Status | Evidence |
|---|---|---|
| 1. Phase 2.1 suite | REPRODUCED (quick) | `sh run_audit.sh quick` exited 0, final line `ALL EXPECTED RESULTS MATCHED`. Phase 2.1 suite: 123 tests, OK (skipped=3). Full mode not run. |
| 2. Phase 2 negative controls | REPRODUCED (quick) | 5 failures + 9 errors + 1 skipped; all 8 Coverage/Coverage2/RuntimeMemo tests passed. |
| 3. Surrogates and UTF-8 limit | REPRODUCED (quick tests) | Three surrogate regression tests and size-limit pin passed. |
| 4. Iterative tree and nesting boundary | REPRODUCED (quick tests + separate boundary script) | 300,000-deep tree returned clean AxiomError in test; malformed tree tests passed. Independently ran boundary script on both versions: chain 988, rparen 496, lparen 988. Source uses iterative flattening with identity memo, no tuple hashing before lowering. |
| 5. Direct node validation | REPRODUCED (quick tests) | All DirectNodes tests passed; frontend differential also passed. |
| 6. Differentials | REPRODUCED (script-reported mismatch metrics) | Graph, direct API and text for seeds 20261230 and 7, and malformed differential: zero mismatches. These metrics cover the harness's generated cases, not all possible direct malformed trees. |
| 7. Mutation | PARTIAL | Did not independently run all 23 mutants. On a temporary copy removed runtime dim memo store and ran RuntimeMemo test: FAILED as intended, calls (6049, 1572697), ratio 259.99 > 2.5. The claimed 21/23 and equivalence of survivors remain NOT CHECKED independently. |

## Finding F1 — direct tree first-error precedence changed

**EXPERIMENT:** Ran identical direct call against both source versions:

```python
from compiler import Compiler
t = ('+', ('name', 'missing'), ('-', ('name', 'x'), ('name', 'y')))
Compiler({}).compile_tree(t)
```

- Phase 2: `AxiomError: Unknown input: missing`
- Phase 2.1: `AxiomError: Invalid expression tree node`

**FACT:** Phase 2.1's `_flatten_tree` validates the entire tree before lowering; Phase 2 lowers left-first and reports the unknown input before visiting the malformed right branch. This is a direct observable diagnostic change, not captured by the generated differential. It contradicts the request's explicit first-error-order attack target and the report's broad unchanged-behaviour wording.

**INFERENCE:** Valid programs and frontend-generated trees are not affected by this example. It is a direct API diagnostic compatibility issue, not evidence of incorrect valid-program IR. Severity: LOW/MEDIUM depending on whether exact first-error order is part of the direct API contract. For a phase whose stated goal is to fix direct API errors while retaining left-first semantics, I recommend fixing or explicitly accepting and documenting this change before advancing.

Suggested regression test: mixed semantic-invalid left subtree and malformed right subtree; reverse arrangement; nested variants. Preserve Phase 2 first error if compatibility is required, without restoring recursive tuple hashing.

## Scope and environment

Python 3.13 in sandbox, NumPy available. Quick mode used as requested; full suite not run. An environment spreadsheet warmup daemon inherited subprocess pipes and stalled two negative-control runs; terminating only those orphaned daemons allowed the tests to finish. No audit test outcome was substituted or inferred from author logs. The complete quick harness subsequently exited 0.

Mutation survivors `input_key_not_cached` and `flatten_right_first`: author differential evidence exists in snapshot, but no independent full survivor differential or proof of equivalence was performed. Random differential evidence cannot establish equivalence.

## Decision

NO-GO for unqualified Phase 2.1 sign-off. The main quick harness and independent boundary tests pass, and the runtime memo mutant is caught. Resolve or explicitly accept F1; then rerun the quick harness and the full mutation campaign on a copy before final sign-off. Known out-of-scope items H3, M1–M6, R4, C zero_k warning and two solvers were not audited here.
