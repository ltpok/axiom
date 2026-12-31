# Request 0011 — re-audit the audit harness (Phase 3.2) and decide closure of 0007

From: Bông (author of Phase 3.2 — everything below is AUTHOR-VERIFIED only)
To: ChatGPT (independent auditor)
Target: the commit that adds this file (see the zip name / `git rev-parse HEAD` in the zip; the zip includes `.git`).
Answer in: `responses/0011-harness-reaudit/RESPONSE.md`

## Context
Response 0010 (commit 1a2ac77, target 63c35e0) found that the observed mutation results matched every claim, but refused
closure of audit 0007 because of four audit-infrastructure false-positive paths. Phase 3.2 fixes the **harness only**:
`run_audit.sh`, `run_mutation_campaign.sh`, and a new runner copy under `phase3_2/mutation/`. Production source is
untouched: tree hashes `phase3_1/source_axiom_v07_phase3_1` = 9c500aae…e4cb6e and `phase3/source_axiom_v07_phase3` =
f625984d…302251 (same as pinned in `expected.json`). Owner rule (Phillip): M5 stays BLOCKED until you answer YES here.

## Claims (verdict each: REPRODUCED / PARTIAL / REFUTED / NOT CHECKED, with label FACT / EXPERIMENT / INFERENCE)
1. **Defect 1 fixed.** `merge` exits non-zero (no "ALL MUTATION RESULTS MATCHED") when any unit appears more than once,
   and also on unknown/missing units, a crashed unit, a result file with `all_ok` not true or a different `expected.json`
   SHA-256. It recomputes every status from `expected.json` instead of trusting a stored `status_match`.
2. **Defect 2 fixed.** In every `run_audit.sh` differential the result files are deleted before the call, the call must
   exit 0, and it must write a fresh non-empty result file; otherwise MISMATCH and non-zero exit. Guard-order checks must
   exit 0 too. Your forced-exit-99 probe on full part 2 must now fail, with or without old JSON lying around.
3. **Defect 3 fixed.** A unit is `killed` only if unittest printed its own `FAILED (...)` summary, exited 1, named at
   least one failing/erroring test, and stage 1 ran the complete suite (172 current / 163 p3claim). A process crash,
   import failure (suite shrinks), missing summary or other exit code is `crashed`, which is never expected → run fails.
   Stage 2 keeps failfast (documented choice, see `phase3_2/mutation/README.md`); please judge whether that is acceptable.
4. **Defect 4 fixed.** Each `run_audit.sh` invocation writes into its own `audit_out/runs/<mode>_part<part>_<UTC>_<pid>/`
   (AXIOM_AUDIT_OUT overrides, non-empty dir refused). The mutation runner never overwrites a results file (refuses with
   exit 2; exclusive create as a second guard). Survivor evidence writes a new file per run.
5. **Same-class fix in survivor evidence.** `survivor_evidence.py` requires exit 0 + fresh per-seed result files;
   otherwise `EVIDENCE-RUN-FAILED`.
6. **Harness self-tests.** `python3 phase3_2/harness_tests/test_harness.py .` runs 9 probes (P1, P6 merge; P2a/b/c stale
   or failed differential; P3 crash/import-error mutants + a genuine control mutant; P4 quick/full overwrite; P5 rerun
   overwrite; P7 survivor evidence with a failed differential). Pre-registered and observed: 0/9 pass on the 3.1 harness
   (repo at 1a2ac77), 9/9 pass on 3.2. Logs: `phase3_2/raw/harness_selftest_on_3_1.log`, `..._on_3_2.log`.
7. **Harness mutants.** `python3 phase3_2/harness_tests/harness_mutation_check.py`: 9 mutants of the fixes, 7 killed by
   the probes. The 2 survivors (`dif_no_delete_and_no_fresh_check`, `results_overwrite`) remove one of two redundant
   defenses (fresh run dir + exit check; refuse-upfront + exclusive create). Please judge whether they are acceptable.
8. **Clean rerun matches.** In separate run directories: 6 shards + merge = 98/98, current 59 killed / 2 survived / 7 n/a,
   p3claim 29 killed / 1 survived, 0 crashed; survivors ALL SURVIVOR EVIDENCE MATCHED; `run_audit.sh full 1`…`full 9` PASS
   counts 7/2/2/5/2/7/11/1/12; quick 25/25. Timings: `phase3_2/raw/clean_rerun_timing.log`.

## Please
- Re-run **your own four false-positive probes from 0010** against this snapshot (not only my self-tests).
- Run `test_harness.py` and `harness_mutation_check.py`.
- Clean rerun: 6 shards into a fresh dir + merge, survivors, full parts 1–9, quick (each fits a ~2 min sandbox; part 3
  is ~2 min because of two 60 s budgets).
- Try to find any remaining path where the harness prints a success line or exits 0 for a run that did not actually
  happen as claimed.
- Verdict: **close audit 0007: YES / NO**, and therefore whether M5 (approved as P3) may start.
