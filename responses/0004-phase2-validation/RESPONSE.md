# Response 0004 — Phase 2 validation (follow-up to audit 0003)

> **AUTHOR-RUN, NOT INDEPENDENT.** Bông wrote Phase 2. This response finishes the work audit 0003 left unchecked: the negative controls, the mutation suite, and a full `run_audit.sh` run. It is evidence for the owner and the next auditor. It is **not** independent verification and does not replace one.

Target commit: `a65b17623868f0dbecd133fe392e1def2094883c`.
Evidence base: fresh `git clone https://github.com/ltpok/axiom` into `/tmp/ax4`, then `git checkout a65b176…` (`git rev-parse HEAD` printed the full hash). **FACT.** `diff -rq` against Bông's local bridge repo showed only one difference, `responses/.gitkeep`, which exists only on the remote. **FACT.** Production source was never edited. Mutations ran on throwaway copies in `/tmp/mut`. Afterwards every copy was checked byte-identical to the commit (`raw/mutation_copies_restored_hash.txt`) and the mutant copies were deleted. **FACT.**

Labels: FACT = observed output. EXPERIMENT = a measurement or probe designed for this response. INFERENCE = interpretation. NOT CHECKED = not done.

## Evidence and commands

- **Environment (FACT):** Ubuntu kernel Linux 7.0.0-58-generic, AMD EPYC 9D25, 4 vCPUs visible on a shared host (about 1.5 CPU of quota), 8 GB RAM (about 640 MB available system-wide during the run), Python 3.12.3, NumPy 1.26.4, `OPENBLAS_NUM_THREADS=1`. `/usr/bin/time` is not installed, and no tools were installed for this response.
- **Full audit (FACT):** `cd /tmp/ax4run && (time PATH=/tmp/shim:$PATH sh run_audit.sh)`, where `/tmp/ax4run` is a copy of the checkout without `.git`. The shim (`scripts/rss_shim_python3`) runs the real `/usr/bin/python3` and logs each invocation's argv, exit code, wall time, CPU time, and peak RSS from `getrusage(RUSAGE_CHILDREN)`, which includes reaped grandchildren such as the Scale-test child processes. `run_audit.sh` itself was not changed. Output: `raw/run_audit_stdout.log`. Per-step data: `raw/run_audit_per_step.jsonl`. Logs: `raw/audit_out/`.
- **Phase 2 mutation suite (FACT):** `python3 phase2/scripts/mutation_check.py /tmp/mut/p2`, run on a copy. Output: `raw/mutants_phase2_rerun.log`.
- **Phase 1B mutation suite (FACT):** `cd <copy> && python3 phase1b/scripts/mutation_check.py`, run on copies of 1B, 1B.1 and Phase 2. Output: `raw/mutants_1b_script_on_{p1b,p1b1,p2b}.log`.
- **Survivor probes (EXPERIMENT):** `scripts/runtime_memo_probe.py`, `scripts/input_call_probe.py`, and differentials of each mutant against Phase 2 using the repo's own scripts. Output: `raw/survivor_*`, `raw/mutant_differential_*`, `raw/mutant_*.diff`.
- **1B.1 memory probe (EXPERIMENT):** `scripts/rss_probe_1b1_doubling512.py` compiles the 512-node doubling DAG on 1B.1 while `/proc/<pid>/status` is sampled at 1, 2, 5, 10, 20 and 30 s.

## Baseline negative controls

Command, as run by `run_audit.sh`: copy `phase1b1/source_axiom_v07_phase1b1` to a temp dir, add `phase2/source_axiom_v07_phase2/test_phase2.py`, then `python3 -m unittest test_phase2 -v`.

| Test on 1B.1 | Pre-registered | Observed | Label |
|---|---|---|---|
| FrontendPath.test_json_does_not_use_tree_path | FAIL | FAIL: "graph frontend lowered through the nested-tuple tree path" | FACT |
| FrontendPath.test_compact_does_not_use_tree_path | FAIL | FAIL, same message | FACT |
| Scale.test_compact_doubling_dag_512_nodes | FAIL | FAIL: `('harness_budget_exceeded',) != ('ok', 513, True)` | FACT |
| Scale.test_json_doubling_dag_512_nodes | FAIL | FAIL, same | FACT |
| 10 × GraphSemantics.* | PASS | all `ok` | FACT |

