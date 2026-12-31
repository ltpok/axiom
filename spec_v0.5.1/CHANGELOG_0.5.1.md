# CHANGELOG — Axiom spec 0.5.0 → 0.5.1 (approved by Phillip 2026-12-31 13:17 with conditions; author-verified, audit 0012 pending)

Answers ChatGPT audit 0009 (NO-GO for M1) and two questions from the dev-task review. Decisions with options and reasons: `DECISIONS_0.5.1.md`. Reproduction of every finding on 0.5: `checks/REPRODUCTION_0009.md`. Author-verified only.

## SPEC.md
- Header: revision 0.5.1, draft status.
- §1: LF/CRLF only; a lone CR is AX-E0001 (F5). Tokens are read by longest match (C1). Leading zero in an `Int` literal is AX-E0001. The minimum `Int` is written `-9223372036854775808`: magnitude 2^63 is allowed only directly under unary `-` (F1). Float literals are correctly rounded; overflow is the new AX-E0005; no `inf`/`nan` literals (F4).
- §2: `Entry` cannot be constructed by users (AX-E0103) (F6). Type-argument counts per built-in type, new AX-E0213 (F6). Inference order: evaluation order, a later use may fix a type, lambda arguments get parameter types from the callee, field access needs a known type, AX-E0204 at the end (C7).
- §4: `f(x)?`, `1 + f(x)` are not tail calls (F7).
- §6: overflow of `-MIN` and `MIN / -1` (and `MIN % -1` is `0`); IEEE Float details: NaN, `-0.0`, NaN equality inside structures, ordering with NaN (F4). `==` forbidden on anything containing a map (attack note).
- §7: Float pattern is a syntax error, AX-E0002 (N1). No `break`; `?` leaves the whole function (F7).
- §10: `float_to_string` spelled out (Python `repr` rules, `-0.0`, `nan` for every NaN). `to_float` rounding. `parse_int` defined on its own and accepts leading zeros (TR-a). `parse_float` accepts int-like and leading-zero spellings plus `inf`/`-inf`/`nan`, with errors for out of range (F4, TR-a). `abs(MIN)` is AX-R0001; `sqrt` follows IEEE (F4). `split` rule: `n` separators → `n + 1` parts, `split("", sep)` is `[""]` (TR-b). Map key equality by value, exact code points (F7).
- §11: a dimension variable cannot be a type name (AX-E0213).
- §13: order of record arguments and `with` (F7).
- §14: exactly one diagnostic per failed compilation, by phase order (F3).
- Size: 2,351 → 2,882 words; 4,205 → 5,194 o200k tokens.

## GRAMMAR.ebnf
- Source-text rules: CR policy, maximal munch, leading zeros, `_` in UpperName (C1, F5).
- `comment` stops at CR or LF (F5).
- Left-factored `block` form given; LL(2) claim restated for that form (C1).
- `Tensor[...]` arguments become `TDim`/`TDimVar`; wrong type arguments parse and are AX-E0213 (F2, F6).
- Note that a Float pattern is AX-E0002 (N1); escape errors are AX-E0004.

## GRAPH_IR.md (rewritten)
- Version `"0.5.1"`. Every field is always present; nullable children are written `null`; only `comments`/`trailing_comments` are optional (F2).
- Child categories (Item, Type, TypeArg, Stmt, Expr, Arg, Pattern, PatLit) and plain value types per field; new kind `TDimVar`; `Param.type` and `Fn.ret` nullable; `TDim.value` is now a digit string like `Int.value` (F2).
- Context rules for `TDimVar`, `Tensor` arguments and `PLit` (F2).
- §5 comment attachment algorithm; `trailing_comments` on Program/Block/Match (F5).
- §6 graph validation order (F2, F3).
- Round-trip rule 2 covers every parseable AST, including invalid ones (F2).
- Formatting: LF output; comment printing; a lambda with comments is multi-line.

## DIAGNOSTICS.md
- New codes AX-E0005 (Float literal overflow) and AX-E0213 (type arguments). Clarified meanings of E0001, E0002, E0003, E0103, E0105, E0204, E0206, E0208, E0212, E0301, E0403, R0001.
- New normative section **Order**: exactly one diagnostic; 6 phases; selection rule inside each phase; type-phase walk order and node for each kind of mismatch; runtime vs compile errors (F3).
- `node_id` is `null` only before an AST exists.

## EXAMPLES
- `01_hello.axg`: version `"0.5.1"` (the content is otherwise unchanged and still canonical).
- New valid: `17_numbers_edge` (minimum Int, parse_int/parse_float corner cases, NaN, `-0.0`, `split("")`) and `18_comments` (attachment cases); `.out` recomputed in Python.
- New error programs e19–e28: two-error file (E0002), `Entry(...)` (E0103), `Array[Int, String]` (E0213), `1e309` (E0005), record with map `==` (E0208), lone CR (E0001), field access on an unknown type (E0204), Float pattern (E0002), `abs(MIN)` (R0001), `9223372036854775808` (E0003).

## checks/
- `ref_parser.py`: new throwaway parser for 0.5.1 that builds graph-shaped ASTs, implements the syntax phase (E0001–E0005) and comment attachment. Replaces `grammar_checker_throwaway.py` in `run_checks.py` (the old file is kept for comparison).
- `graph_check.py`: reads the node table **from GRAPH_IR.md** and does to_graph / validate / from_graph.
- `conformance_0009.py`: 107 cases (syntax, graph round-trip and negative schema, comments, prelude table, doc presence); `--target` runs them on another spec folder.
- `prelude_ref.py`: Python reference for parse_int, parse_float, float_to_string, sqrt, abs, split (33 vectors).
- `outputs_0051_check.py`: expected outputs of examples 17 and 18.
- `repro_0009.py` + `REPRODUCTION_0009.md`: the findings reproduced on 0.5.

## After Phillip's approval (2026-12-31 13:17, conditions)
- DIAGNOSTICS §Order: principles — a program may have many errors, one diagnostic per failed compilation, selection is a function of the program, explicit traversal rule (canonical pre-order, tie → smaller code), 4 more worked examples. SPEC §14 wording.
- GRAPH_IR: version split stated (family Axiom 0.5, spec 0.5.1, Graph IR 0.5.1); new §9 compatibility and deterministic 0.5.0 → 0.5.1 migration; AX-E0503 message names it.
- New `PYTHON_BASELINE_DOC.md` (Python 3.12, stdlib only) + `BASELINE_PARITY_CHECKLIST.md`.
- New checks: `conformance_conditions.py` (28 cases), `graph_migrate.py` (11 checks); both run from `run_checks.py`.
- Fix in author tooling: `ref_parser.py` now reports a later lexical error only if no parse error comes before it.
