# Axiom 0.5.0 — Diagnostics

Every error has a stable code. A code's meaning never changes between versions; retired codes are not reused. Messages may be reworded; codes and JSON field names may not.

## Code ranges

| Range | Phase |
|---|---|
| `AX-E0001`–`E0099` | lexing and parsing |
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
| AX-E0001 | unexpected character or unterminated string/escape | `let s = "abc;` |
| AX-E0002 | unexpected token (includes chained comparison) | `a < b < c` |
| AX-E0003 | `Int` literal out of 64-bit range | `9223372036854775808` |
| AX-E0004 | invalid escape sequence or code point | `"\q"`, `"\u{110000}"` |
| AX-E0101 | duplicate or reserved type, constructor, function, or test name | two `fn f` |
| AX-E0102 | shadowing a name already in scope | `let n = 1; let n = 2;` |
| AX-E0103 | undefined name | `prnt("x")` |
| AX-E0104 | wrong number of arguments | `add(1)` |
| AX-E0105 | method-call syntax on a value | `xs.length()` |
| AX-E0106 | unknown field or module member | `p.z`, `tensor.foo` |
| AX-E0107 | missing or invalid `main` signature | `fn main() -> Int !io` |
| AX-E0201 | type mismatch | `1 + 1.0` |
| AX-E0202 | operator not defined for type | `"a" * 2`, `1.5 % 2.0` |
| AX-E0203 | missing parameter or return annotation on a top-level function | `fn f(x) -> Int { x }` |
| AX-E0204 | type cannot be inferred | `let xs = [];` unused |
| AX-E0205 | calling a non-function | `5(1)` |
| AX-E0206 | record construction: missing, extra, or out-of-order field; named arguments to a non-record | `Point(y: 1.0, x: 2.0)` |
| AX-E0207 | expression statement is not `Unit` | `1 + 2;` |
| AX-E0208 | equality/ordering not defined for type | `f == g` |
| AX-E0209 | invalid use of `?` | `?` on `Option` in a `Result` function |
| AX-E0210 | branches of `if` or arms of `match` have different types | branches `1` and `"a"` |
| AX-E0211 | `for` over a non-array | `for c in "abc" fold ...` |
| AX-E0212 | `Map` key type is not `Int` or `String` | `Map[Float, Int]` |
| AX-E0301 | pure function or lambda calls an `!io` function | `fn f() -> Unit { print("x") }` |
| AX-E0302 | `!io` function used as a value | `map(xs, log)` with `log` marked `!io` |
| AX-E0401 | non-exhaustive `match` (message lists one missing case) | missing `None` |
| AX-E0402 | unreachable `match` arm | arm after `_` |
| AX-E0403 | invalid pattern (wrong field count, Float literal, unknown constructor) | `Circle(a, b)` |
| AX-E0501 | graph JSON is not valid JSON or fails the schema | missing `"kind"` |
| AX-E0502 | duplicate node id, unknown reference, or node referenced twice (graph must be a tree) | — |
| AX-E0503 | unsupported `axiom_graph` version | `"0.4"` |
| AX-E0601 | tensor shape contradiction known at compile time | `matmul` of `[2,3]` and `[2,3]` |

## Runtime codes (exit code 1)

| Code | Meaning |
|---|---|
| AX-R0001 | `Int` overflow |
| AX-R0002 | `Int` division or remainder by zero |
| AX-R0003 | `panic(msg)` called |
| AX-R0004 | `assert` failed |
| AX-R0005 | stack exhausted (non-tail recursion too deep) |
| AX-R0006 | `truncate` of NaN, infinity, or out-of-range value |
| AX-R0007 | tensor shape guard failed at runtime |
| AX-R0008 | standard input is not valid UTF-8 |
| AX-R0009 | invalid argument to a built-in (for example empty `split` separator) |

## Formats

Text (default), one line per diagnostic, then an optional source excerpt:

```
main.ax:3:15: error AX-E0201 [n17]: type mismatch: expected Int, found Float
```

JSON (`--json`): one JSON object per line (JSON Lines), keys in this order:

```json
{"code":"AX-E0201","severity":"error","message":"type mismatch: expected Int, found Float","file":"main.ax","node_id":17,"span":{"start":{"line":3,"col":15},"end":{"line":3,"col":18}},"expected":"Int","actual":"Float","hint":null}
```

- `severity` is `"error"` in 0.5.0 (there are no warnings).
- `node_id` is the canonical node id (`GRAPH_IR.md` §2) of the smallest AST node the error is about; `null` for lexing errors and for runtime errors outside any node.
- `line` and `col` are 1-based; `col` counts Unicode code points. For graph input `span` is `null` and `node_id` uses the ids of the submitted graph.
- `expected`/`actual` are type or token strings, or `null`.
- `hint` is present only when the fix is certain (for example AX-E0105: `"use length(xs)"`); otherwise `null`.
- Order: diagnostics are sorted by `span.start`, then by code. A compiler may stop after the first error in a phase but MUST report the first one deterministically.
- Runtime errors use the same object with `"severity":"error"` and the `node_id` of the expression that failed.
