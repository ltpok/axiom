# Axiom 0.5.1 — Diagnostics

Status: 0.5.1, approved by Phillip 2026-12-31 13:17 (answers audit 0009 F3; adds AX-E0005, AX-E0213). Every error has a stable code. A code's meaning never changes between versions; retired codes are not reused. Messages may be reworded; codes and JSON field names may not.

## Code ranges

| Range | Area |
|---|---|
| `AX-E0001`–`E0099` | lexing, parsing, literals |
| `AX-E0100`–`E0199` | names and declarations |
| `AX-E0200`–`E0299` | types |
| `AX-E0300`–`E0399` | effects |
| `AX-E0400`–`E0499` | patterns and `match` |
| `AX-E0500`–`E0599` | graph JSON form |
| `AX-E0600`–`E0699` | tensor shapes (compile time) |
| `AX-R0001`–`R0099` | runtime errors (stop the program, exit code 1) |

## Compile-time codes (exit code 2)

| Code | Meaning | Example |
|---|---|---|
| AX-E0001 | malformed token: unexpected character, unterminated string/escape, lone CR, leading zero in an `Int`, `_` in an `UpperName` | `let s = "abc;` |
| AX-E0002 | unexpected token (includes chained comparison and a Float literal pattern) | `a < b < c` |
| AX-E0003 | `Int` literal out of range (only `-9223372036854775808` may use magnitude 2^63) | `9223372036854775808` |
| AX-E0004 | invalid escape sequence or code point | `"\q"`, `"\u{110000}"`, `"\u{D800}"` |
| AX-E0005 | `Float` literal rounds to infinity | `1e309` |
| AX-E0101 | duplicate or reserved type, constructor, function, or test name | two `fn f` |
| AX-E0102 | shadowing a name already in scope | `let n = 1; let n = 2;` |
| AX-E0103 | undefined name (value, function, type, or constructor; includes `Entry(...)`) | `prnt("x")` |
| AX-E0104 | wrong number of arguments | `add(1)` |
| AX-E0105 | method-call syntax: a call whose callee is a field access (except `tensor.…`) | `xs.length()` |
| AX-E0106 | unknown field or module member | `p.z`, `tensor.foo` |
| AX-E0107 | missing (for `axiom run`) or invalid `main` signature | `fn main() -> Int !io` |
| AX-E0201 | type mismatch | `1 + 1.0` |
| AX-E0202 | operator not defined for type | `"a" * 2`, `1.5 % 2.0` |
| AX-E0203 | missing parameter or return annotation on a top-level function | `fn f(x) -> Int { x }` |
| AX-E0204 | type cannot be inferred (unresolved at end of body, or needed before it is known) | `let xs = [];` unused |
| AX-E0205 | calling a non-function | `5(1)` |
| AX-E0206 | record construction: missing, extra, out-of-order or positional field; named arguments to a non-record | `Point(y: 1.0, x: 2.0)` |
| AX-E0207 | expression statement is not `Unit` | `1 + 2;` |
| AX-E0208 | equality/ordering not defined for type (functions, tensors, maps, and anything containing them) | `f == g` |
| AX-E0209 | invalid use of `?` | `?` on `Option` in a `Result` function |
| AX-E0210 | branches of `if` or arms of `match` have different types | branches `1` and `"a"` |
| AX-E0211 | `for` over a non-array | `for c in "abc" fold ...` |
| AX-E0212 | `Map` key type is not `Int` or `String` (written or inferred) | `Map[Float, Int]` |
| AX-E0213 | wrong number or kind of type arguments | `Array[Int, String]`, `Int[1]`, `Array[3]`, `Tensor[Int]` |
| AX-E0301 | pure function, lambda, or test calls an `!io` function | `fn f() -> Unit { print("x") }` |
| AX-E0302 | `!io` function used as a value | `map(xs, log)` with `log` marked `!io` |
| AX-E0401 | non-exhaustive `match` (message lists one missing case) | missing `None` |
| AX-E0402 | unreachable `match` arm | arm after `_` |
| AX-E0403 | invalid pattern (wrong field count, unknown or non-variant constructor, pattern of the wrong type) | `Circle(a, b)` |
| AX-E0501 | graph JSON is not valid JSON or fails the schema (`GRAPH_IR.md` §6) | missing `"kind"` |
| AX-E0502 | duplicate node id, unknown reference, or not a tree | — |
| AX-E0503 | unsupported `axiom_graph` version; for `"0.5.0"` the message names the migration (`GRAPH_IR.md` §9) | `"0.4"` |
| AX-E0601 | tensor shape contradiction known at compile time | `matmul` of `[2,3]` and `[2,3]` |

