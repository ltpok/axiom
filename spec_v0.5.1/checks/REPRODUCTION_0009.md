# Reproduction of audit 0009 findings on the ORIGINAL spec 0.5 (before any fix)

Author: Bông, 2026-12-31. Rule: every ChatGPT counterexample is reproduced on the unchanged `spec_v0.5/` before 0.5.1 changes anything. `spec_v0.5/` was only read (no file written; `PYTHONDONTWRITEBYTECODE=1`).

**EXPERIMENT:** `python3 checks/repro_0009.py ../spec_v0.5` (from `spec_v0.5.1/`). The script runs the 0.5 throwaway parser on each counterexample and reads the exact rule text from the 0.5 documents. It only targets 0.5 (it looks for 0.5 wording, so running it on 0.5.1 is meaningless).

Result: **17/17 reproduced** — every 0009 finding (F1–F7, C1, C7) plus one new contradiction Bông found while reproducing (N1).

Labels: lines about parser behaviour are EXPERIMENT (the 0.5 throwaway parser, author-written). Lines about missing rules are FACT about the 0.5 text (string search plus Bông's reading). F3's "recover-and-sort would give AX-E0103" is INFERENCE: no such implementation exists to run.

```
[F1] REPRODUCED — 0.5 parser on `-9223372036854775808` -> AX-E0003; SPEC says "MUST fit in signed 64-bit (AX-E0003). Negative numbers use unary `-`" = True
[F1b] REPRODUCED — parse_int text defines no behaviour for "-0", "+1", leading zeros independently of §1 (refers to "a literal from §1")
[F2a] REPRODUCED — `fn f(x) { x }` parses (accept) but GRAPH rows have mandatory children: | `FieldDecl` / `Param` | `name`, → `type` | / | `Fn` | `name`, → `params`, → `ret`, `io` (bool), → `body` |
[F2b] REPRODUCED — Tensor[N, 3] parses (accept); only dimension node is | `TDim` | `value` (integer) |; no tagged dimension-variable kind
[F2c] REPRODUCED — nullable fields: some rows say "(or null)", no rule says whether null fields are omitted or written; no child-kind constraints per field
[F3] REPRODUCED — parse-first gives AX-E0002 (g, line 2); recover-and-sort would give AX-E0103 (f, 1:17 < 2:21). DIAGNOSTICS: "Order: diagnostics are sorted by `span.start`, then by code. A compiler may stop after the first error in a phase but MUST report the first one deterministically."
[F4a] REPRODUCED — float_to_string emits ['inf', '-inf', 'nan'] but 0.5 parse_float grammar accepts none of them -> print/parse round-trip fails
[F4b] REPRODUCED — sqrt(-1.0): IEEE-754 gives NaN, Python math.sqrt gives ValueError(math domain error); SPEC gives a bare signature
[F4c] REPRODUCED — Python float("1e309")=inf, float("1e-9999")=0.0; SPEC states no rounding/overflow/underflow rule for Float literals; -0.0 printing unspecified
[F4d] REPRODUCED — abs(-2**63) in Python = 9223372036854775808 (> Int max); SPEC does not say abs(MIN) is AX-R0001
[F5a] REPRODUCED — CR-only file -> AX-E0002, LF file -> accept: GRAMMAR comment = "//" {any except LF} swallows `}`; SPEC says "to end of line" and treats CR as whitespace
[F5b] REPRODUCED — GRAPH_IR: comments "moved to the nearest enclosing node"; no rule for a comment after the block result, before `}`, or at EOF
[F6] REPRODUCED — Entry(...) construction parses (accept), legality unstated; Array[Int, String] / Int[1] parse (accept) and no diagnostic code covers wrong type-argument count/kind
[F7] REPRODUCED — SPEC §4 tail-position rule does not mention `f(x)?`; §7 wording "leave a loop early ... with `?`"; with/record evaluation order and map key equality unstated
[C1] REPRODUCED — literal EBNF `block = "{" {statement} expr "}"` with `statement = ... | expr ";"`: in { f(a, b, c); () } the statement/result decision comes 9 tokens after "{" (unbounded); parser left-factors instead
[C7] REPRODUCED — SPEC states local monomorphic inference but no order/algorithm for types fixed by a later use (`let xs = []; push(xs, 1)`); panic unconstrained type unstated
[N1] REPRODUCED — SPEC/DIAGNOSTICS say a Float literal pattern is AX-E0403, but the grammar has no float in literal_pat, so a parser reports AX-E0002 first
17/17 reproduced
```