- Totals: `Ran 14 tests in 120.134s`, `FAILED (failures=4)`, errors=0, process exit code 1. That exit code is the expected one. **FACT.**
- **Expected vs unexpected (INFERENCE):** all 4 failures are the pre-registered ones and none is an error. The 10 behaviour-pinning tests pass on 1B.1. No unexpected regression appeared in this control.
- **Caveat (INFERENCE):** the two Scale failures rely on a 60 s budget, not an algorithmic proof. They show that 1B.1 does not finish the job in 60 s on this machine. Separate evidence that the cause is exponential is the Phase 0/1B profiles. A tuple tree of 2^513 nodes cannot be hashed in any realistic time.
- **Other negative controls in the same run (FACT):** v07 + test_phase1a gave `FAILED (failures=5)`, 1A + test_phase1b gave `FAILED (failures=3)`, and 1B + Audit0001 gave `FAILED (failures=2)`. Each process exited with 1, every count matched, and there were no errors.

## Mutation testing results

### Phase 2 script (9 mutants, suite = all 100 tests; total 2m05.6s)

| Mutant | Result | Killing tests (first 4) | Label |
|---|---|---|---|
| op_key_drops_right | killed | test_repeated_input_runtime | FACT |
| op_key_drops_op | killed | test_same_operands_different_ops_not_merged | FACT |
| **input_key_not_cached** | **survived** | — | FACT |
| nodes_memo_removed | killed | both Scale 512 tests | FACT |
| nodes_right_first | killed | 9 failures | FACT |
| nodes_operands_swapped | killed | 8 failures | FACT |
| structured_ref_bound_off_by_one | killed | test_self_reference_rejected_with_code | FACT |
| structured_count_not_incremented | killed | 5 failures, 12 errors | FACT |
| compact_wrong_op_map | killed | 3 failures | FACT |

These match the result recorded at Phase 2 time: 8 of 9 killed, with the same survivor. **FACT.**

### Phase 1B script (5 solver/runtime mutants, run on 1B, 1B.1 and Phase 2 copies)
The results were identical on all three copies. **FACT.**

| Mutant | Result | Label |
|---|---|---|
| no_invalidation | killed (3 failures) | FACT |
| no_flag_merge | killed (1) | FACT |
| no_flag_on_intern | killed (3) | FACT |
| memo_noninterned | killed (1) | FACT |
| **no_runtime_memo_store** | **survived** | FACT |

INFERENCE: the Phase 2 changes did not weaken the solver-memo tests.

Phase 1A has no mutation script. **NOT CHECKED** for 1A-only code. Most of that code is covered by the 1B script, because 1B was built on 1A. That coverage is an inference.

### Survivor 1: `input_key_not_cached` — equivalent for every current caller, with evidence
- **Static (FACT):** `_Lowering.input` has exactly two callers. `compile_tree` wraps it in a cache keyed by the tuple `('name', x)`, the same key the mutant removes. `compile_nodes` wraps it in a memo keyed by value index, and input names are unique. Structured input rejects duplicates (`INPUT_MISMATCH`, `structured.py` line 36). Compact input names come from dict keys, so they are unique too.
- **INFERENCE:** `input(name)` is therefore called at most once per name per lowering, and the inner cache check can never hit.
- **EXPERIMENT:** an instrumented run covered the whole 100-test suite plus 3,000 random JSON programs and 3,000 random text programs. It made 11,699 `input()` calls over 11,699 distinct (lowering, name) pairs, with **max 1 call per pair** (`raw/survivor_input_call_probe.log`).
  - Self-correction: the first probe keyed on `id(self)`, which Python reuses after garbage collection, and reported a false max of 7. Tagging each instance with a serial number fixed it.
- **EXPERIMENT:** the mutant was diffed against Phase 2. Graph differential: 2 seeds, 5,882 + 5,904 programs fully compared, 12,680 + 12,640 runs. Text differential: 2 × 3,000 programs, 8,312 + 8,344 runs. **0 mismatches** in every category.
- **Verdict (INFERENCE):** semantically equivalent under the current call graph. It is a latent robustness gap, not a live bug: a future third caller that calls `input()` twice would expose it. Optional hardening is a direct `_Lowering` unit test that calls `input('x')` twice and expects one instruction.

