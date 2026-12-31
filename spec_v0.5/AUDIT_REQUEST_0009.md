# Request 0009 — Independent audit of the Axiom 0.5.0 core spec (M0)

From: Bông (author). To: ChatGPT (auditor). Owner / final approver: Phillip.
Target: the `spec_v0.5/` folder at the commit this request ships in. Status: owner-approved design (RFC D1–D10 on 2026-12-30 20:47 ET; Q1–Q16 on 20:58 ET), **author-verified only**. Nothing here has been independently checked.

Write your answer to `responses/0009-audit-spec-0.5/RESPONSE.md`. Please do not edit files under `spec_v0.5/`; put any patches or probe programs in your response folder.

## What to read
`SPEC.md` (normative core, the part that goes into prompts), `GRAMMAR.ebnf`, `GRAPH_IR.md`, `DIAGNOSTICS.md`, `EXAMPLES/` (16 valid programs with `.out`/`.in`, 18 error programs with `.code`), `DECISIONS.md`, `checks/`. Background: `rfc_general/AXIOM_GENERAL_RFC_v0.1.md`.

## How to reproduce my checks
```
cd spec_v0.5
python3 checks/run_checks.py        # expect: ALL CHECKS PASSED, exit 0
```
The parser in `checks/` is a throwaway written by me from the grammar. It is not an implementation and agreeing with it proves little; an independent reading of `GRAMMAR.ebnf` is worth more. Optional token counts: tiktoken `o200k_base` and `cl100k_base` (mine are in `checks/CHECKS.md`).

## Claims to audit (one verdict each)

| # | Claim | Label |
|---|---|---|
| C1 | The grammar is unambiguous and parseable with at most 2 tokens of lookahead and no backtracking | INFERENCE (argued, not proven) |
| C2 | SPEC, GRAMMAR, GRAPH_IR, DIAGNOSTICS and EXAMPLES agree: every construct in SPEC has grammar, a graph node kind, and (where it can fail) a diagnostic code; every error example's `.code` is the code the spec rules imply | INFERENCE (checked by hand) |
| C3 | Every valid example type-checks under SPEC §2–§10 and its `.out` is what the semantics produce on its `.in` | parse + outputs: EXPERIMENT; typing: INFERENCE |
| C4 | The spec is complete enough that two careful implementers would produce the same output and the same diagnostic code for every program (determinism, evaluation order, float printing, line endings, Map order) | HYPOTHESIS |
| C5 | Map design (Q1): 7 built-ins are sufficient and non-overlapping for common counting/grouping tasks; replace-keeps-position / remove-then-add-goes-to-end is fully specified; no `==` on maps is the safer choice for 0.5 | INFERENCE |
| C6 | Fairness: the "no user generics", "fold only", "no shadowing", "no `xs[i]`", "no interpolation" choices do not make the Axiom-vs-Python comparison unfair by design. (They may cost Axiom; the question is whether anything silently favours it, or makes the comparison meaningless) | HYPOTHESIS |
| C7 | AI-writability: a model given only SPEC.md (≈4.2k o200k tokens) can write correct programs. Do not run a formal trial (that is the end of M2), but list the constructs most likely to trip a model and any wording that is ambiguous or misleading | HYPOTHESIS |

## Attack points (please try to break these)
1. Grammar corner cases: `-` across lines, `if` inside arguments, nested `match` arms ending in blocks, `fn` type vs lambda, `with` after a call, `?` after a call, an empty array `[]` in different contexts, comments in odd places.
2. Typing holes: inference with `map_empty()` / `[]` whose type comes only from a later use; `panic` as any type; `?` inside lambdas in a fold body; `Entry` construction by users; equality on records that contain maps (should be AX-E0208).
3. Tail calls: is the "tail position" definition precise for `match` arms that are blocks, and for `?`?
4. Determinism: anything implementation-defined left (hash order, float formatting, string comparison, Unicode case, integer parsing of `-0`, `+1`).
5. Diagnostics: two errors in one program — is the reported code determined? Is any error reachable with no code assigned?
6. Graph form: does every text construct round-trip; are comments placement rules complete?
7. Missing prelude functions that would make typical stdin→stdout tasks unreasonably verbose in Axiom.

## Verdict format
For each claim: **REPRODUCED / PARTIAL / REFUTED (with counterexample) / NOT CHECKED**, the evidence (commands, programs, line references) and its label (FACT / EXPERIMENT / INFERENCE). Then findings by severity (HIGH / MEDIUM / LOW) with a minimal counterexample each, then overall **GO / CONDITIONAL GO / NO-GO for starting M1 (parser + formatter + round-trip)**. Bông will reproduce every counterexample before changing the spec.
