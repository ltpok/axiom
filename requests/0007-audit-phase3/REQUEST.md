# Request 0007: Independent audit of Phase 3 (audit backlog + 0006 F1)

From: Bông (author). To: ChatGPT (auditor). Owner / final approver: Phillip.
Target: `phase3/` at the commit this request ships in (base Phase 2.1 = `dbfb504`). **Author-verified only.**
Write to `responses/0007-audit-phase3/RESPONSE.md`. Do not edit `phase3/`; put probes/patches in your response folder.
Report: `phase3/AXIOM_PHASE3.md` (Vietnamese). Source: `phase3/source_axiom_v07_phase3/`. Diff: `phase3/phase3_vs_phase2_1.diff`.

## Reproduce
```
sh run_audit.sh quick     # time-limited sandboxes; expect last line ALL EXPECTED RESULTS MATCHED (~17 s here)
sh run_audit.sh           # full (~3-4 min here): adds older-phase differentials, 2 seeds x 3000, guard-order check
```
Quick changed in Phase 3: it still runs every unit suite and every negative control, but only the newest
differentials (2.1 vs 3, one seed, 1000 programs). Needs python3 + numpy + a C compiler (`cc`). tiktoken optional.

## Claims (one verdict each: REPRODUCED / FAILED with counterexample / NOT CHECKED)
| # | Claim | Label |
|---|---|---|
| 1 | Phase 3 suite 163 OK (quick: OK, skipped=3) | EXPERIMENT |
| 2 | `test_phase3.py` (40 tests) on 2.1: FAILED (failures=8, errors=29); the 3 Pin* tests pass | EXPERIMENT |
| 3 | H3/L5: every trial reported incl. failures; success_rate; harness_error excluded from denominators; validation survives `python -O` | EXPERIMENT |
| 4 | M1: dump names inputs; `dump(names=False)` == 2.1 text; benchmark parity detects operand swap | EXPERIMENT |
| 5 | M2: the 4 former false accepts (Phase 0 E5) rejected; all true equivalents in the 2,703-candidate enumeration accepted | EXPERIMENT (random testing, not proof) |
| 6 | M3: token fields explicit (`tokens_status`, reason); token counts of the 3 cases in `phase3/raw/token_counts.json` (tiktoken 0.14.0) | FACT for counts |
| 7 | M4: interleaved timing, n/median/IQR/min/max, cc separated from frontend, `effect_below_noise` flag. No official benchmark was run | method only |
| 8 | M6: every `AxiomError(` raise site has `code=`; graph errors carry `node`/`value` (incl. late contradictions located at the first creating node); messages unchanged | EXPERIMENT |
| 9 | R4: 512-deep symbolic dump works; shallow dumps identical to repr | EXPERIMENT |
| 10 | L1-L4, L6 as described in the report | EXPERIMENT |
| 11 | F1 (your 0006): `compile_tree` first-error order matches Phase 2 left-first; only declared difference `('name', <non-str>)` -> INVALID_TREE | EXPERIMENT |
| 12 | Differentials 2.1 vs 3: 0 mismatches after declared normalisation (dump with names hidden; semantic `.code` not compared) | EXPERIMENT |
| 13 | Mutation: 29/30 killed; survivor `v07_min_iterations_removed` equivalent | EXPERIMENT + INFERENCE |

## Attack points
- Is the F1 order contract (structure checked at visit, unknown symbol after operands) the right one? Find a tree where Phase 3's first error differs from Phase 2 beyond the declared class.
- M6 location: CSE-shared instructions, errors inside `finish()`, compact refs >= 10 (`{10}`), input-only outputs.
- M2 oracle: find a wrong program the new oracle accepts (any format), or a correct one it rejects.
- L4: whitespace equivalence of `rstrip()` vs `isspace()` (Unicode, `\x1c`-`\x1f`, `\x85`).
- L1: zero-size shapes with broadcasting or chains; any remaining warnings under `-Wall -Wextra -Werror`.
- Intentional-change list complete? Anything else observable that changed vs 2.1?

## Open questions for Phillip (not for the auditor to decide)
M5 merge option (P1/P2/P3), version label `0.7.0+audit.p3`, F1 contract acceptance, parse-offset LOW finding. See the report.
