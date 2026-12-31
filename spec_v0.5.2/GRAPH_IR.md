# Axiom 0.5.2 — Graph JSON form, comments, round-trip, canonical formatting

Status: 0.5.2 approved by Phillip 2026-12-31 15:42 (answers audit 0012 K1/F3; 0.5.1 approved 2026-12-31 13:17). Versions: language family Axiom 0.5, language specification 0.5.2, Graph IR schema 0.5.1 (unchanged: 0.5.2 changes only which ids diagnostics report, not the document format, so no new migration). 0.5.0 graphs are not accepted as-is; §9 gives the migration. Text (`.ax`) and graph JSON (`.axg`) are two encodings of one AST. The compiler accepts either and produces the same diagnostics and behaviour. The graph can encode **every AST the grammar accepts**, including programs that later fail with a non-syntax diagnostic (for example `fn f(x) { x }`, AX-E0203).

## 1. Document

```json
{"axiom_graph":"0.5.1","root":0,"nodes":[ ... ]}
```

- Exactly the three keys above. `nodes` is an array of node objects. Each node has an integer `id` (unique, ≥ 0), a string `kind`, and **exactly** the fields of its row in §4 — every listed field is present, in any key order. A field marked `?` holds a node id or JSON `null`; it is never omitted. Child fields hold a node id (integer) or an array of node ids.
- The only optional keys are `comments` and `trailing_comments` (§5). They are absent when empty; `[]` is accepted and means absent.
- The graph MUST be a tree rooted at `root` (a `Program` node): every other node is referenced exactly once and there are no cycles. Sharing is not allowed because evaluation order and effects are defined on the tree.
- String literal values are stored decoded (real characters, not escapes).

## 2. Canonical ids

The canonical id of a node is its position in a pre-order walk (parent before children; children in the field order of §4; array fields in array order), starting at 0 for `Program`. Text input gets canonical ids. Graph input may use any distinct non-negative integer ids; they only link nodes. After the tree check (§6 step 4) every node is renumbered to its canonical id, and all later checks and every diagnostic with a `node_id` use canonical ids, so text and graph input give identical diagnostics. `axiom graph` writes canonical ids, nodes sorted by id, keys in §4 order (`id`, `kind`, fields, then `comments`, `trailing_comments`).

## 3. Child categories and plain value types

| Name | Allowed node kinds |
|---|---|
| Item | `TypeRecord` `TypeUnion` `Fn` `Test` |
| Type | `TNamed` `TFn` |
| TypeArg | `TNamed` `TFn` `TDim` `TDimVar` |
| Stmt | `Let` `ExprStmt` |
| Expr | `Int` `Float` `String` `Bool` `Unit` `Var` `Ctor` `Array` `Unary` `Binary` `Call` `Field` `Try` `With` `If` `Match` `For` `Lambda` |
| Arg | Expr, `NamedArg` |
| Pattern | `PWild` `PVar` `PLit` `PCtor` |
| PatLit | `Int` `Unary` `String` `Bool` `Unit` |

Plain types: `lower` = string matching `lower_name` (not a keyword, not `_`); `Upper` = string matching `upper_name`; `binder` = `lower` or `"_"`; `str` = any string; `digits` = string matching `0|[1-9][0-9]*` (any length; range is checked as for text, SPEC §1); `float` = canonical Float spelling (§8), finite; `bool` = JSON boolean; `unop` = `"-"` or `"!"`; `binop` = one of `|| && == != < <= > >= + - ++ * / %`.

## 4. Node kinds

Notation: `f: K` one child of category/kind K; `f: K?` child or null; `f: [K]` array of children; other fields are plain values.

