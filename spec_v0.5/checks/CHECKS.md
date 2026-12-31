# M0 self-checks (author-run, Bông, 2026-12-30; rerun after Phillip's Q1–Q16 decisions, 20:58 ET)

| Check | Method | Result | Label |
|---|---|---|---|
| Every valid example and every error example parses as the grammar says (only `e06` must be rejected by the parser) | `python3 checks/run_checks.py` — a throwaway recursive-descent parser written rule-by-rule from `GRAMMAR.ebnf` (not the M1 parser) | 34/34 as expected (16 valid + 18 error programs, incl. Map examples 15, 16, e17, e18) | EXPERIMENT |
| 8 near-miss programs are rejected (if without else, missing `;`, record braces, arm without `,`, block without result, leading `|`, `xs[i]`, `io` as a name); 4 tricky valid ones are accepted (else-if chain, `-` on next line is binary, nested constructor patterns, function type returning a function) | same script | 12/12 as expected | EXPERIMENT |
| Every code snippet in SPEC.md parses (fragments wrapped in a function) | one-off script | 6/6 | EXPERIMENT |
| Expected outputs: integer division/remainder, float printing, sqrt, factorial(10), fib(50), squares, code-point length | computed independently in Python | all match the `.out` files | EXPERIMENT |
| Map examples 15, 16: expected outputs | `checks/map_outputs_check.py` recomputes them with Python dicts (same order rules: insertion order, replace keeps position, remove + re-add goes to end); run automatically by `run_checks.py` | 2/2 match | EXPERIMENT |
| Token count of spec files | `tools/count_tokens.sh` (tiktoken 0.14.0, installed with Phillip's approval 2026-12-30) — see table below | measured | FACT (OpenAI tokenizers only) |
| Examples type-check under SPEC §2–§10 | read by hand, one by one | no problem found | INFERENCE (no checker exists) |
| `01_hello.axg` ids are canonical pre-order | by hand | matches | INFERENCE |
| Grammar is unambiguous / LL(2) | the checker needs at most 2 tokens of lookahead and never backtracks; argument in GRAMMAR.ebnf footer | holds for the checker | INFERENCE, not a proof |

Not checked:
- Canonical formatting: examples are written in the intended canonical style, but no formatter exists yet, so idempotence and "examples are already canonical" are NOT CHECKED (M1).
- Type checking and evaluation by a real implementation: NOT CHECKED (M2). Example 14 depends on the provisional tensor rules.
- Graph JSON round-trip: NOT CHECKED beyond one hand-made file (M1).
- Whether a model can write correct Axiom from SPEC.md alone: NOT CHECKED (DECISIONS Q16: moved to the end of M2).
- Token count for non-OpenAI tokenizers (Claude, Gemini, Llama, …): NOT MEASURED.

### Measured token counts (tiktoken 0.14.0, 2026-12-30)

| File | Bytes | Words | o200k_base (GPT-4o / o-series) | cl100k_base (GPT-4 / 3.5) |
|---|---|---|---|---|
| SPEC.md (final, with Map) | 14,187 | 2,351 | **4,205** | 4,204 |
| GRAMMAR.ebnf | 5,874 | 1,153 | 1,633 | 1,607 |
| SPEC.md + GRAMMAR.ebnf | 20,061 | 3,504 | **5,838** | 5,811 |
| GRAPH_IR.md | 5,512 | 907 | 1,626 | 1,622 |
| DIAGNOSTICS.md | 5,009 | 859 | 1,552 | 1,553 |

Correction: the M0 draft estimated SPEC.md at "about 3,300 tokens" (13,189 bytes ÷ 4). Measured on that same pre-decision file it is **3,882** o200k tokens, so the 4-bytes-per-token rule undercounted by about 15%. Real ratio for this spec: about 3.4 bytes per token (code, symbols and backticks tokenize densely). The RFC's "fits in a prompt" target was stated in words (≤ 3,000); in tokens, SPEC.md alone is ~4.2k and SPEC + grammar ~5.8k.