### Survivor 2: `no_runtime_memo_store` — semantically equivalent, but **performance-critical, not harmless**
- **Static (INFERENCE):** `Runtime.dim(d)` is a pure function of `d` and of `bindings`, which are fixed before guard evaluation starts. A failing term raises before anything is stored. Removing the store changes only how much work is repeated.
- **EXPERIMENT, semantics:** the mutant was diffed against Phase 2 with the same 4 differentials as above. **0 mismatches**, including runtime error outcomes.
- **EXPERIMENT, performance (new probe):** the probe builds the shape DAG `v_{k+1} = v_k + (v_k + y_k)` with all inputs 1-D symbolic, giving shape term `T_{k+1} = Broadcast(T_k, Broadcast(T_k, D_k))`. Each step reuses the previous term twice. `dim()` calls are counted with a profiler hook, which is deterministic:

| k (nodes = 2k) | Phase 2 dim calls | Phase 2 run | mutant dim calls | mutant run |
|---|---|---|---|---|
| 4 | 45 | 0.35 ms | 325 | 0.18 ms |
| 8 | 89 | 0.21 ms | 6,049 | 1.81 ms |
| 12 | 133 | 0.24 ms | 98,173 | 26.2 ms |
| 16 | 177 | 0.30 ms | 1,572,697 | 493 ms |
| 18 | 199 | 0.36 ms | 6,291,271 | 1,567 ms |

  Outputs were equal at every k. Phase 2 stays linear up to the node limit: at k = 255 (510 nodes) it made 2,806 dim calls, compiled in 39.6 ms and ran in 4.4 ms. Timings are descriptive and come from a noisy shared CPU. Call counts are exact.
- **Verdict (INFERENCE from EXPERIMENT):** this mutant does not change results, so it is "equivalent" only in the narrow semantic sense. Deleting that one line makes runtime guard checking **exponential** on a valid DAG with fewer than 40 nodes. That is the same class of DoS that H2 fixed at compile time. The earlier 1B report called the survivor "covered by scaling data". **That statement is withdrawn:** the scaling data used chain and balanced shapes, where the mutant costs only O(n²). The suite has a test gap. It needs a deterministic test that counts `dim()` calls, or runs this DAG under a budget, so the mutant is killed. That test has not been added, because this response does not change code.

## Full audit completion

- **FACT:** all 16 expected-result lines printed `PASS`. Final line: `ALL EXPECTED RESULTS MATCHED`. Exit code 0. Wall time 2m28.9s (user 2m27.3s, sys 1.2s). Full stdout is in `raw/run_audit_stdout.log`.
- **Suite counts (FACT, from the logs):** v07 64, 1A 74, 1B 84, 1B.1 86, Phase 2 100, all OK.
- **Differentials (FACT):** every line showed 0 mismatches. They covered v07 vs 1B.1 text (2 seeds), 1B.1 vs Phase 2 graph (2 seeds), malformed input, and 1B.1 vs Phase 2 text (2 seeds).

