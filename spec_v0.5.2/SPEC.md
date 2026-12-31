# Axiom 0.5 — Core Language Specification (revision 0.5.2 draft)

Status: 0.5.2 approved by Phillip 2026-12-31 15:42 (answers audit 0012; no language change); 0.5.1 approved 2026-12-31 (answers audit 0009); 0.5.0 design approved 2026-12-30. Grammar: `GRAMMAR.ebnf`. Graph form and formatting: `GRAPH_IR.md`. Error codes: `DIAGNOSTICS.md`. "MUST" marks a rule an implementation enforces; violating programs are rejected with the cited code.

## 1. Programs and lexical rules

- Source is UTF-8 text with extension `.ax`. A line ends with LF or CRLF; a CR not followed by LF is AX-E0001. Newlines and indentation have no meaning; blocks use `{ }` and statements end with `;`.
- Comments: `//` to the end of the line. No block comments. `GRAPH_IR.md` §5 says where comments are kept.
- Identifiers are ASCII. `lower_name` (`[a-z_][A-Za-z0-9_]*`) names values, functions, fields, parameters. `UpperName` (`[A-Z][A-Za-z0-9]*`) names types and constructors. `_` alone is the wildcard. Tokens are read by longest match: `iffy` is a name, not `if` + `fy`.
- Keywords: `fn type let if else match for in fold test true false with io`. The name `tensor` is reserved for the module.
- Literals:
  - `Int`: decimal digits, no leading zeros except `0` (AX-E0001). Negative numbers use unary `-`. A literal MUST be at most 9223372036854775807 (AX-E0003). Only exception: 9223372036854775808 directly under unary `-` (parentheses allowed) is the minimum `Int`, `-9223372036854775808`.
  - `Float`: `1.5`, `0.25`, `2.0e10`, `1e-05`. Digits are required on both sides of `.`. The value is the nearest binary64 (ties to even); a literal that rounds to infinity is AX-E0005; a tiny one may round to `0.0`. There are no `inf`/`nan` literals.
  - `String`: `"..."` with escapes `\"` `\\` `\n` `\t` `\r` `\u{1F600}`. No interpolation.
  - `Bool`: `true`, `false`. `Unit`: `()`.
- A program is a set of top-level items in any order: `type` declarations, `fn` declarations, and `test` blocks. All top-level names are visible everywhere (mutual recursion is allowed).

## 2. Types

| Type | Meaning |
|---|---|
| `Int` | signed 64-bit integer; overflow is a runtime error, never wraps |
| `Float` | IEEE-754 binary64 |
| `Bool`, `String`, `Unit` | `String` is immutable Unicode text |
| `Array[T]` | immutable sequence, indexed from 0 |
| `Option[T]` | built-in union `Some(T) \| None` |
| `Result[T, E]` | built-in union `Ok(T) \| Err(E)` |
| `Map[K, V]` | immutable map; `K` MUST be `Int` or `String` (AX-E0212); iterates in insertion order |
| `Entry[K, V]` | built-in record `{ key: K, value: V }` returned by `map_entries`; read `e.key`, `e.value`. Users cannot construct it (`Entry(...)` is AX-E0103) |
| `(A, B) -> R` | pure function type; `() -> R` takes no arguments |
| `Tensor[d1, ..., dk]` | float64 tensor from module `tensor` (§11) |
| user records and unions | §3 |

Rules:
- No `null`, no implicit conversion. `1 + 1.0` is an error (AX-E0201); write `to_float(1) + 1.0`.
- Users cannot declare type parameters. Generic behaviour exists only in built-in types and built-in functions. Type arguments: `Array`, `Option` take 1; `Result`, `Map`, `Entry` take 2; `Tensor` takes one or more dimensions; every other type takes none (AX-E0213).
- Static typing with inference. Top-level `fn` declarations MUST annotate every parameter and the return type (AX-E0203). Inside bodies, types of `let` bindings and lambda parameters are inferred; annotation is optional (`let n: Int = 0;`).
- Inference is local to one top-level function and monomorphic: every local binding has exactly one type. It runs in evaluation order. A type not yet known (from `[]`, `map_empty()`, `panic`, or an unannotated lambda parameter) may be fixed by a later use in the same function: `let xs = []; let ys = push(xs, 1);` makes `xs: Array[Int]`. A lambda passed to a function gets its parameter types from that function's signature, so `map(xs, fn(e) { e.key })` works. A field access or `with` needs the record type known at that point (AX-E0204; annotate the binding). A type still unknown at the end of the function is AX-E0204 (an unused `[]`, `let x = panic("no");`).

## 3. Declarations

```
type Point = { x: Float, y: Float }
type Shape = Circle(r: Float) | Rect(w: Float, h: Float) | Empty
```

