# RESPONSE 0009 — independent spec audit (M0)

**Target:** `spec_v0.5/` in snapshot `c7f02923fd97ed361cc6ab56d59e1147fc486d3f` (ZIP checkout, HEAD verified).
**Overall: NO-GO for M1 as a normative implementation target.** The design is promising, but the numeric literal, graph-schema and diagnostic-selection gaps can make two conforming implementations disagree. No edits to spec files.

## Reproduction

**EXPERIMENT:** `cd spec_v0.5 && python3 checks/run_checks.py` → exit 0, `ALL CHECKS PASSED`. This reproduces the author's checks, not an independent semantic implementation. I inspected SPEC, EBNF, GRAPH_IR, DIAGNOSTICS, example list and check driver. I did **not** independently execute all 16 programs, typecheck all examples, or validate all 18 expected diagnostic codes against an independent checker. Do not read the green check as proof of C2/C3.

## Claims

| Claim | Verdict | Evidence / limit |
|---|---|---|
| C1 grammar LL(2), no backtracking | PARTIAL | Expression precedence and delimiter rules are plausible, but literal EBNF is not LL(2): `block = "{" {statement} expr "}"`, `statement = let_stmt | expr ";"` (GRAMMAR 49–50). For `{ f(a,b,c); () }` versus `{ f(a,b,c) }`, the shared prefix is arbitrarily long before the parser knows statement vs final expression. A parser can parse the expression once then inspect the next token (as the grammar comment says); that is a deterministic left-factored procedure, not proof that the written EBNF is LL(2). Also specify maximal-munch keyword boundaries. |
| C2 cross-document agreement | REFUTED | GRAPH 29–30 makes Param.type and Fn.ret mandatory children while grammar accepts missing annotations to diagnose E0203; GRAPH 33 has only integer TDim, while SPEC §11 allows upper-name dimension variables. No schema encoding is specified for a variable dimension. Minimal `fn f(a: Tensor[N, 3]) -> Tensor[N, 3] { a }`. |
| C3 examples type/output | PARTIAL | Author check reproduced; no independent full type/output evaluation. Map output check is also author-written. Spot inspection is not enough to mark reproduced. |
| C4 deterministic independent implementations | REFUTED | See F1–F5 below: signed minimum, float parsing/printing, sqrt domain, comments, diagnostic precedence. |
| C5 map design | PARTIAL | Replace position and remove/reinsert are explicitly specified. Seven operations cover basic counting/grouping; not evidence of sufficiency for all common tasks. No map equality is consistent with structural equality restriction. Missing explicit rule for construction/access of built-in Entry, and no direct independent execution. |
| C6 fairness | PARTIAL | No obvious silent Axiom advantage from the listed restrictions; no generics/fold/no shadowing/no indexing all impose visible costs. But fairness is an empirical property: task set and harness not frozen here. The no-index/no interpolation/no generics constraints can disproportionately cost Axiom. Python docs and diagnostic asymmetry must be audited separately. |
| C7 AI-writability | PARTIAL | No trial requested or run. High-risk: type inference from later use, empty arrays/maps, `?` in lambdas, named record arguments, mandatory final Unit expression, fold accumulator, nested match and tail-position definition. SPEC alone omits graph and diagnostics detail; do not call it sufficient for error-code-perfect output. |

## Findings

### HIGH F1 — signed Int minimum is not expressible under the stated literal rule

**FACT:** SPEC 12 and GRAMMAR token rule: Int is unsigned decimal token, must fit signed 64-bit; negative is unary minus. DIAGNOSTICS E0003 rejects positive 9223372036854775808. Therefore the source literal `-9223372036854775808` has an out-of-range positive operand. SPEC 171's `parse_int` says optional minus followed by a literal from §1, so it is unclear whether the minimum parses or returns Err.

**Counterexample:**
```axiom
fn f() -> Int { -9223372036854775808 }
```
Specify a lexical/syntactic exception for exactly the magnitude 2^63 after unary minus, or define signed literal checking as a whole. Specify parse_int independently, including -0 and leading zeros. Test both min and max plus one outside each.

### HIGH F2 — graph cannot encode all accepted source ASTs

**FACT:** EBNF 44–45 accepts only type or integer type args, but upper_name is a type; SPEC §11 treats it as dimension variable. GRAPH 33 gives TDim only integer value, no explicit tagged variable representation. GRAPH 29–30 requires child IDs for Param.type and Fn.ret, while grammar explicitly accepts absent annotations for diagnostic E0203. Also the graph table does not say whether nullable fields are omitted or explicitly null consistently; Let/Lambda do, Fn/Param do not.

**Counterexample:** `fn f(x) { x }` must parse to an AST to issue E0203; there is no specified graph form for that AST. `fn f(a: Tensor[N, 3]) -> Tensor[N, 3] { a }` needs a tagged dimension variable.

