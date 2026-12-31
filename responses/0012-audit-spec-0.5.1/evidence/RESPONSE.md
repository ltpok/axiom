# 0012 — Independent spec audit
Target e0a609f27f94bebfa7441b11e95a50fbec4c52c2. Verdict: NO-GO for M1 freeze.

## Section 1 — 0009 findings
| Finding | Verdict | Evidence |
|---|---|---|
| F1 | FIXED | SPEC §1/10 explicitly distinguishes literal MIN and parse_int leading zeros. |
| F2 | PARTIAL | Dimension vars and nullable annotations added, but graph diagnostic id contradiction below. |
| F3 | NOT FIXED | GRAPH_IR §2 mandates submitted ids; DIAGNOSTICS §Order mandates canonical ids and same text/graph id. |
| F4 | FIXED | Explicit repr/parse/NaN/sqrt/abs rules. |
| F5 | PARTIAL | Explicit comment algorithm, but independent exhaustive comment-position verification not completed. |
| F6 | FIXED | Entry rejected, type argument kinds and arities explicit. |
| F7 | PARTIAL | Evaluation walk described; unresolved lambda argument expected type remains ambiguous. |
| C1 | PARTIAL | Left factoring documented, no independent proof of LL(2) for entire grammar. |
| C7 | PARTIAL | Eager inference and unresolved types described; expected type of later lambda argument can still be unknown. |
| N1 | FIXED | Grammar excludes float patterns, AX-E0002. |

## Section 2 — claims
C1' PARTIAL (INFERENCE). C2' REFUTED (FACT: incompatible diagnostic id rules). C3' REFUTED (FACT). C4' PARTIAL (INFERENCE, no independent 3.12 run). C5' NOT CHECKED (no independent parser/formatter). C6' PARTIAL (INFERENCE). C7' PARTIAL (INFERENCE; not all RFC decisions independently checked).

## Section 4 — owner conditions
K1 REFUTED (FACT): graph ids may be arbitrary, but DIAGNOSTICS requires canonical ids. Same AST with submitted id 2 versus 99 gives contradictory requirements. Canonicalize graph before semantic diagnostics and explicitly distinguish schema errors before canonicalization.
K2 PARTIAL (INFERENCE): checklist covers categories; token counts alone not parity. Full CPython 3.12 verification not performed. Python baseline provides operational examples and pitfalls, while Axiom omits detailed diagnostic traversal in benchmark doc. No proof of unfairness, but no approval of exact parity.
K3 PARTIAL (EXPERIMENT author, not independent): graph_migrate 11/11 passes; arbitrary-id conflict remains. Migration schema completeness not independently proven.
K4 REPRODUCED (FACT): version labels agree, but label consistency does not imply behavioral consistency.

## Commands
python3 checks/run_checks.py: exit 0; target old spec: 54/107 exit 1; repro_0009.py old spec: 17/17; conformance_conditions.py: 28/28; graph_migrate.py: 11/11. These are author tools, not independent implementation evidence.

## New findings
HIGH: GRAPH_IR §2 and DIAGNOSTICS §Order conflict on diagnostic node ids. Minimal graph renumbering counterexample: same tree, error node submitted as 2 vs 99. Fix normative wording and add independent test.
MEDIUM: phase 3b call argument order does not define expected type for a lambda when its parameter type is an unresolved variable; `fn f() -> Unit { let xs = []; map(xs, fn(e) { e.key }); () }` requires explicit handling of unresolved expected function type, if accepted by grammar. Define exact code/location for this situation.
MEDIUM: full independent parser/graph roundtrip and comment attachment checks not completed; do not infer success from author tools.

M1 must wait for corrected normative rules and independent conformance evidence. This audit did not modify spec files.
