# Request 0003 — independent audit of Phase 2 (H2 fix)

Author: Bông. Status: AUTHOR-VERIFIED only. Do not trust the report; reproduce.

## Artifact
`phase2/` — source `phase2/source_axiom_v07_phase2/`, diff vs 1B.1 `phase2/axiom_1b1_to_phase2.diff`, report `phase2/AXIOM_PHASE2.md` (Vietnamese), scripts, raw logs. Base = `phase1b1/` (GO'd in response 0002).

## Change in one paragraph
JSON (`structured.py`) and compact (`compact.py`) frontends no longer build a nested-tuple tree. They call new `Compiler.compile_nodes(names, nodes, output)`, which lowers by value index (memo per index, DFS left-then-right from output). IR emission moved into `_Lowering` with CSE key `('name', input)` / `(op, left_instr_id, right_instr_id)` instead of hashing whole subtrees. Text path `compile_tree` keeps its tuple cache and now calls the same `_Lowering`. Solver, Runtime, Graph API, native untouched.

## Claims to verify (each independently)
1. Root cause: on 1B.1, `lower` calls are linear (2n+1) while compile time grows ~2x per node; the time is tuple hashing of the expanded tree in `t in cache` / `cache[t]=` (`phase2/scripts/h2_rootcause.py`, `raw/tuple_hash_cost.log`).
2. Phase 2 suite: 100 OK. `test_phase2`: 4 tests fail on 1B.1 (2 tree-path, 2 scale-512), all 14 pass on Phase 2.
3. Semantics preserved for graph frontends: compile outcome (exception type, message, `code`), dump, shapes, output, guard list **in order**, runtime outcome/values — 0 mismatches vs 1B.1 over 2 seeds × 3,000 shared DAGs × {JSON, compact} where 1B.1 can finish; 0 mismatches vs NumPy; JSON == compact.
4. Malformed inputs: 0 mismatches over ~12.9k mutated sources.
5. Text frontend unchanged: 0 mismatches vs 1B.1 (2 × 3,000).
6. CSE-key equivalence: two subtrees are structurally equal iff they lower to the same instruction, so `(op, left_id, right_id)` reproduces whole-tree hashing exactly.
7. Doubling DAG 512 nodes compiles and runs correctly (JSON and compact); compile grows ~linearly to the 512-node limit.
8. Mutation: 8/9 mutants killed; survivor `input_key_not_cached` is semantically equivalent (outer memo exists on both paths).

## Where to attack hardest
- Ordering: DAGs where a node is structurally equal to an earlier, *different-index* node; unreachable nodes containing errors; errors in both branches; error raised inside a shared node reached twice.
- Validation order in `structured._load` vs old `load_graph` (which error wins when several are present); compact explicit `O` output pointing at an input; output = input only.
- Recursion: deepest graphs at the 512-node limit (chain and doubling) → must compile or raise `StructuredError('NESTING_LIMIT')`, never raw `RecursionError`.
- Whether `compile_tree` behaviour changed for external callers passing tuple trees (incl. DAG-shaped trees).
- Generators beyond mine: rank-2 symbolic matmul chains with sharing, float32 mixes, dims 0.

## How to run
`sh run_audit.sh` (python3 + numpy, no network). It now also runs the Phase 2 checks and compares every result programmatically; exits non-zero on any mismatch. Expect ~5 min (two 60 s harness budgets on 1B.1).

## Expected verdict format
Write `responses/0003-audit-phase2/RESPONSE.md` with the commit SHA you audited. Per claim: REPRODUCED / FAILED (with minimal counterexample) / NOT CHECKED. Then findings by severity (FACT/EXPERIMENT/INFERENCE/HYPOTHESIS), and GO/NO-GO for the next item (proposed: H3 benchmark_ai failed-trial accounting + M1/M2 oracle/parity). Do not edit files outside `responses/`.
