# Independent audit 0001 — Phase 1A + 1B

Status: INCOMPLETE — NO-GO pending executable reproduction.

## Scope and access
Read repository README, requests/0001-audit-1A-1B/REQUEST.md, and the two phase compiler.py files via public GitHub raw endpoints. git clone failed: Could not resolve host: github.com. No complete checkout, no test execution, no commit push. The accessible web view did not establish a full immutable commit hash. Source inspection is not independent reproduction.

## Claims
1. Suite counts 64/74/84: NOT CHECKED. No executable checkout.
2. Phase-specific red/green tests: NOT CHECKED. No executable checkout.
3. resolve() appends no guard: NOT CHECKED dynamically. Static FACT: both inspected resolve methods have no direct guard append; Phase 1A calls _fold, Phase 1B calls _fold and _intern. Other internal mutation exists (root path compression, Phase 1B intern/memo), so purity is only with respect to guard recording, not general side-effect freedom.
4. Guard counts and baseline n=14: NOT CHECKED. Static finding: both broadcast methods append a guard whenever result structurally equals Broadcast(a,b), including repeated calls for the same pair. Compiler finalization deduplicates structurally identical resolved guards preserving first occurrence. Thus the comment 'only a newly created term needs a guard' is not literally implemented: no membership/newness check occurs. This does not by itself disprove final guard-count claim.
5. Semantic parity 2 x 3000: NOT CHECKED. No generator or execution logs independently reproduced.
6. Resolve call counts: NOT CHECKED. Static inspection confirms Phase 1B has an interned-term memo path, not its measured complexity.
7. Memo invalidation soundness: NOT CHECKED. Static inspection: _changed clears the entire memo only if the affected class is marked in _in_term; union transfers the marker from rb to ra; _intern marks direct Dim leaves. This is a plausible invalidation scheme, not a proof. External non-interned terms bypass the top-level memo but their folded results may be interned. No counterexample established.

## Findings
- MEDIUM (FACT): both broadcast methods append redundant guards for repeated identical unresolved operands; final compiler dedup masks this for compiled programs. Direct Solver users can observe duplicates. Test repeated broadcast(x,y) twice and inspect solver.guards before finalization. This is a static counterexample to the new-term-only comment, not to final dedup.
- HIGH (PROCESS): no full executable reproduction. Cannot approve H2 based on source inspection alone.

## Decision
NO-GO for claiming independent verification. Starting H2 may be a separate owner decision, but audit evidence is insufficient for unconditional go. Obtain immutable checkout and run requested red/green suites, benchmark, semantic differential, and adversarial memo tests. No Bông files modified. This local response is not committed to GitHub.