Fix graph schema with explicit nullable fields, a TDimVar node (or tagged value), and schema-level arity/child-kind constraints. Include round-trip tests for invalid-but-parseable ASTs or explicitly exclude them and specify how graph diagnostics work.

### HIGH F3 — diagnostics order is not fully determined

DIAGNOSTICS 88: sorted by source span then code, but permits stopping after first error *in a phase*. It does not specify phase order, whether a later parse error suppresses an earlier name error, or how graph errors with null spans are ordered. Example:
```axiom
fn f() -> Int { missing + 1 }
fn g() -> Int { 1 + }
```
A parse-first compiler reports E0002 at g; a compiler recovering and reporting all then sorting can report E0103 at f. Both can claim compliance. Define a normative phase order and exact policy (e.g. lex/parse whole file first, then resolve, then type/effect, first source-order diagnostic in first failing phase; graph validation before semantic checks). Clarify runtime errors versus multiple compile diagnostics.

### MEDIUM F4 — float parser, printer and sqrt domain

SPEC 168 says float_to_string emits `inf`, `-inf`, `nan`; 171 says parse_float accepts only optional minus plus source literal. Source grammar does not include inf/nan. Thus print/parse round-trip for non-finite values is false unless explicitly excluded. Signed zero and NaN payload/sign equality are also unspecified. `sqrt(-1.0)` has no domain rule: IEEE sqrt gives NaN, Python math.sqrt raises, both consistent with a bare signature. `abs(MIN_INT)` must be R0001 but should be explicit.

Specify decimal-to-binary rounding, overflow/underflow, acceptance of inf/nan, canonical NaN, negative zero spelling and sqrt behavior. Test `1e309`, `1e-9999`, `-0.0`, `sqrt(-1.0)`.

### MEDIUM F5 — comment attachment is not deterministic

GRAMMAR 21 says comments stop at LF, whereas SPEC 8 says end of line and whitespace includes CR. A CR-only line ending makes the grammar comment swallow following source. GRAPH 63 moves comments to nearest enclosing eligible node but does not define nearest for comments between two sibling nodes, after final expression, before closing brace, or at EOF. Exact comment round-trip (GRAPH 70) cannot be implemented consistently without an attachment algorithm.

Specify LF/CRLF/CR policy, trailing comments and EOF comments. Example:
```axiom
fn f() -> Int {
  1 // tail
}
```
Where is the comment attached? Include a canonicalization rule and tests for blank lines, nested arms and closing braces.

### MEDIUM F6 — Entry construction and generic built-in type rules

SPEC 29 calls Entry a built-in record; SPEC 46–50 says records construct with named arguments and users cannot reuse built-in names. It never states whether `Entry(key: "x", value: 1)` is legal or reserved to map_entries. Map generic key constraints on inferred types also need explicit diagnostic precedence. State Entry constructor visibility and arity of every built-in generic type; EBNF accepts `Array[Int,String]` and `Int[1]` with no explicit assigned diagnostic.

### LOW F7 — tail calls and evaluation order

SPEC 68 excludes a call under `?` from tail position by omission; SPEC §7 says leave loop early with `?` or recursion, but `?` returns from function, not loop. State that `f(x)?` is not a tail call (unless implementing an explicit result-propagating tail call optimization). Clarify order of named record arguments, update target vs update expressions, and whether map key comparison uses exact string equality.

## Attack point notes

- Minus across lines: author test confirms binary parse. No independent parser run.
- if in args / nested match / with / postfix ?: grammar appears compositional; not independently fuzzed.
- Empty [] and map_empty later inference: SPEC says local monomorphic inference, but no algorithm or forward-constraint scope. Add examples where annotation appears only in later call.
- panic as any type: declared never returns; should define bottom-like unification and diagnostic for `let x = panic("x")` with unconstrained type.
- equality recursively containing map: SPEC §6 excludes records/unions containing map; example should be added.
- Graph comments and malformed child kinds need negative examples. Graph tree restriction itself is coherent with effect order, but source AST graph is not the same as optimized CSE IR.
- Missing prelude: stdin tasks lack whitespace tokenization, safe parse list, generic show, array enumeration/zip, sum/product. This is not a correctness blocker; record token/effort cost in benchmark rather than silently adding Python conveniences.

## Required before M1

1. Resolve F1–F5 normatively and add counterexample tests.
2. Define graph JSON schema (nullable fields, dimension variables, node child types, malformed precedence).
3. Specify phase/error ordering, source encoding and newline normalization, float conversion/printing and sqrt.
4. Add a small independent grammar conformance suite not importing the throwaway parser; test canonical graph and comments.
5. Keep SPEC-only prompt experiment separate from claims of deterministic conformance.

**Decision:** NO-GO for freezing spec as M1 target. The author checks are reproducible but do not establish independent semantic agreement. No claim of implementation bug; findings are specification contradictions/omissions. 