| kind | fields (canonical order) |
|---|---|
| `Program` | `items: [Item]` |
| `TypeRecord` | `name: Upper`, `fields: [FieldDecl]` |
| `TypeUnion` | `name: Upper`, `variants: [Variant]` |
| `Variant` | `name: Upper`, `fields: [FieldDecl]` |
| `FieldDecl` | `name: lower`, `type: Type` |
| `Fn` | `name: lower`, `params: [Param]`, `ret: Type?`, `io: bool`, `body: Block` |
| `Param` | `name: lower`, `type: Type?` |
| `Test` | `name: str`, `body: Block` |
| `TNamed` | `name: Upper`, `args: [TypeArg]` |
| `TDim` | `value: digits` |
| `TDimVar` | `name: Upper` |
| `TFn` | `params: [Type]`, `ret: Type` |
| `Block` | `stmts: [Stmt]`, `result: Expr` |
| `Let` | `name: binder`, `type: Type?`, `value: Expr` |
| `ExprStmt` | `expr: Expr` |
| `Int` | `value: digits` |
| `Float` | `value: float` |
| `String` | `value: str` |
| `Bool` | `value: bool` |
| `Unit` | — |
| `Var` | `name: lower` |
| `Ctor` | `name: Upper` |
| `Array` | `elems: [Expr]` |
| `Unary` | `op: unop`, `operand: Expr` |
| `Binary` | `op: binop`, `left: Expr`, `right: Expr` |
| `Call` | `callee: Expr`, `args: [Arg]` |
| `NamedArg` | `name: lower`, `value: Expr` |
| `Field` | `target: Expr`, `name: lower` |
| `Try` | `operand: Expr` |
| `With` | `target: Expr`, `args: [NamedArg]` |
| `If` | `cond: Expr`, `then: Block`, `else: Block/If` |
| `Match` | `scrutinee: Expr`, `arms: [Arm]` |
| `Arm` | `pattern: Pattern`, `body: Block/Expr` |
| `For` | `var: lower`, `iter: Expr`, `acc: lower`, `acc_type: Type?`, `init: Expr`, `body: Block` |
| `Lambda` | `params: [LParam]`, `ret: Type?`, `body: Block` |
| `LParam` | `name: lower`, `type: Type?` |
| `PWild` | — |
| `PVar` | `name: lower` |
| `PLit` | `lit: PatLit` |
| `PCtor` | `name: Upper`, `args: [Pattern]` |

Context rules (violations are AX-E0501):
1. `TDimVar` appears only as a direct argument of a `TNamed` named `Tensor`. A direct argument of `Tensor` is never a `TNamed` with no arguments (that spelling is a `TDimVar`). Text parsing does the same: inside `Tensor[...]`, an `Int` literal is `TDim` and a bare `UpperName` is `TDimVar`.
2. In `PLit`, a `Unary` has `op` `"-"` and an `Int` operand.
3. Parentheses are not nodes: `-(9223372036854775808)` and `-9223372036854775808` give the same AST.

Kind errors the grammar can produce are **not** schema errors; later phases report them with their own code (`Array[3]`, `Tensor[Array[Int]]`, `Int[1]` → AX-E0213; missing annotations → AX-E0203; mixed named/positional arguments → AX-E0206).

## 5. Comments

A comment is the text after `//` up to (not including) the line ending, with trailing spaces and tabs removed. Comments are stored in source order on these anchors:

- `comments` (leading; printed on the lines before the node): items, `Let`, `ExprStmt`, `Arm`, and the expression that is a `Block`'s `result`.
- `trailing_comments` (printed on their own lines before the closing `}`, or at end of file): `Program`, `Block`, `Match`.

Attachment algorithm, for each comment C:
1. Find the innermost **container** whose braces enclose C: a `Block` (`{`…`}`), the arm list of a `Match` (`{`…`}`), or the `Program` (whole file). Its **elements** are: items (Program); statements then result (Block); arms (Match).
2. If C lies inside an element (between its first and last token), attach to that element's `comments`.
3. Otherwise attach to the first element that starts after C.
4. Otherwise (after the last element) attach to the container's `trailing_comments`.

Examples: in `fn f() -> Int {` / `1 // tail` / `}` the comment follows the result `1`, so it goes to the Block's `trailing_comments`. A comment between `match x` and `{`, or between `}` and `else`, is inside the enclosing statement and moves before it. A comment after the last item goes to `Program.trailing_comments`. Blank lines are not kept. No other node may carry comments (AX-E0501).

## 6. Graph validation order

Graph input is checked in this order and stops at the first failure; within a step, nodes in `nodes` array order and fields in §4 order:
1. Not valid JSON, duplicate keys, or not an object with exactly `axiom_graph`/`root`/`nodes` → AX-E0501.
2. `axiom_graph` is not `"0.5.1"` → AX-E0503 (a `"0.5.0"` document is never accepted silently; it must be migrated first, §9).
3. Per node: `id`/`kind` missing or wrong type, unknown kind, missing or extra field, wrong plain type, child of a wrong category, context rule broken, comments on a non-anchor → AX-E0501. Duplicate `id` or reference to a missing id → AX-E0502.
4. Tree check from `root` (root not `Program`, node referenced twice, cycle, unreachable node) → AX-E0502.
5. The literal checks of SPEC §1 (AX-E0003, AX-E0005) in canonical pre-order.

Between steps 4 and 5 the tree is renumbered to canonical ids (§2); submitted ids are not used again. `node_id` is `null` for every graph error of steps 1–4 (AX-E0501, AX-E0502, AX-E0503: there is no canonical tree yet); the message names the submitted id, e.g. `node 99: unknown kind "Fnn"`. Step 5 and all later phases report canonical ids. After step 5 the graph is an AST and goes through the same later phases as text (`DIAGNOSTICS.md` §Order).

## 7. Round-trip rules