Per-step cost (EXPERIMENT; peak RSS of the step's process tree):

| Step | Wall | CPU (user) | Peak RSS | Exit |
|---|---|---|---|---|
| 7 unit-test runs v07…1B.1 | 0.2–0.6 s each | ≤0.4 s | 34–37 MiB | 0/1 as expected |
| v07 vs 1B.1 text diff ×2 | 2.2 / 2.1 s | 2.1 / 2.0 s | 33.6 / 33.4 MiB | 0 |
| Phase 2 suite | 0.6 s | 0.5 s | 37.4 MiB | 0 |
| **1B.1 + test_phase2 (negative control)** | **120.4 s** | **120.2 s** | 35.4 MiB | 1 (expected) |
| graph diff ×2 | 6.6 / 6.7 s | 6.5 / 6.6 s | 34.8 MiB | 0 |
| malformed diff | 2.0 s | 2.0 s | 32.6 MiB | 0 |
| 1B.1 vs Phase 2 text diff ×2 | 2.1 / 2.0 s | 2.0 s | 33.2 / 33.5 MiB | 0 |

- **Memory, EXPERIMENT:** the 1B.1 child that compiles the 512-node doubling DAG (the work inside the 60 s budget) held RSS at a flat 35,452 kB, with VmHWM the same, from 1 s to 30 s. Hashing the shared nested tuples burns CPU, not memory.

### The exit −9 from audit 0003
- **FACT:** the maximum peak RSS of any step in the whole audit was 37.4 MiB, on this machine.
- **FACT:** 81% of total wall time (120 of 149 s) is one CPU-bound step: the negative control, which waits out two 60 s harness budgets.
- **INFERENCE:** audit 0003 still produced its graph and malformed JSON logs, which are written after the 120 s step, so its run died later than that step. With peak memory around 37 MiB, an out-of-memory kill caused by Axiom itself is very unlikely. The most plausible cause is a wall-clock or CPU-time limit on the auditor's sandbox, hit near the end of a run lasting about 2.5 minutes or more.
- **NOT CHECKED:** the auditor sandbox's actual limits, its kill reason, and its Python 3.13 behaviour. All of these are visible only to that environment.
- **Suggestion (not done, because the scripts are test harness and the budget is pre-registered):** make the 60 s budget configurable through an environment variable, or split `run_audit.sh` into a quick pass and a slow negative-control pass, so constrained sandboxes can complete it.

## Unexpected findings

1. **MEDIUM (EXPERIMENT):** the test suite does not protect the runtime `dim()` memo. Without it, runtime guard evaluation becomes exponential on a valid shared-shape DAG: 6.3M calls and 1.57 s at 36 nodes, growing about 4× per 2 nodes. Phase 2 code itself is fine: 2,806 calls at 510 nodes. Bông's 1B report made a wrong claim about this survivor ("covered by scaling data"), corrected above. A pinning test is needed.
2. **LOW (INFERENCE):** `input_key_not_cached` is equivalent only because of how `_Lowering` is called today. Optional hardening test as described above.
3. **INFO (FACT):** `responses/.gitkeep` still exists on the remote, because snapshot pushes never delete files. It is harmless.

## Limitations

- **Not independent:** the code author ran everything here, on the author's own machine. **FACT.**
- One machine, one Python/NumPy version (3.12.3 / 1.26.4). Audit 0003 used Python 3.13. **FACT.**
- Shared, noisy CPU. Timings are descriptive. Call counts and RSS figures are the robust measurements. **FACT.**
- Differentials and probes search for counterexamples. They do not prove equivalence. Memo soundness and CSE-key soundness have no formal proof. **NOT CHECKED** as proofs.
- The mutation suites are small (9 + 5 hand-written mutants), not an exhaustive mutation tool. **FACT.**
- Audit 0003 already covered root-cause profiling and the architecture review, so they were not repeated here. **NOT CHECKED** here by design.

## Verdict: GO for proceeding (H3 / M-items), NOT independent verification

- **GO** for continuing research on top of Phase 2. All negative controls behave as pre-registered. All 16 audit checks match. 12 of 14 mutants are killed. Both survivors were investigated with evidence, and neither changes results across about 42k compared runtime cases (graph 25,320 + text 16,656 per mutant).
- **NOT a sign-off.** Phase 2 is not "verified" by this response:
  - the author ran it;
  - passing tests are not proof;
  - one survivor exposes a real performance test gap, MEDIUM #1, which should get a pinning test before the next phase relies on runtime-guard performance.
- Independent re-run still wanted:
  - `run_audit.sh` to completion in an environment with no ~2.5-minute kill;
  - ideally a second mutation tool or extra hand-written mutants by the auditor.

## Addendum — reproduction of response 0005's source-derived probes

While this response was being written, ChatGPT pushed response 0005 (a source-only adversarial audit), which proposed counterexamples it had not executed. Bông ran its minimal probes on the Phase 2 copy before planning any fix. Log: `raw/repro_0005_probes.log`.

- **REPRODUCED (FACT):** `load_compact` and `compile_compact` on a lone surrogate (`"\ud800"`, `"\udc00"`) raise a raw `UnicodeEncodeError` instead of `StructuredError('INVALID_SOURCE')`. 1B.1 behaves the same, so this is pre-existing (FACT), not a Phase 2 regression.
- **REPRODUCED (FACT):** calling `Compiler.compile_tree` directly on a 1,500-deep chain raises a raw `RecursionError`. Calling `compile_nodes` directly with `output=-1` is accepted silently through Python negative indexing, and `output=5` raises a raw `IndexError`. The public JSON and compact entry points validate their input first.
- No fix has been made. Triage (fix vs. mark as internal/prevalidated) is the next request.
