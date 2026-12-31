#!/bin/sh
# Self-contained reproduction for auditors without GitHub network access. Needs python3 + numpy only.
# Usage: sh run_audit.sh [full|quick]   (default full, ~3 min on 1.5 shared CPUs)
# quick (Phase 2.1, audit 0003/0004 exit -9 = likely sandbox time limit): skips the budgeted negative-control tests
# that wait out 60 s / 30 s harness budgets on old code; expectations below switch accordingly.
# Phase 3: to stay under ~60 s, quick runs every unit suite and every negative control, but only the LATEST
# differentials (Phase 2.1 vs Phase 3, one seed, 1000 programs). Older-phase differentials run in full mode only.
set -u; MODE=${1:-full}; FAIL=0; export OPENBLAS_NUM_THREADS=1; R=$(cd "$(dirname "$0")" && pwd); O="$R/audit_out"; mkdir -p "$O"
# run <name> <expected last line> <dir> [unittest args]; exits non-zero at the end if any line differs (audit 0002 LOW finding)
run() { name=$1; want=$2; dir=$3; shift 3; (cd "$dir" && python3 -m unittest "$@" -v) > "$O/$name.log" 2>&1; got=$(tail -1 "$O/$name.log")
  if [ "$got" = "$want" ]; then echo "PASS $name: $got"; else echo "MISMATCH $name: got '$got' want '$want'"; FAIL=1; fi; }
T=$(mktemp -d)
cp -r "$R/baseline" "$T/v07"; rm -f "$T/v07/AXIOM_PHASE0_AUDIT.md"
run v07_suite "OK" "$T/v07"                                                   # expect 64 OK
cp "$R/phase1a/source_axiom_v07_phase1a/test_phase1a.py" "$T/v07/"; run v07_test_phase1a "FAILED (failures=5)" "$T/v07" test_phase1a     # expect 5 failures
run p1a_suite "OK" "$R/phase1a/source_axiom_v07_phase1a"                      # expect 74 OK
cp -r "$R/phase1a/source_axiom_v07_phase1a" "$T/p1a"; cp "$R/phase1b/source_axiom_v07_phase1b/test_phase1b.py" "$T/p1a/"; run p1a_test_phase1b "FAILED (failures=3)" "$T/p1a" test_phase1b   # expect 3 failures
run p1b_suite "OK" "$R/phase1b/source_axiom_v07_phase1b"                      # expect 84 OK
cp -r "$R/phase1b/source_axiom_v07_phase1b" "$T/p1b"; cp "$R/phase1b1/source_axiom_v07_phase1b1/test_phase1b.py" "$T/p1b/"; run p1b_test_audit0001 "FAILED (failures=2)" "$T/p1b" test_phase1b.Audit0001   # expect 2 failures
run p1b1_suite "OK" "$R/phase1b1/source_axiom_v07_phase1b1"                   # expect 86 OK
if [ "$MODE" != quick ]; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 "$R/phase1b/scripts/differential_old_vs_new.py" "$T/v07" "$R/phase1b1/source_axiom_v07_phase1b1" 3000 $sd > diff_seed$sd.log 2>&1 && mv differential_result.json diff_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS differential v07 vs 1B.1 seed $sd: 0 mismatches"; else echo "MISMATCH differential seed $sd: $bad"; FAIL=1; fi; done
fi
# ---- Phase 2 (H2: graph frontends lowered by node ID) ----
run p2_suite "OK" "$R/phase2/source_axiom_v07_phase2"                          # expect 100 OK
cp -r "$R/phase1b1/source_axiom_v07_phase1b1" "$T/p1b1"
if [ "$MODE" = quick ]; then export AXIOM_AUDIT_QUICK=1; cp "$R/phase2_1/source_axiom_v07_phase2_1/test_phase2.py" "$T/p1b1/"   # same tests + quick skip
  run p1b1_test_phase2 "FAILED (failures=2, skipped=2)" "$T/p1b1" test_phase2   # quick: 2 FrontendPath failures, Scale skipped
else cp "$R/phase2/source_axiom_v07_phase2/test_phase2.py" "$T/p1b1/"
  run p1b1_test_phase2 "FAILED (failures=4)" "$T/p1b1" test_phase2               # expect 4 failures (~2 min: two 60 s harness budgets)