- A record type has one or more named fields. Construct with named arguments in declaration order: `Point(x: 1.0, y: 2.0)` (AX-E0206 if fields are missing, extra, or out of order). Read with `p.x`. Copy with changes: `p with (y: 5.0)`.
- A union type lists variants separated by `|`. A variant has zero or more named fields. Construct positionally: `Circle(1.0)`, `Rect(2.0, 3.0)`; a zero-field variant is written without parentheses: `Empty`. Union fields are only accessed by `match`.
- Unions may be recursive: `type IntList = Nil | Cons(head: Int, tail: IntList)`.
- Type and constructor names MUST be unique in the program and MUST NOT reuse built-in names (`Int Float Bool String Unit Array Map Entry Option Result Tensor Some None Ok Err`) (AX-E0101).

## 4. Functions

```
fn add(a: Int, b: Int) -> Int {
  a + b
}

fn main() -> Unit !io {
  print(int_to_string(add(2, 3)))
}
```

- Call: `f(a, b)`. Arguments are evaluated left to right, then the call happens (strict evaluation).
- Lambdas: `fn(x) { x + 1 }` or `fn(x: Int) -> Int { x + 1 }`. A lambda captures the values of variables in scope (closures). Lambdas cannot refer to themselves; use a top-level function for recursion.
- A pure top-level or built-in function name can be used as a value: `map(xs, double)`, `map(xs, int_to_string)`.
- There are no methods. `xs.length()` is an error (AX-E0105); write `length(xs)`.
- Calls in tail position MUST NOT grow the stack. A call is in tail position if it is the final expression of the function body, or the final expression of an `if` branch, `match` arm, or arm block that is itself in tail position. A call under `?`, an operator, or another call (`f(x)?`, `1 + f(x)`) is not in tail position. Implementations MUST support at least 10,000 nested non-tail calls; deeper recursion stops with AX-R0005.

## 5. Blocks, bindings, names

A block is `{ statement* expression }`. Its value is the final expression, which is required: end a `Unit` block with a `Unit` call or `()`.

- `let name = expr;` or `let name: Type = expr;` binds an immutable value. `let _ = expr;` evaluates and discards.
- `expr;` is an expression statement; `expr` MUST have type `Unit` (AX-E0207). Use `let _ = ...;` to discard other values.
- There is no assignment and no mutable variable.
- Shadowing is not allowed: a local name MUST NOT repeat a name already in scope, including parameters and top-level functions (AX-E0102).
- Every name MUST be defined (AX-E0103).

## 6. Expressions and operators

Precedence, highest first:

| Level | Operators | Notes |
|---|---|---|
| 1 | `f(...)`, `e.field`, `e?`, `e with (...)` | postfix, left to right |
| 2 | unary `-`, `!` | |
| 3 | `*` `/` `%` | left associative |
| 4 | `+` `-` `++` | left associative |
| 5 | `==` `!=` `<` `<=` `>` `>=` | non-associative: `a < b < c` is AX-E0002 |
| 6 | `&&` | short-circuit |
| 7 | `\|\|` | short-circuit |

- `+ - * /` require both operands of the same type, `Int` or `Float`. `%` is `Int` only.
- `Int` division truncates toward zero; `%` takes the sign of the left operand. Division or remainder by zero is AX-R0002. Overflow is AX-R0001, including `-x` and `x / -1` for the minimum `Int` (`x % -1` is `0`).
- `Float` follows IEEE-754 binary64, round to nearest even: `1.0 / 0.0` is infinity, `0.0 / 0.0` is NaN; never a runtime error. `-0.0` exists. Float `==` is IEEE: NaN is not equal to anything, itself included (also inside arrays and records), and `0.0 == -0.0`. `<`, `<=`, `>`, `>=` with NaN are `false`.
- `++` concatenates two `String`s or two `Array[T]`s.
- `==`/`!=` compare by structure. Allowed for `Int Float Bool String Unit` and arrays, options, results, records and unions built only from these. Not allowed for functions, tensors, or maps, or for anything containing them, such as a record with a `Map` field (AX-E0208).
- `< <= > >=` are allowed for `Int`, `Float`, and `String` (Unicode code point order).
- `!`, `&&`, `||` take `Bool`.
- `[a, b, c]` builds an `Array`; all elements have one type. `[]` needs a type from context.
- `(e)` groups.

## 7. Control flow

**if** is an expression. Both branches are blocks, `else` is required, and both branches have the same type:

```
let sign = if n < 0 {
  -1
} else if n == 0 {
  0
} else {
  1
};
```

**match** checks patterns top to bottom. Every arm ends with `,`.

```
match s {
  Circle(r) => 3.141592653589793 * r * r,
  Rect(w, h) => w * h,
  Empty => 0.0,
}
```

