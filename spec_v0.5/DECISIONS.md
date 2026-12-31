# Axiom 0.5.0 spec — decisions (formerly OPEN_QUESTIONS.md)

**All 16 questions DECIDED by Phillip on 2026-12-30 20:58 ET, each per Bông's recommendation.** Defaults marked [D] are decided for 0.5 and will be revisited with M3 data; they are not permanent. The original question table is kept unchanged below as history.

| # | Decision (Phillip, 2026-12-30 20:58) | Where in the spec |
|---|---|---|
| Q1 | **Add `Map[K, V]`**: keys `Int` or `String` (AX-E0212), immutable, insertion order; 7 built-ins `map_empty`, `map_put`, `map_get`, `map_remove`, `map_size`, `map_keys`, `map_entries` (+ built-in record `Entry[K, V]`). Maps have no `==` in 0.5 (AX-E0208). | SPEC §2, §3, §6, §10; DIAGNOSTICS; examples 15, 16, e17, e18 |
| Q2 | No user-written generics in 0.5; M3 records how often tasks needed them | SPEC §2 |
| Q3 | Only `get(xs, i) -> Option[T]`; no `xs[i]` | SPEC §10 |
| Q4 | No shadowing (AX-E0102) | SPEC §5 |
| Q5 | Record fields in declaration order (AX-E0206) | SPEC §3 |
| Q6 | No for-each sugar; effects per element use `fold done = ()` | SPEC §7, examples 14, 15 |
| Q7 | No string interpolation | SPEC §1 |
| Q8 | Minimal prelude; extend only with what the 30 dev tasks need, before M3 | SPEC §10 |
| Q9 | No tuples, top-level constants, or local named functions | — |
| Q10 | Tensor module details settled in M3; SPEC §11 stays provisional | SPEC §11 |
| Q11 | LF and CRLF both end a line for `read_line`/`read_lines` | SPEC §10 |
| Q12 | `panic` and `main` returning `Err` both exit 1 | SPEC §9, §14 |
| Q13 | Implementation may stop at the first error (must be deterministic); M1 chooses | DIAGNOSTICS |
| Q14 | Comments attach to item/statement/arm nodes in graph JSON; confirm in M1 round-trip tests | GRAPH_IR §3 |
| Q15 | Task set: language-neutral English tasks, hidden tests as stdin→stdout pairs | RFC evaluation plan; request 0008 |
| Q16 | "ChatGPT writes ≥ 8/10 check programs correctly" moved to the end of M2; M0 = spec + task set + audit | RFC milestones |

**Why this Map set (Q1).** Seven functions cover build, look up, delete, count and ordered iteration with no overlap: `has` = `map_get` + match, `values` = `map(map_entries(m), fn(e) { e.value })`, `from_array` = a fold with `map_put`. `map_entries` returns records rather than separate keys/values arrays so a model never has to look values up again (which would force an `Option` it knows is `Some`). Keys are limited to `Int`/`String` so ordering, hashing and equality stay obvious and deterministic. `==` on maps is left out because "same entries, different insertion order" has two defensible answers; leaving it out is the reversible choice (INFERENCE; revisit in M3).

---

## History: original open questions (M0 draft, unchanged)

The RFC (approved 2026-12-30, D1–D10) did not settle these. Nothing below was decided by Bông on Phillip's behalf. Where the spec needed *some* rule to be complete, it uses a **provisional default** (marked) that can change without breaking the rest of the design. Each item has options and Bông's recommendation so it can be approved in one step.

Legend: **[P]** = needs Phillip's decision (scope or product). **[D]** = provisional default in the spec; recommend keeping until M3 data says otherwise.

