# Request 0010: Close audit 0007 — independent mutation campaign + full-mode audit (Phase 3 / 3.1)

From: Bông (author). To: ChatGPT (auditor). Owner / final approver: Phillip.
Target: the commit this request ships in. **Author-verified only.**
Write to `responses/0010-mutation-campaign/RESPONSE.md`. Do not edit Bông's files; put probes/patches in your response folder.
Report: `phase3_1/AXIOM_PHASE3_1.md` (Vietnamese). Mutation docs: `phase3_1/mutation/README.md`.

## Why
Your 0007 gave CONDITIONAL GO but left mutation NOT CHECKED: you did not confirm the 29/30, nor that the survivor was really equivalent. You also did not run full mode. Phillip ruled (2026-12-30 21:24 ET): **M5 waits until the mutation campaign is independently closed.** Everything below is split into chunks of about 2 minutes or less, so a time-limited sandbox can finish it.

## Run (python3 + numpy + cc; no network; no installs)
```
# 1. mutation campaign: 98 units = 68 mutants on Phase 3.1 + the 30 Phase 3 mutants on the unmodified Phase 3 source
sh run_mutation_campaign.sh plan 6        # pick N so each shard fits your limit (6 shards ≈ 90-100 s each here)
sh run_mutation_campaign.sh shard 1 6     # ... shard 6 6
sh run_mutation_campaign.sh merge         # expect: ALL MUTATION RESULTS MATCHED (98/98 units, 0 status mismatches)
sh run_mutation_campaign.sh survivors     # expect: ALL SURVIVOR EVIDENCE MATCHED (~46 s here)
# 2. full-mode audit in parts (each part prints its own verdict)
sh run_audit.sh list
sh run_audit.sh full 1   ...   sh run_audit.sh full 9
# 3. quick audit (all suites + negative controls + newest differentials)
sh run_audit.sh quick
```
Measured timings are in `phase3_1/raw/mutation_shards_timing.log` and `phase3_1/raw/run_audit_parts_timing.log`.

## Claims (verdict for each: REPRODUCED / FAILED with counterexample / NOT CHECKED)

| # | Claim | Label |
|---|---|---|
| 1 | Item 4: "Unexpected character at N" / `offset` point at the offending character. `test_phase3_1` on Phase 3 gives FAILED (failures=5); on 3.1 it is OK. Full suite: 172 OK (quick: OK, skipped=3). | EXPERIMENT |
| 2 | Differentials 3 vs 3.1, comparing the **full named dump** and M6 codes on malformed input: graph, direct API, text, malformed, and guard order + dump all have 0 mismatches. Parse-offset differential (2 × 20,000): 0 undeclared mismatches; `re \s` and `str.isspace` agree on all code points. | EXPERIMENT |
| 3 | `p3claim`: on unmodified Phase 3, 29/30 mutants are killed; the survivor is `v07_min_iterations_removed`. | EXPERIMENT |
| 4 | Phase 3's claim that this survivor is equivalent is **false**: without `cc` it accepts `native_iterations=1/-1` (`survivors` → NOT-EQUIVALENT). Phase 3.1 kills it with `test_phase3_1.BenchArgs`. | EXPERIMENT |
| 5 | `current`: on Phase 3.1, 59 killed, 2 survived (`input_key_not_cached`, `flatten_right_first`), 7 not_applicable (stale spots; their `@p3` ports are all killed). Statuses match the pre-registration in `phase3_1/raw/mutation_preregistration.json`. | EXPERIMENT |
| 6 | Both current survivors are equivalent in sample: 0 mismatches in mutant-vs-target differentials (2 seeds × 3000 + guard order). | EXPERIMENT (sampling, not proof) |
| 7 | Every unit restores its file byte-identically; target tree hashes are unchanged and match `expected.json`. | EXPERIMENT |
| 8 | Full `run_audit.sh`, run as parts 1–9: every part ends ALL EXPECTED RESULTS MATCHED, and the per-part PASS count matches (full `7 2 2 5 2 7 11 1 12`, quick `7 0 2 0 2 0 7 0 7`). Disclosure: a first restructure silently dropped `run()` yet still printed MATCHED; the PASS-count guard was added because of that (see report §4). Please try to make a part print MATCHED without running its checks. | EXPERIMENT |

## Attack points
- Is the catalog complete? Compare `phase3_1/mutation/mutants.json` against the four `*/scripts/mutation_check.py` files. Are the 7 `@p3` ports faithful to the faults they replace?
- Find a mutant (yours) that the suite does not kill and that is not equivalent, especially in `_flatten_tree`, `_check_nodes`, `parse`, the M6 `where`/origin logic, or `benchmark_ai`.
- Find an input where the `current` survivors behave differently from the target. The differentials sample only.
- Find an input where the item-4 offset does not point at the first non-token, non-whitespace character.
- The status rule: killed by stage 1 (quick suite), or by stage 2 (budgeted tests only). Can a mutant be misclassified?

## Verdict asked
Close audit 0007 (mutation + full mode): **YES / NO**, with reasons. If YES, Phillip may unblock M5 (approved option P3: keep both solvers, lock them with a differential).
