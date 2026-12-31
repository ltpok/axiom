# Baseline parity checklist — Axiom SPEC 0.5.1 ↔ Python baseline doc

Phillip's condition (2026-12-31 13:17): the Python doc must give the same *kind and amount of information* as the Axiom spec — syntax and semantic rules, types and limits, error handling, examples, and edge cases that affect the benchmark. Token parity is only a control metric. Author-written (Bông); ChatGPT checks it in request 0012.

Information categories: **S** syntax · **M** semantics · **T** types and limits · **E** errors · **X** examples · **B** benchmark edge cases.

| Axiom section | Python counterpart | Categories covered on both sides | Notes on asymmetry |
|---|---|---|---|
| SPEC §1 Programs and lexical rules | Program shape, source, comments, names, literals (P§1) | S, X | Python's indentation is meaningful; Axiom's is not. Both state the leading-zero literal rule. |
| SPEC §2 Types | Types and limits (P§2) | T, M | Axiom `Int` overflows (AX-R0001); Python `int` never does — stated on both sides. |
| SPEC §3 Declarations | Records, unions via dataclass/tuples (P§3) | S, M, X | Python has no built-in tagged union; the usual idioms are given. |
| SPEC §4 Functions | Functions, lambdas, recursion limit (P§4) | S, M, T, B | Axiom: tail calls, ≥10,000 non-tail calls. Python: ~1,000 calls, no TCO — both state their limit. |
| SPEC §5 Blocks, bindings, names | Variables, shadowing, NameError (P§5) | M, E | Axiom forbids shadowing at compile time; Python allows it silently. |
| SPEC §6 Expressions and operators | Precedence, division, modulo, equality (P§6) | S, M, E, B | Division/modulo sign rules differ (truncate vs floor); both spelled out with examples. |
| SPEC §7 Control flow | if/for/while/match (P§7) | S, M | Python has `while`/`break`; exhaustiveness is not checked in Python — stated. |
| SPEC §8 Errors without exceptions | Exceptions, exit 1 on uncaught (P§8) | E | Different models (values vs exceptions); each side lists its common failures. |
| SPEC §9 Effects and I/O | Input and output (P§9) | M, B | Line endings, final newline, deterministic output on both sides. |
| SPEC §10 Built-in functions | Built-ins and stdlib (P§10) | M, T, E, B | `parse_int` vs `int()`, `split` vs `str.split`/`split()`, float printing, sort stability, dict order — each side states its own rule. |
| SPEC §11 Module `tensor` | Numeric arrays without NumPy (P§11) | M, X | Axiom checks shapes; Python `zip` truncates silently — stated. |
| SPEC §12 Tests | assert and self-tests (P§12) | M | Benchmark grades only stdout + exit code on both sides. |
| SPEC §13 Evaluation order and determinism | Evaluation order and determinism (P§13) | M, B | set order / hash randomisation warned for Python. |
| SPEC §14 Exit codes | Exit codes (P§14) | E | Axiom: 2 for compile errors; CPython: 1 for syntax errors too. |
| EXAMPLES `15_word_count` | Example (P§16) | X | Same task in both docs. |
| Edge cases spread over SPEC §1, §6, §10 | Edge cases list (P§15) | B | Python collects them in one list because its defaults differ more often from task expectations. |
| GRAMMAR.ebnf, GRAPH_IR.md, DIAGNOSTICS.md | — | — | Not given in the benchmark prompt for either side (SPEC only, as RFC §5); Python's grammar is in the model's training data. Not counted. |

Control metric (tiktoken, OpenAI tokenizers only; Claude/Gemini not measured) — see `checks/CHECKS.md` for the latest numbers.

Open for the auditor: whether the Python doc over- or under-helps (it lists pitfalls such as floor division and `split()` that a strong model already knows); whether the asymmetries above are fair.
