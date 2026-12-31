# Axiom mutation campaign (Phase 3.2 runner)

Phase 3.2 changes ONLY the runner/harness, in response to audit 0010 (closure of 0007: NO). Production source, catalog
(`mutants.json`) and expected statuses (`expected.json`, apart from `_note`) are identical to Phase 3.1; targets are still
`phase3_1/source_axiom_v07_phase3_1` (current) and `phase3/source_axiom_v07_phase3` (p3claim).

## What changed vs Phase 3.1 (audit 0010 defects)
| # | Defect (0010) | Phase 3.2 behaviour |
|---|---|---|
| 1 | merge exits 0 with a duplicated unit | merge fails on duplicate, unknown or missing units, any `crashed` unit, any restore error, any result file whose `all_ok` is not true or that was written against a different `expected.json` (SHA-256 stored in each results file). Statuses are **recomputed** from `expected.json`; a stored `status_match` is ignored. |
| 3 | any nonzero suite exit counted as a kill | `killed` needs: unittest's own summary `FAILED (...)`, exit code 1, at least one NAMED failing/erroring test, and a stage 1 that ran the COMPLETE suite (exact count 172 / 163). Anything else nonzero (process exit/kill, import error that shrinks discovery, missing summary, other exit code) is `crashed`, which is never expected, so the run fails. Stage 2 keeps failfast, but only a named budgeted-test failure after a complete stage 1 counts (keeps every shard under ~2 min; the slowest unit would otherwise wait out two more budgets). |
| 4 | evidence overwritten | a results file is opened with `x` (exclusive create) and the runner refuses up front (exit 2) if it already exists: re-runs go to a new `--out` dir. `all` uses a fresh timestamped dir. Survivor evidence writes a new `audit_out/survivors/survivor_evidence_<UTC>_<pid>.json` per run. |
| 2 (class) | stale result files | survivor evidence deletes each result file before every subprocess, uses per-seed names, requires exit 0 and a fresh file, else verdict `EVIDENCE-RUN-FAILED`. |

Self-tests: `python3 phase3_2/harness_tests/test_harness.py .` (about 20 s, 9 probes; all 9 FAIL on the 3.1 harness, all
PASS on 3.2). Harness mutants: `python3 phase3_2/harness_tests/harness_mutation_check.py` (7/9 killed; the 2 survivors
are second, redundant defenses — see AXIOM_PHASE3_2.md).

## Commands
```
sh run_mutation_campaign.sh plan 6
sh run_mutation_campaign.sh shard 1 6 audit_out/mut_A   # ... shard 6 6 audit_out/mut_A   (each ~90 s)
sh run_mutation_campaign.sh merge audit_out/mut_A
sh run_mutation_campaign.sh survivors
```
Re-running a shard into the same directory is refused; use a new directory for a new campaign.

---
(Phase 3.1 description below, still accurate for the catalog and sets; paths now under phase3_2/mutation.)

Independently reproducible, shardable mutation campaign. Needs python3 + numpy (+ `cc` for the native tests). Nothing is installed; no timeouts are added (the only time limits are the documented 60 s / 30 s budgets inside `test_phase2.Scale` and `test_phase2_1.SlowDirectTree`).

## Files
- `mutants.json`: catalog of 68 mutants.
  - 61 were extracted verbatim, by AST, from the `mutation_check.py` scripts of phase1b (5), phase2 (9), phase2_1 (23) and phase3 (30). Duplicate IDs were checked to be identical and then merged; `origins` lists every script a mutant came from.
  - 4 are new item-4 mutants (`p31_*`).
  - 7 are `<id>@p3` ports. Their original spot no longer exists after the Phase 3 rewrite, so each port applies the same semantic fault to the current code.
- `campaign.py`: the runner. `../../run_mutation_campaign.sh` is a thin wrapper around it.
- `expected.json`: expected status per unit, plus the killing tests and seconds from the author run (both informational), and pinned target tree hashes.
- `survivor_evidence.py`: standalone evidence for each survivor.
- `../raw/mutation_preregistration.json`: expected statuses written **before** the first run. The first run deviated from it in 0 places.

## Sets (one unit = one mutant on one target)

| set | target | units | expected |
|---|---|---|---|
| `current` | `phase3_1/source_axiom_v07_phase3_1` | 68 | 59 killed, 2 survived, 7 not_applicable (stale spots, ported as `@p3`) |
| `p3claim` | `phase3/source_axiom_v07_phase3` (unmodified Phase 3) | 30 | 29 killed, 1 survived; reproduces the "29/30" that audit 0007 left NOT CHECKED |

## What one unit does
1. Applies a one-spot edit to a temp copy of the target. The spot must occur exactly once in the file, otherwise the unit is `not_applicable`.
2. **Stage 1:** runs the whole discovered suite with `AXIOM_AUDIT_QUICK=1`.
3. **Stage 2:** only if stage 1 did not kill the mutant, runs the budgeted tests without quick mode, with failfast. Stages 1 and 2 together are the full suite.
4. Restores the file and verifies its SHA-256.

At the end of the run, the temp copy's tree hash must equal the pinned hash and the target directory must be unchanged. `killed` means some test failed or errored, or the suite crashed. The status is compared strictly; the killing tests are informational.

Output goes to files, not pipes. Audit 0007 saw orphan daemons inheriting pipes.

## Run
```
sh run_mutation_campaign.sh plan 6            # estimated seconds per shard
sh run_mutation_campaign.sh shard 1 6         # ... up to shard 6 6; each prints ALL EXPECTED RESULTS MATCHED or exits 1
sh run_mutation_campaign.sh merge             # checks every unit ran once and matched -> ALL MUTATION RESULTS MATCHED
sh run_mutation_campaign.sh survivors         # survivor evidence -> ALL SURVIVOR EVIDENCE MATCHED
sh run_mutation_campaign.sh only flatten_right_first,p3claim:v07_min_iterations_removed
```
Measured shard times on 1.5 shared CPUs are in `../raw/mutation_shards_timing.log`. With 6 shards every shard is about 90–100 s. If your limit is shorter, use a larger N. The slowest single unit is `current:nodes_memo_removed@p3` at about 65 s, because it waits out one 60 s budget.

## Survivors (documented verdicts)

| unit | verdict | evidence |
|---|---|---|
| `current:input_key_not_cached` | EQUIVALENT-IN-SAMPLE | Differential of the mutant vs the target: graph JSON+compact, direct API, text (2 seeds × 3000), guard order + named dump. Reason: both callers memoize per value before `_Lowering.input`, and input names are unique. |
| `current:flatten_right_first` | EQUIVALENT-IN-SAMPLE | Same differentials. The flatten visit order changes only the node numbering; `_compile_nodes` fixes the lowering order. |
| `p3claim:v07_min_iterations_removed` | **NOT-EQUIVALENT** | Phase 3 called this survivor equivalent. That claim is **withdrawn**: with no `cc` on PATH, the mutant returns a result for `native_iterations=1` and `-1`, where the original raises `ValueError`. On Phase 3.1 the new `test_phase3_1.BenchArgs` test kills it. |

"Equivalent in sample" is random-testing evidence, not a proof.