- Patterns: `_`; a `lower_name` binding; a literal (`Int`, negative `Int`, `String`, `true`, `false`, `()`); a constructor with one sub-pattern per field (`Cons(x, _)`, `Some(Ok(n))`). Float literals are not patterns (syntax error, AX-E0002).
- A match MUST be exhaustive (AX-E0401). An arm that can never match is an error (AX-E0402).
- An arm body is an expression or a block (`Some(x) => { print(x); 1 },`). All arm bodies have the same type.

**for … fold** is the only loop:

```
let total = for x in xs fold acc = 0 {
  acc + x
};
```

- `xs` MUST be an `Array[T]`; `x` has type `T`. `acc` starts as the initial value; each iteration's body value becomes the next `acc`; the result is the final `acc`. Elements are visited from index 0 upward. An empty array gives the initial value.
- Use `range(a, b)` for integers `a` to `b - 1`.
- There is no `break`. To stop early, return from the enclosing function with `?` (§8; it leaves the whole function, not only the loop) or use a recursive function.

## 8. Errors without exceptions

- Expected failures are values: `Result[T, E]` or `Option[T]`.
- Postfix `?`: inside a function (top-level or lambda) whose declared or inferred return type is `Result[R, E]`, `e?` with `e: Result[T, E]` gives the `T` inside `Ok`, or immediately returns `Err(err)` from that function. Likewise for `Option`: `None` returns `None`. The error types MUST match exactly and `Result`/`Option` MUST NOT be mixed (AX-E0209). `?` is not allowed in `test` blocks or in a `main` returning `Unit` (AX-E0209).
- Unrecoverable failures stop the program with a runtime code (AX-R…): overflow, division by zero, `panic(msg)`, failed `assert`, stack exhaustion, failed tensor shape check. They cannot be caught.

## 9. Effects and I/O

- A function marked `!io` after its return type may call I/O functions and other `!io` functions. Unmarked functions and all lambdas are pure; calling an `!io` function from them is AX-E0301. An `!io` function cannot be used as a value (AX-E0302).
- `fn main() -> Unit !io` or `fn main() -> Result[Unit, String] !io` is the entry point; `axiom run` requires it (AX-E0107). Files without `main` can still be checked and tested. If `main` returns `Err(msg)`, `msg` is written to standard error and the exit code is 1.
- There is no file, network, clock, randomness, or environment access. Programs are deterministic: the same source and same standard input give byte-identical output.

## 10. Built-in functions (prelude)

`T`, `U`, `E` below are placeholders filled in by inference; users cannot write them.

I/O (`!io`):
- `print(s: String) -> Unit` — writes `s` and `"\n"` to standard output.
- `read_line() -> Option[String]` — next line without its line ending, or `None` at end of input. Both LF and CRLF end a line; the line ending is never part of the result.
- `read_lines() -> Array[String]` — all remaining lines, without line endings (LF or CRLF, as for `read_line`); a final line ending does not add an empty line.
- `read_all() -> String` — all remaining input.

Conversion:
- `int_to_string(n: Int) -> String`, `bool_to_string(b: Bool) -> String`
- `float_to_string(x: Float) -> String` — the same text as Python's `repr` for floats: the shortest digit string that reads back to the same value (if several, the closest one). If the decimal exponent is below -4 or at least 16 it uses exponent form with a sign and at least two exponent digits (`1e+20`, `1.5e-07`); otherwise fixed form with at least one digit after `.` (`1.0`, `0.0001`, `1000000000000000.0`; but `1e16` prints `1e+16`). Special values: `-0.0`, `inf`, `-inf`, and `nan` for every NaN.
- `to_float(n: Int) -> Float` — nearest Float, ties to even.
- `truncate(x: Float) -> Int` — toward zero; non-finite or out of range is AX-R0006.
- `parse_int(s: String) -> Result[Int, String]` — the whole string MUST be an optional `-` and one or more ASCII digits; leading zeros are allowed (`"007"` gives 7, `"-0"` gives 0). No spaces, `+`, or `_`; call `trim` first. Errors: `Err("invalid Int")`, or `Err("Int out of range")` outside -9223372036854775808..9223372036854775807.
- `parse_float(s: String) -> Result[Float, String]` — the whole string MUST be an optional `-` and then digits, optionally followed by `.` and digits, optionally followed by an exponent (`"2"`, `"02.50"`, `"1e-3"`), or exactly `inf`, `-inf`, `nan`. Rounded like a literal. Errors: `Err("invalid Float")`, or `Err("Float out of range")` if a finite spelling rounds to infinity. `parse_float(float_to_string(x))` gives back `x` (any NaN for `nan`).

Numbers: `abs(n: Int) -> Int` (`abs` of the minimum `Int` is AX-R0001), `min(a: Int, b: Int) -> Int`, `max(a: Int, b: Int) -> Int`, `sqrt(x: Float) -> Float` (IEEE: `sqrt(-1.0)` is NaN, `sqrt(-0.0)` is `-0.0`; never a runtime error).