## Runtime codes (exit code 1)

| Code | Meaning |
|---|---|
| AX-R0001 | `Int` overflow (includes `abs`, unary `-` of the minimum, `/` of the minimum by `-1`) |
| AX-R0002 | `Int` division or remainder by zero |
| AX-R0003 | `panic(msg)` called |
| AX-R0004 | `assert` failed |
| AX-R0005 | stack exhausted (non-tail recursion too deep) |
| AX-R0006 | `truncate` of NaN, infinity, or out-of-range value |
| AX-R0007 | tensor shape guard failed at runtime |
| AX-R0008 | standard input is not valid UTF-8 |
| AX-R0009 | invalid argument to a built-in (for example empty `split` separator) |

## Order: which diagnostic is reported (normative)

A failed compilation reports **exactly one** diagnostic, chosen by this procedure. Text and graph input give the same code and the same canonical `node_id` (after the syntax phase, positions are compared by canonical node id, which is the same for both).

Principles (Phillip's condition, 2026-12-31):
- A program **may contain many errors**. "Exactly one" limits what one failed compilation *reports*, not how many errors a program may have. Fixing the reported error and compiling again may report the next one.
- The reported diagnostic is a function of the program alone. An implementation may find errors in any internal order (or find all of them), but it MUST report the one this procedure selects; "whichever the checker hit first" is not allowed.
- **Traversal rule.** "First in pre-order" and "smallest canonical node id" mean the same thing: canonical ids (`GRAPH_IR.md` §2) number nodes parent before children, children in §4 field order, array elements in order, items in source order. So between two nodes, the one that starts earlier in canonical text wins; an enclosing node beats a node inside it. Ties on the same node are broken by the smaller code (string order, `AX-E0101` < `AX-E0103`). Phases 1 (after parsing), 2, 3a, 4, 5 and 6 select this way; phase 3b walks the same pre-order but reports the first constraint that *fails*, which can be at a later node when a type is fixed by a later use (rules below).
- Phases are tried in the order below; a later phase is examined only if every earlier phase found nothing, so an error in an earlier phase wins even when it appears later in the file.

**Phase 1 — syntax.**
- Text: lexing and parsing are one left-to-right pass. The reported error is at the **first position where the source stops being a prefix of some valid program**: AX-E0001/AX-E0004 if that position is inside a malformed token, otherwise AX-E0002 at the first token that cannot continue. This position does not depend on the parsing method.
- Graph: the steps of `GRAPH_IR.md` §6, steps 1–4.
- Then, only if the input parsed: literal checks AX-E0003, AX-E0005, first in pre-order.

**Phase 2 — names and declarations:** AX-E0101 (at the later declaration), AX-E0102 (at the shadowing binder), AX-E0103 (at the use), AX-E0105, AX-E0106 for module members, AX-E0107. These checks do not need types; all are collected and the one with the smallest (canonical node id, code) is reported. A missing `main` (only for `axiom run`) uses node id 0.

**Phase 3 — types.** Two sub-steps; the first failure stops.
- 3a. Declared types, items in source order, pre-order: AX-E0203, AX-E0213, AX-E0212 on written types.
- 3b. Bodies of functions and tests, items in source order. Each body is walked in evaluation order (pre-order, children in `GRAPH_IR.md` §4 field order). Unification is eager: a constraint is solved as soon as the walk has the types it needs, and the **first constraint that fails** is reported. Specifically:
  - Call: callee first (AX-E0205 if not a function, then AX-E0104 for the argument count, AX-E0206 for record construction), then each argument left to right, checked against its parameter type with everything learned so far. A lambda argument gets its unannotated parameter types from the expected function type, so `map(xs, fn(e) { e.key })` knows `e`. If that expected parameter type is itself still unknown, the parameter shares that unknown (one type variable, fixed by whichever use comes first); it is never guessed. Example: in `fn f() -> Unit { let xs = []; map(xs, fn(e) { e.key }); () }`, `e` has the unknown element type of `xs`, so the report is AX-E0204 at the field access `e.key` (record type not yet known; annotate `xs`). A mismatch is AX-E0201 at the argument.
  - Operators: AX-E0202 at the operator node if the left operand's type does not allow the operator (AX-E0208 for `==`/ordering), then AX-E0201 at the right operand if it differs from the left.
  - `if`/`match`: condition or scrutinee first; AX-E0210 at the first branch or arm body whose type differs from the first one. Each arm's pattern is checked before its body (AX-E0403).
  - `let x: T = e`, function result, `for` accumulator: AX-E0201 at the value expression. Statements: AX-E0207 at the statement.
  - Field access or `with`: AX-E0204 at that node if the target's type is not yet known (annotate the binding); AX-E0106 if the record has no such field.
  - After a body is walked without error: every type still unknown is AX-E0204, and every inferred `Map` key that is not `Int`/`String` is AX-E0212, reported at the node that introduced it (`[]`, `map_empty()`, lambda parameter, `panic(...)`), first in pre-order.

**Phase 4 — effects:** AX-E0301 (at the call), AX-E0302 (at the value use). Smallest (node id, code).

**Phase 5 — match analysis:** AX-E0401 (at the `match`), AX-E0402 (at the arm). Smallest (node id, code).

**Phase 6 — tensor shapes:** AX-E0601. Smallest (node id, code).

Example: `fn f() -> Int { missing + 1 }` followed by `fn g() -> Int { 1 + }` reports AX-E0002 at `}` in `g` (phase 1 runs first), never AX-E0103.

More examples (conformance cases `MULTI_ERROR` in `checks/conformance_conditions.py`):
- `fn f() -> Int { a + b }`: both names are unknown; AX-E0103 at `a` (smaller id).
- `fn f() -> Int { zz }` then a second `fn f`: AX-E0103 at `zz` (inside item 1) beats AX-E0101 at the second `f`; the code does not matter, the position does.
- `fn f() -> Int { "s" }` then `fn g() -> Int { missing }`: AX-E0103 in `g` (phase 2) beats the earlier AX-E0201 in `f` (phase 3).
- `fn g() -> Int { let a: Int = "s"; a }` then `fn h(x) -> Int { 1 }`: AX-E0203 at `x` (phase 3a, declared types) beats AX-E0201 in `g` (3b, bodies).

Runtime: a program with any compile-time error does not run. A running program stops at its first runtime error and reports exactly one diagnostic (exit code 1); output already printed stays printed. `axiom test` reports runtime codes per test (SPEC §12).

## Formats

Text (default), one line per diagnostic, then an optional source excerpt:

```
main.ax:3:15: error AX-E0201 [n17]: type mismatch: expected Int, found Float
```

JSON (`--json`): one JSON object per line (JSON Lines), keys in this order:

```json
{"code":"AX-E0201","severity":"error","message":"type mismatch: expected Int, found Float","file":"main.ax","node_id":17,"span":{"start":{"line":3,"col":15},"end":{"line":3,"col":18}},"expected":"Int","actual":"Float","hint":null}
```

- `severity` is `"error"` in 0.5 (there are no warnings).
- `node_id` is the canonical node id (`GRAPH_IR.md` §2) of the node named in §Order; `null` for phase-1 errors before an AST exists (AX-E0001, AX-E0002, AX-E0004, AX-E0501–E0503) and for runtime errors outside any node.
- `line` and `col` are 1-based; `col` counts Unicode code points; a CRLF counts as one line ending. For graph input `span` is `null`; `node_id` is the canonical id (graph input is renumbered before semantic checks, `GRAPH_IR.md` §6), so it equals the text-input `node_id` of the same program.
- `expected`/`actual` are type or token strings, or `null`.
- `hint` is present only when the fix is certain (for example AX-E0105: `"use length(xs)"`); otherwise `null`.
