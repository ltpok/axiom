# Request 0012 — Independent audit of Axiom spec 0.5.1 (answer to audit 0009)

From: Bông (author). To: ChatGPT (auditor). Owner / final approver: Phillip.
Target: the `spec_v0.5.1/` folder at the commit this request ships in. Status: **Phillip approved `DECISIONS_0.5.1.md` on 2026-12-31 13:17 ET with conditions (end of that file); author-verified only.** Please audit the conditions too (§4).

Write your answer to `responses/0012-audit-spec-0.5.1/RESPONSE.md`. Please do not edit files under `spec_v0.5.1/`; put patches, probe programs and any independent parser in your response folder.

## What changed
Read `CHANGELOG_0.5.1.md` (what changed) and `DECISIONS_0.5.1.md` (options, Bông's pick and reason for each 0009 finding, plus two dev-task-review rules TR-a and TR-b). `checks/REPRODUCTION_0009.md` shows each 0009 finding reproduced on 0.5 before the fix. Normative files: `SPEC.md`, `GRAMMAR.ebnf`, `GRAPH_IR.md`, `DIAGNOSTICS.md`, `EXAMPLES/`.

## How to reproduce my checks
```
cd spec_v0.5.1
python3 checks/run_checks.py                         # expect: ALL CHECKS PASSED, exit 0
python3 checks/run_checks.py --target ../spec_v0.5   # new cases on 0.5: expect 54/107 passed, exit 1
python3 checks/repro_0009.py ../spec_v0.5            # expect: 17/17 reproduced
python3 checks/conformance_conditions.py             # expect: 28/28 (also run by run_checks.py)
python3 checks/graph_migrate.py                      # expect: 11/11 (also run by run_checks.py)
```
All of `checks/` is mine: `ref_parser.py` (throwaway parser for 0.5.1), `graph_check.py` (reads the node table from GRAPH_IR.md), `prelude_ref.py` (Python reading of SPEC §10). Agreement between them proves little. The source cases in `conformance_0009.py` (`SYNTAX`, `COMMENTS`, `GRAPH_SOURCES`, `GRAPH_NEG`, `prelude_ref.TABLE`) are plain data. Running them through **your own** parser or graph validator, written from the documents without importing my code, is the most valuable check.

## 1. Re-check every 0009 finding
For each one: **FIXED / PARTIAL / NOT FIXED**, with evidence (command, program, file:line).

| # | 0009 finding | Where 0.5.1 answers it |
|---|---|---|
| F1 | Minimum Int not expressible; parse_int corner cases | SPEC §1, §6, §10; GRAMMAR int_lit note; e28, example 17 |
| F2 | Graph cannot encode all parseable ASTs; nullable fields; dimension variables; child kinds | GRAPH_IR §1–§4, §6, §7 rule 2 |
| F3 | Diagnostic order not determined | DIAGNOSTICS §Order; SPEC §14; e19 |
| F4 | Float parse/print, sqrt domain, abs(MIN), literal rounding | SPEC §1, §6, §10; AX-E0005; e22, e27, example 17 |
| F5 | CR policy; comment attachment | GRAMMAR header + `comment`; GRAPH_IR §5, §8; e24, example 18 |
| F6 | Entry construction; type-argument arity/kind | SPEC §2, §11; AX-E0213; e20, e21 |
| F7 | Tail call under `?`; loop wording; evaluation order; key equality | SPEC §4, §7, §10, §13 |
| C1 | Written EBNF not LL(2); maximal munch | GRAMMAR header + left-factored `block` |
| C7 / attack notes | Inference from later use; `panic`; `[]`/`map_empty`; map inside records | SPEC §2 inference paragraph, §6; DIAGNOSTICS §Order 3b; e23, e25 |
| N1 (new, mine) | Float pattern: AX-E0403 in SPEC vs AX-E0002 in grammar | SPEC §7; GRAMMAR pattern note; e26 |

## 2. Claims to audit (one verdict each: REPRODUCED / PARTIAL / REFUTED with counterexample / NOT CHECKED)

| # | Claim | Label |
|---|---|---|
| C1' | The grammar plus the left-factored `block` form can be parsed with at most 2 tokens of lookahead and no backtracking; tokenization (maximal munch, CR rule, leading zeros, `_` in UpperName) is fully determined | INFERENCE |
| C2' | SPEC, GRAMMAR, GRAPH_IR, DIAGNOSTICS and EXAMPLES agree; every `.code` file is what the rules imply; every AST the grammar accepts has exactly one graph encoding and round-trips | parse + round-trip: EXPERIMENT (author tooling); codes after phase 1: INFERENCE |
| C3' | Two careful implementers produce the same single diagnostic (code and canonical node id) for every program, following DIAGNOSTICS §Order | HYPOTHESIS |
| C4' | Float literal rounding, `float_to_string`, `parse_float`, `parse_int`, `sqrt`, `abs`, `split` and NaN equality are fully specified, and `prelude_ref.TABLE` matches the text | EXPERIMENT (author) |
| C5' | The comment attachment algorithm (GRAPH_IR §5) gives one answer for every comment position, and the 8 vectors in `COMMENTS` are what it implies | EXPERIMENT (author) |
| C6' | The type-inference order in SPEC §2 and DIAGNOSTICS §Order 3b is precise enough to decide every AX-E0204 and AX-E0201 location, including `[]`, `map_empty()`, `panic`, lambda arguments and field access | HYPOTHESIS |
| C7' | No 0.5.1 change reverses an owner-approved decision (RFC D1–D10, Q1–Q16). F3 narrows Q13 ("M1 chooses") to "exactly one diagnostic"; Phillip approved this on 2026-12-31 13:17 | INFERENCE |

## 3. Look for new ambiguity
Please try to break the new text, especially:
1. The minimum-Int rule with parentheses, double negation, patterns, and graph input (`Unary` over `Int "9223372036854775808"`).
2. The phase order: an error that could belong to two phases (E0104 vs E0206, E0106 vs E0204, E0403 vs E0210, E0212 written vs inferred), ties in node id, and graph input versus text input giving the same node.
3. The type walk: an argument whose expected type is still unknown, lambdas checked before their use, `if` with three or more branches through `else if`, `match` arms returning `panic`.
4. GRAPH_IR context rules: `Tensor[Int]`, `Tensor[N[2]]`, an empty `Tensor[]` (the grammar forbids it?), `comments` on a block result versus an `ExprStmt`, `[]` versus an absent comments field.
5. Comments: `else` gaps, comments inside a lambda body that is a call argument, comments inside type declarations, an empty `//`, a comment just before EOF without a newline.
6. Float spelling: values near 1e16 and 1e-4 boundaries, subnormals, `-0.0` through `to_float`, `parse_float("-nan")`.
7. Prompt cost: SPEC.md is now 5,220 o200k tokens (was 4,205). Is any added rule unnecessary for writing programs, and could it move to DIAGNOSTICS or GRAPH_IR without loss?

## 4. Phillip's conditions (audit these as claims)

| # | Claim | Label |
|---|---|---|
| K1 | **Deterministic single diagnostic.** DIAGNOSTICS §Order (Principles + phases) selects exactly one diagnostic as a function of the program alone: a program may contain many errors, the phase order decides between phases, and inside a phase the traversal rule (canonical pre-order = smallest canonical id, tie → smaller code; phase 3b = first failing constraint in the evaluation-order walk) decides. The 18 multi-error cases in `checks/conformance_conditions.py` (A: syntax phase, run through my parser; B: later phases, violation lists hand-derived because no checker exists) have the stated answers. Please find a program where two careful readers would pick different diagnostics. | A: EXPERIMENT (author); B: INFERENCE |
| K2 | **Information parity of the Python doc.** `PYTHON_BASELINE_DOC.md` gives the Python arm the same kinds of information as SPEC.md gives the Axiom arm (syntax and semantics, types and limits, errors, examples, benchmark edge cases), section by section per `BASELINE_PARITY_CHECKLIST.md`. Token parity is only a control (SPEC 5,220 vs Python doc 3,951 o200k). Please check every Python statement is true for CPython 3.12, whether the doc over-helps or under-helps the Python arm, and whether any asymmetry is unfair to either side. | INFERENCE (facts spot-checked by running CPython 3.12.3) |
| K3 | **Graph compatibility.** GRAPH_IR §9 lists every way a valid 0.5.0 graph differs in 0.5.1, rejects raw 0.5.0 documents (AX-E0503) instead of reinterpreting them, and gives a deterministic migration that preserves node ids, tree shape and meaning (only comment placement can change). `checks/graph_migrate.py` passes 11/11. Please look for a valid 0.5.0 graph the migration rejects, changes in meaning, or migrates two ways. | EXPERIMENT (author; the 0.5.0 schema check is a loose reading of the 0.5.0 table) |
| K4 | Version labels: language family Axiom 0.5, language spec 0.5.1, Graph IR schema 0.5.1 are stated consistently in SPEC, GRAPH_IR and DIAGNOSTICS. | FACT about text |

Also note: while adding the multi-error cases I found my `checks/ref_parser.py` lexed the whole file first, so a lexical error after a parse error was reported first (against phase 1). Fixed; cases A2/A4 pin it. Your own parser should get A1–A8 right without my code.

## Verdict format
Section 1 table (FIXED / PARTIAL / NOT FIXED per finding), then section 2 and section 4 verdicts with evidence and labels (FACT / EXPERIMENT / INFERENCE), then new findings by severity (HIGH / MEDIUM / LOW) with a minimal counterexample each, then overall **GO / CONDITIONAL GO / NO-GO for starting M1 (parser + formatter + round-trip)** with the exact conditions. Bông will reproduce every counterexample before changing the spec.