fi
if [ "$MODE" != quick ]; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_graph.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_graph_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS graph differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential seed $sd: $bad"; FAIL=1; fi; done
(cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_malformed.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 5 > diff_malformed.log 2>&1)
bad=$(python3 -c "import json;print(json.load(open('$O/diff_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then echo "PASS malformed-input differential: 0 mismatches"; else echo "MISMATCH malformed differential: $bad"; FAIL=1; fi
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase1b/scripts/differential_old_vs_new.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_text_p2_seed$sd.log 2>&1 && mv differential_result.json diff_text_p2_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_text_p2_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS text differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH text differential seed $sd: $bad"; FAIL=1; fi; done
fi
# ---- Phase 2.1 (audit 0005 + 0004 fixes) ----
P21="$R/phase2_1/source_axiom_v07_phase2_1"; P2="$R/phase2/source_axiom_v07_phase2"
if [ "$MODE" = quick ]; then run p21_suite "OK (skipped=3)" "$P21"; else run p21_suite "OK" "$P21"; fi          # 123 tests
cp -r "$P2" "$T/p2"; cp "$P21/test_phase2_1.py" "$T/p2/"
if [ "$MODE" = quick ]; then run p2_test_phase2_1 "FAILED (failures=5, errors=9, skipped=1)" "$T/p2" test_phase2_1
else run p2_test_phase2_1 "FAILED (failures=6, errors=9)" "$T/p2" test_phase2_1; fi                           # 15 expected failures (~30 s budget in full)
if [ "$MODE" != quick ]; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_graph.py" "$P2" "$P21" 3000 $sd > diff21_graph_seed$sd.log 2>&1 && mv diff_graph_seed$sd.json diff21_graph_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff21_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS graph differential Phase 2 vs 2.1 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential 2.1 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$R/phase2_1/scripts/differential_direct_api.py" "$P2" "$P21" 3000 $sd > diff21_direct_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_direct_api_seed$sd.json'))['stats'];print(sum(d[k] for k in ('nodes_mismatch','tree_mismatch','tree_vs_nodes_mismatch','run_mismatch','numpy_mismatch','new_not_axiomerror')))")
  if [ "$bad" = "0" ]; then echo "PASS direct-API differential Phase 2 vs 2.1 seed $sd: 0 mismatches, 0 non-AxiomError"; else echo "MISMATCH direct-API seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$R/phase1b/scripts/differential_old_vs_new.py" "$P2" "$P21" 3000 $sd > diff21_text_seed$sd.log 2>&1 && mv differential_result.json diff21_text_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff21_text_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS text differential Phase 2 vs 2.1 seed $sd: 0 mismatches"; else echo "MISMATCH text 2.1 seed $sd: $bad"; FAIL=1; fi; done
(cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_malformed.py" "$P2" "$P21" 3000 5 > diff21_malformed.log 2>&1 && mv diff_malformed.json diff21_malformed.json)
bad=$(python3 -c "import json;print(json.load(open('$O/diff21_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then echo "PASS malformed-input differential Phase 2 vs 2.1: 0 mismatches"; else echo "MISMATCH malformed 2.1: $bad"; FAIL=1; fi
fi
# ---- Phase 3 (audit backlog H3, M1-M4, M6, R4, L1-L6 + audit 0006 F1) ----
P3="$R/phase3/source_axiom_v07_phase3"; S3="$R/phase3/scripts"
if [ "$MODE" = quick ]; then run p3_suite "OK (skipped=3)" "$P3"; else run p3_suite "OK" "$P3"; fi            # 163 tests
cp -r "$P21" "$T/p21"; cp "$P3/test_phase3.py" "$T/p21/"
run p21_test_phase3 "FAILED (failures=8, errors=29)" "$T/p21" test_phase3   # 37 non-Pin tests fail on 2.1, 3 Pin* pass
if [ "$MODE" = quick ]; then SEEDS=20261230; K=1000; else SEEDS="20261230 7"; K=3000; fi
for sd in $SEEDS; do
  (cd "$O" && python3 -W ignore "$S3/differential_graph.py" "$P21" "$P3" $K $sd > diff3_graph_seed$sd.log 2>&1 && mv diff_graph_seed$sd.json diff3_graph_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS graph differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S3/differential_direct_api.py" "$P21" "$P3" $K $sd > diff3_direct_seed$sd.log 2>&1 && mv diff_direct_api_seed$sd.json diff3_direct_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_direct_seed$sd.json'))['stats'];print(sum(d[k] for k in ('nodes_mismatch','tree_mismatch','tree_vs_nodes_mismatch','run_mismatch','numpy_mismatch','new_not_axiomerror')))")
  if [ "$bad" = "0" ]; then echo "PASS direct-API differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH direct-API 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S3/differential_old_vs_new.py" "$P21" "$P3" $K $sd > diff3_text_seed$sd.log 2>&1 && mv differential_result.json diff3_text_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_text_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS text differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH text 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 "$S3/f1_tree_first_error.py" "$P2" "$P21" "$P3" $K $sd > diff3_f1_seed$sd.log 2>&1 && mv f1_tree_first_error.json diff3_f1_seed$sd.json)
  bad=$(python3 -c "import json;print(json.load(open('$O/diff3_f1_seed$sd.json'))['stats']['mismatch_other'])")
  if [ "$bad" = "0" ]; then echo "PASS F1 tree first-error order vs Phase 2 seed $sd: 0 undeclared mismatches"; else echo "MISMATCH F1 seed $sd: $bad"; FAIL=1; fi
done
(cd "$O" && python3 -W ignore "$S3/differential_malformed.py" "$P21" "$P3" $K 5 > diff3_malformed.log 2>&1 && mv diff_malformed.json diff3_malformed.json)
bad=$(python3 -c "import json;print(json.load(open('$O/diff3_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then echo "PASS malformed-input differential 2.1 vs 3: 0 mismatches"; else echo "MISMATCH malformed 3: $bad"; FAIL=1; fi
if [ "$MODE" != quick ]; then (cd "$O" && python3 "$S3/guard_order_and_dump.py" "$P21" "$P3" > diff3_guard_order.log 2>&1)
  if grep -q "different=0" "$O/diff3_guard_order.log"; then echo "PASS guard order + dump 2.1 vs 3: identical"; else echo "MISMATCH guard order 3"; FAIL=1; fi; fi
find "$R" -name __pycache__ -exec rm -rf {} + 2>/dev/null; rm -rf "$T"
[ $FAIL -eq 0 ] && echo "ALL EXPECTED RESULTS MATCHED" || echo "SOME RESULTS DID NOT MATCH"; exit $FAIL