| # | Question | Options | Spec today | Bông recommends |
|---|---|---|---|---|
| Q1 [P] | Dictionary/map type. Not in the RFC, but common tasks (word counts, grouping) need it; without it the M0 task set will either avoid such tasks or make Axiom look worse than it is | (a) add `Map[K, V]`, keys `Int` or `String`, immutable, iteration in insertion order (deterministic) · (b) leave out of 0.5 | not present | **(a)**, added before the 40 tasks are written (D9), so the task writer can use it |
| Q2 [P] | Generic user functions/types. RFC: none in v0.1. Consequence: `fn first(xs: Array[T])` cannot be written; users duplicate per type | (a) keep none in 0.5 · (b) allow type variables in top-level signatures only | none | **(a)** for 0.5; record in M3 how often tasks needed it |
| Q3 [D] | Array index syntax. RFC left open ("Option or coded error") | (a) only `get(xs, i) -> Option[T]` · (b) also `xs[i]` that stops with a runtime code when out of range | (a) | **(a)**; measure in M3 how often models write `xs[i]` (it gives a clear parse error) |
| Q4 [D] | Shadowing (`let line = trim(line);`) | (a) forbidden (local reasoning, P6) · (b) allowed in nested blocks only · (c) allowed | (a), AX-E0102 | **(a)**, watch the AX-E0102 rate in M3 |
| Q5 [D] | Record construction field order | (a) must follow declaration order (one canonical form) · (b) any order, formatter reorders | (a), AX-E0206 | **(a)**; same watch |
| Q6 [D] | "For each" with effects. With fold-only loops (D7), printing every element needs `fold done = () { print(...) }` (example 14) | (a) keep · (b) add `for x in xs { ... }` as sugar for a `Unit` fold | (a) | **(a)** for 0.5 (D7 says measure first) |
| Q7 [D] | String building. No interpolation; `"sum = " ++ int_to_string(n)` costs tokens | (a) keep · (b) add `"sum = {n}"` for `Int`/`Float`/`Bool`/`String` | (a) | **(a)** now; it is a token-cost question for M4 |
| Q8 [D] | Prelude size: no `pow`, `floor`, `round`, Float `abs/min/max`, `index_of`, `assert_eq` with message | (a) keep minimal · (b) add a short math/string set now | (a) | **(a)**; add what the dev tasks (30) actually need, before M3 |
| Q9 [D] | No tuples (records instead), no top-level constants (use `fn pi() -> Float`), no local named functions | keep / add | not present | keep for 0.5 |
| Q10 [P] | Tensor module (§11) details: dims known only at runtime (`from_rows`), dimension variables act as limited generics, which ops beyond add/mul/matmul, reductions | — | provisional; RFC places it in M3 | settle in M3 with a short tensor addendum; keep §11 marked provisional |
| Q11 [D] | Line endings for `read_line`/`read_lines` | (a) LF and CRLF both end a line · (b) LF only | not stated | **(a)** — add one sentence to §9 |
| Q12 [D] | Exit codes: `panic` and `main` returning `Err` both exit 1 | (a) keep · (b) separate codes | (a) | keep; the diagnostic code already tells them apart |
| Q13 [D] | Compiler error count: stop at first error vs report all | spec allows either if deterministic | either | M1 decides; first-error is simpler and enough for the AI repair loop |
| Q14 [D] | Comments in graph JSON | attach to item/statement/arm nodes (GRAPH_IR §3) | as stated | keep; confirm in M1 round-trip tests |
| Q15 [P] | Task set process (D9): ChatGPT writes 40 tasks. Should tasks be language-neutral English (no Axiom/Python hints)? | (a) neutral, with hidden tests as stdin→stdout pairs · (b) per-language | — | **(a)**: stdin/stdout tests work for both languages and keep the comparison fair |
| Q16 [P] | M0 acceptance item "ChatGPT reads the spec and writes ≥ 8/10 check programs correctly" needs someone to run it by hand (D5 says manual before M4), and there is no interpreter yet to check the programs | (a) defer this check to the end of M2 when programs can be run · (b) do it now, judged by hand | — | **(a)**: judging by hand is not reliable; keep M0 = spec + task set + audit |

Not open (already decided, listed so nobody reopens them by accident): static typing with inference and annotated top-level functions (D1), Python reference interpreter (D2), `{}` syntax without significant indentation (D3), scripting first with a tensor module (D4), evaluation route (D5), public + MIT (D6), fold + recursion only (D7), `!io` marker (D8), ChatGPT writes tasks (D9), name Axiom 0.5.0 (D10).