## What each line shows

| ID | 0009 finding | Reproduced as |
|---|---|---|
| F1 | HIGH: minimum `Int` cannot be written | The 0.5 parser rejects `-9223372036854775808` with AX-E0003, as the 0.5 rule says. |
| F1b | parse_int corner cases | The 0.5 text points to "a literal from §1" and does not say what `-0`, `+1` or leading zeros give. |
| F2a/b/c | HIGH: the graph cannot encode every parsed AST | `fn f(x) { x }` and `Tensor[N, 3]` parse, but the 0.5 graph table requires `Param.type`/`Fn.ret` and has only an integer `TDim`. The null and omitted-field rule and the child kinds are not stated. |
| F3 | HIGH: diagnostic order not determined | Two programs that both follow the 0.5 rules could report AX-E0002 or AX-E0103 for the same file. |
| F4a–d | MEDIUM: Float parsing and printing, sqrt, abs | `inf`/`nan` print but cannot be read back. `sqrt(-1.0)` could be NaN or an error. Literal rounding and overflow are unstated. `abs(MIN)` is not said to overflow. |
| F5a/b | MEDIUM: comments | A CR-only file: the comment swallows `}` (AX-E0002), while the same file with LF parses. No rule says where a comment after the result, before `}`, or at EOF goes. |
| F6 | MEDIUM: Entry and type arguments | `Entry(key:, value:)`, `Array[Int, String]` and `Int[1]` all parse, and no code or rule covers them. |
| F7 | LOW: tail calls, loops, order | `f(x)?` is not excluded from tail position. "leave a loop early with `?`" is misleading. The evaluation order of `with` and record arguments and the key equality rule are not stated. |
| C1 | LL(2) claim | The literal EBNF needs unbounded lookahead (9 tokens in the example); only the parser's left-factoring makes it LL(2). |
| C7 | AI-writability / inference | No order or algorithm for types fixed by a later use; the type of `panic` is not stated. |
| N1 | **new (Bông)** | SPEC and DIAGNOSTICS say a Float pattern is AX-E0403, but the grammar has no Float pattern, so a parser reports AX-E0002 first. Two codes for one program. |

## Conformance cases on 0.5 (after writing 0.5.1)

`python3 checks/run_checks.py --target ../spec_v0.5` → **54/107 passed, 53 failed** (exit 1). `python3 checks/run_checks.py` on 0.5.1 → 107/107 (see `CHECKS.md`). Which new cases fail on 0.5, and why:

- F1 (4 cases): the minimum literal, in parentheses, under double negation, and as a pattern are all rejected with AX-E0003.
- F2 (10): `fn f(x) { x }`, `Tensor[N, 3]`, examples 14 and e07, and comments are not encodable in the 0.5 table. Negative schema cases are not caught because the 0.5 table has no child kinds and no context rules.
- F4/F5/C1 parser-level cases (7): lone CR, CR inside a comment, `1e309`, leading-zero `007`, `Foo_bar`, `"\q"` and `"\u{D800}"`. **Caveat:** some of these measure the 0.5 *throwaway parser*, not only the 0.5 text. For example, 0.5 DIAGNOSTICS does say `"\q"` is AX-E0004, but the 0.5 parser gives AX-E0001. They are listed so the auditor can judge.
- F5 comment attachment (8): 0.5 has no algorithm to test against.
- Prelude table (1) and doc-presence checks (23): the rules do not exist in 0.5. Doc-presence checks are weak; they only prove the rule is written down, not that it is right.

Cases that pass on both versions (54): parse-level cases where 0.5 already behaves correctly (e.g. the two-error file gives AX-E0002 with a parse-first parser, and the Float pattern gives AX-E0002) and every example that round-trips under both tables.