Let `parse` read text, `print` be the canonical formatter, `to_graph`/`from_graph` convert.

1. `print(parse(t))` is the canonical text of `t`. `print` is idempotent.
2. `from_graph(to_graph(a)) == a` for every AST `a` the grammar accepts (exact, including comments and invalid-but-parseable programs).
3. `to_graph(parse(print(a))) == to_graph(a)` with canonical ids.
4. `print` inserts the minimum parentheses the precedence table needs.
5. Two programs with the same canonical text have the same graph, canonical ids and diagnostics.

These are the testable invariants for milestone M1 (RFC §4.3).

## 8. Canonical text formatting

- Line ending LF. Indentation: 2 spaces per block level. No tabs. Lines are never wrapped in 0.5.
- Exactly one blank line between items; no blank lines inside bodies; file ends with one newline; no trailing spaces.
- `{` ends the line that opens a block; each statement and the result are on their own lines; `}` is on its own line. `if`, `match`, `for` are always multi-line; `} else {` and `} else if c {` share one line.
- A lambda whose body has no statements, no comments, and whose result contains no `if`, `match`, `for`, or lambda prints on one line: `fn(x) { x + 1 }`. Other lambdas are multi-line.
- Record and union declarations print on one line. `match` arms: one per line, each ending with `,`.
- Comments print as `// text` (`//` if text is empty) on their own lines at the anchor's indentation; trailing comments at the indentation of the container's contents (column 1 for `Program`).
- Spaces around binary operators, `=`, `=>`, `->`, and after `,` and `:`; none inside `()` `[]`, none before `(` in calls, `!io` attached.
- Literals: integers in decimal; floats in the canonical spelling of SPEC §10 `float_to_string`; strings with only the escapes `\"` `\\` `\n` `\t` `\r` and `\u{…}` (lowercase hex) for other control characters.
- Items keep their source order.

## 9. Compatibility with 0.5.0 and migration (normative)

A patch number does not prove compatibility, so the differences are listed here. 0.5.0 was never implemented, so no real 0.5.0 graphs are known to exist; the rule is published anyway. A 0.5.1 implementation MUST reject a `"0.5.0"` document with AX-E0503 (§6 step 2) and MUST NOT guess. `axiom migrate` (or any tool) converts it with exactly these steps, in order:

1. Validate against the 0.5.0 schema (0.5.0 `GRAPH_IR.md` §1–§3). An invalid 0.5.0 document is reported with the same code it had in 0.5.0 (AX-E0501/AX-E0502) and is not migrated.
2. Set `axiom_graph` to `"0.5.1"`.
3. `TDim.value`: integer → decimal digit string (`3` → `"3"`).
4. A direct argument of `Tensor` that is a `TNamed` with no arguments (0.5.0 had no other spelling for a dimension variable) → `TDimVar` with the same `id` and `name`.
5. `Int.value` with leading zeros → the same value without them (`"007"` → `"7"`, `"00"` → `"0"`).
6. `Float.value` → the canonical spelling of its value (§8). A value that rounds to infinity stays and is reported later as AX-E0005.
7. Comments on a node that is not a 0.5.1 anchor (§5) move to the `comments` of the nearest ancestor that is an anchor (after that ancestor's own comments, in pre-order of the nodes they came from). Comments on `Program` move to the first item's `comments`, or to `Program.trailing_comments` if there are no items. `"comments": []` is dropped.
8. Validate the result as a 0.5.1 document (§6).

Steps 3–7 never change node ids, tree shape or program meaning; only step 7 can change where a comment prints. Migration is deterministic, and migrating then printing gives the same canonical text for the same input.

| A 0.5.0 graph that… | in 0.5.1 |
|---|---|
| is valid and has none of the shapes in steps 3–7 | accepted after step 2 only, same AST |
| has `TDim`, a dimension name, a leading-zero `Int`, a non-canonical `Float`, or comments on a non-anchor | accepted after migration; same meaning (comments may move) |
| is invalid in 0.5.0 | still rejected, same code |
| `Param.type` / `Fn.ret` `null` | was invalid in 0.5.0; valid in 0.5.1 (and then AX-E0203) |

Language changes that are not schema changes (they apply to text and graph alike; see `CHANGELOG_0.5.1.md`): newly rejected — an `Int` literal with leading zeros in text (AX-E0001), `Entry(...)` construction (AX-E0103), wrong type-argument counts (AX-E0213), a Float literal that overflows (AX-E0005), a lone CR (AX-E0001); behaviour changed — `parse_int`/`parse_float` accept leading zeros and `parse_float` accepts `inf`/`-inf`/`nan`; `split("", sep)` is `[""]`; `sqrt` of a negative is NaN. Checks: `checks/graph_migrate.py`.
