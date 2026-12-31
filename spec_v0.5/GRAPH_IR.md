# Axiom 0.5.0 — Graph JSON form, round-trip, canonical formatting

Text (`.ax`) and graph JSON (`.axg`) are two encodings of one AST. Both are first-class source: the compiler accepts either and produces the same diagnostics codes and the same program behaviour.

## 1. Document

```json
{"axiom_graph":"0.5.0","root":0,"nodes":[ ... ]}
```

- `nodes` is an array of node objects. Each has an integer `id` (unique, ≥ 0), a string `kind`, and the fields listed below. Fields that hold children hold node ids (an integer, or an array of integers).
- The graph MUST be a tree rooted at `root`: every other node is referenced exactly once, and there are no cycles (AX-E0502). Sharing is not allowed because evaluation order and effects are defined on the tree.
- Unknown fields, missing fields, wrong JSON types, and duplicate keys are AX-E0501. Strings in JSON hold names and literal text exactly as in text form (string literal values are stored decoded, not escaped).

## 2. Canonical ids

The canonical id of a node is its position in a pre-order walk of the tree (parent before children, children in the field order given in §3, array fields in array order), starting at 0 for `Program`. Text input gets canonical ids. Graph input may use any ids; diagnostics report the ids that were submitted. `axiom graph` always writes canonical ids, nodes sorted by id.

## 3. Node kinds

Children fields are marked `→`. Plain fields are JSON strings, numbers, booleans, or null.

| kind | fields |
|---|---|
| `Program` | → `items` |
| `TypeRecord` | `name`, → `fields` (FieldDecl) |
| `TypeUnion` | `name`, → `variants` (Variant) |
| `Variant` | `name`, → `fields` (FieldDecl) |
| `FieldDecl` / `Param` | `name`, → `type` |
| `Fn` | `name`, → `params`, → `ret`, `io` (bool), → `body` |
| `Test` | `name`, → `body` |
| `TNamed` | `name`, → `args` (types or `TDim`) |
| `TDim` | `value` (integer) |
| `TFn` | → `params`, → `ret` |
| `Block` | → `stmts`, → `result` |
| `Let` | `name` (`"_"` for discard), → `type` (or null), → `value` |
| `ExprStmt` | → `expr` |
| `Int` | `value` (string of decimal digits, to keep 64-bit exact) |
| `Float` | `value` (string, canonical spelling §5) |
| `String` | `value` |
| `Bool` | `value` |
| `Unit` | — |
| `Var` | `name` |
| `Ctor` | `name` (nullary constructor or constructor used as callee) |
| `Array` | → `elems` |
| `Unary` | `op` (`"-"` or `"!"`), → `operand` |
| `Binary` | `op`, → `left`, → `right` |
| `Call` | → `callee`, → `args` |
| `NamedArg` | `name`, → `value` |
| `Field` | → `target`, `name` |
| `Try` | → `operand` (the `?` operator) |
| `With` | → `target`, → `args` (NamedArg) |
| `If` | → `cond`, → `then` (Block), → `else` (Block or If) |
| `Match` | → `scrutinee`, → `arms` |
| `Arm` | → `pattern`, → `body` |
| `For` | `var`, → `iter`, `acc`, → `acc_type` (or null), → `init`, → `body` |
| `Lambda` | → `params` (LParam), → `ret` (or null), → `body` |
| `LParam` | `name`, → `type` (or null) |
| `PWild` / `PVar` | — / `name` |
| `PLit` | → `lit` (Int, Unary(-, Int), String, Bool, Unit) |
| `PCtor` | `name`, → `args` |

Every node may also carry `"comments"`: an array of strings (text after `//`, one per line) that the formatter prints on the lines before that node. Only `Fn`, `TypeRecord`, `TypeUnion`, `Test`, statement nodes (`Let`, `ExprStmt`), the block `result`, and `Arm` keep comments; comments elsewhere in text are moved to the nearest enclosing node of these kinds.

## 4. Round-trip rules

Let `parse` read text, `print` be the canonical formatter, `to_graph`/`from_graph` convert.

1. `print(parse(t))` is the canonical text of `t`. `print` is idempotent: `print(parse(print(parse(t)))) == print(parse(t))`.
2. `from_graph(to_graph(a)) == a` for every AST `a` (exact, including comments).
3. `to_graph(parse(print(a))) == to_graph(a)` with canonical ids.
4. Parentheses are not nodes: grouping is implied by the tree; `print` inserts the minimum parentheses the precedence table needs.
5. Two programs with the same canonical text have the same graph, the same canonical ids, and the same diagnostics.

These are the testable invariants for milestone M1 (RFC §4.3).

## 5. Canonical text formatting

- Indentation: 2 spaces per block level. No tabs. Lines are never wrapped in 0.5.0.
- One top-level item per group; exactly one blank line between items; no blank lines inside bodies; file ends with one newline; no trailing spaces.
- `{` ends the line that opens a block; each statement and the result expression are on their own lines; `}` is on its own line. `if`, `match`, and `for` are always multi-line; `} else {` and `} else if c {` share one line.
- A lambda whose body has no statements and whose result contains no `if`, `match`, `for`, or lambda prints on one line: `fn(x) { x + 1 }`. Other lambdas are multi-line.
- Record and union declarations print on one line (`type Point = { x: Float, y: Float }`).
- `match` arms: one per line, each ending with `,`.
- Spaces around binary operators, `=`, `=>`, `->`, and after `,` and `:`; none inside `()` `[]`, none before `(` in calls, `!io` attached to `!`.
- Literals: integers in decimal; floats as the shortest round-trip spelling (`1.0`, `0.1`, `1e+20`, `1e-05`); strings with only the escapes `\"` `\\` `\n` `\t` `\r` and `\u{…}` (lowercase hex) for other control characters.
- Items keep their source order (order has no meaning, so the formatter does not sort).