Strings (positions count Unicode code points):
- `string_length(s) -> Int`, `chars(s) -> Array[String]`
- `split(s, sep) -> Array[String]` — `n` separators give `n + 1` parts, so `split("", ",")` is `[""]` and `split("a,,b", ",")` is `["a", "", "b"]` (`sep` MUST NOT be empty, else AX-R0009); `join(parts: Array[String], sep) -> String`; `join(split(s, sep), sep) == s`
- `trim(s)`, `to_upper(s)`, `to_lower(s)` (ASCII letters only) `-> String`
- `contains(s, part)`, `starts_with(s, part)`, `ends_with(s, part)` `-> Bool`

Arrays:
- `length(xs: Array[T]) -> Int`
- `get(xs: Array[T], i: Int) -> Option[T]` — `None` if `i` is out of range. There is no `xs[i]` syntax.
- `push(xs: Array[T], x: T) -> Array[T]` — a new array with `x` appended.
- `slice(xs: Array[T], start: Int, end: Int) -> Array[T]` — indices clamped to `0..length`; empty if `start >= end`.
- `reverse(xs) -> Array[T]`, `range(a: Int, b: Int) -> Array[Int]`
- `map(xs: Array[T], f: (T) -> U) -> Array[U]`, `filter(xs: Array[T], f: (T) -> Bool) -> Array[T]`
- `sort(xs: Array[T], less: (T, T) -> Bool) -> Array[T]` — stable.

Maps (`K` is `Int` or `String`; keys are equal when their values are equal, `String`s by exact code points with no normalization; every operation returns a new map and never changes its input):
- `map_empty() -> Map[K, V]` — `K` and `V` come from context (AX-E0204 if they cannot be inferred).
- `map_put(m: Map[K, V], k: K, v: V) -> Map[K, V]` — adds `k`, or replaces its value; a replaced key keeps its original position.
- `map_get(m: Map[K, V], k: K) -> Option[V]`
- `map_remove(m: Map[K, V], k: K) -> Map[K, V]` — unchanged if `k` is absent. A key added again after removal goes to the end.
- `map_size(m) -> Int`, `map_keys(m) -> Array[K]`, `map_entries(m) -> Array[Entry[K, V]]` — in insertion order.

Option: `unwrap_or(o: Option[T], default: T) -> T`.

Failure: `panic(msg: String) -> T` (never returns; AX-R0003), `assert(c: Bool) -> Unit` (AX-R0004 if false).

## 11. Module `tensor` (provisional; full rules in milestone M3)

- `Tensor[d1, ..., dk]` holds float64 values. Each dimension is an `Int` literal or a dimension variable (an `UpperName` that is not a type name, AX-E0213, used only inside one top-level signature, for example `fn f(a: Tensor[N, 3]) -> Tensor[N, 3]`).
- Functions: `tensor.add(a, b)` and `tensor.mul(a, b)` (elementwise, NumPy broadcasting), `tensor.matmul(a, b)` (rank 2), `tensor.from_rows(rows: Array[Array[Float]]) -> Result[Tensor[R, C], String]`, `tensor.to_rows(t) -> Array[Array[Float]]`, `tensor.shape(t) -> Array[Int]`.
- Shapes are checked by the shape solver from the audited 0.4 core. A shape contradiction known at compile time is AX-E0601. A condition that depends on runtime sizes becomes a runtime guard; failure is AX-R0007.

## 12. Tests

```
test "area of unit square" {
  assert(area(Rect(1.0, 1.0)) == 1.0)
}
```

- A `test` block has a unique string name and a block body of type `Unit`. Tests are pure.
- `axiom test` runs every test in source order and prints one line per test, `PASS <name>` or `FAIL <name> <code>`, then `<p> passed, <f> failed`. The exit code is 0 if all pass, otherwise 1. A failing test does not stop later tests.

## 13. Evaluation order and determinism

- Strict, left to right: operands, arguments, record fields (in source order), array elements, then statements in order. In `e with (f: a, g: b)`, `e` first, then `a`, then `b`. Only `&&`, `||`, `if`, and `match` skip evaluation.
- The output of `print`, the exit code, and every diagnostic MUST be identical across runs for the same source and input.

## 14. Exit codes

`0` success · `1` runtime error or `main` returned `Err` · `2` compile-time error (parse, name, type, effect, pattern, graph). A program may contain several errors, but a failed compilation reports exactly one diagnostic, selected deterministically by the phase order (syntax, names, types, effects, match analysis, tensor shapes) and the traversal rule in `DIAGNOSTICS.md`; fixing it may reveal the next. Diagnostics go to standard error, as text or as JSON with `--json`.
