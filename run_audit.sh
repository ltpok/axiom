#!/bin/sh
# Self-contained reproduction for auditors without GitHub network access. Needs python3 + numpy only.
set -u; FAIL=0; export OPENBLAS_NUM_THREADS=1; R=$(cd "$(dirname "$0")" && pwd); O="$R/audit_out"; mkdir -p "$O"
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
for sd in 20261230 7; do (cd "$O" && python3 "$R/phase1b/scripts/differential_old_vs_new.py" "$T/v07" "$R/phase1b1/source_axiom_v07_phase1b1" 3000 $sd > diff_seed$sd.log 2>&1 && mv differential_result.json diff_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS differential v07 vs 1B.1 seed $sd: 0 mismatches"; else echo "MISMATCH differential seed $sd: $bad"; FAIL=1; fi; done
# ---- Phase 2 (H2: graph frontends lowered by node ID) ----
run p2_suite "OK" "$R/phase2/source_axiom_v07_phase2"                          # expect 100 OK
cp -r "$R/phase1b1/source_axiom_v07_phase1b1" "$T/p1b1"; cp "$R/phase2/source_axiom_v07_phase2/test_phase2.py" "$T/p1b1/"
run p1b1_test_phase2 "FAILED (failures=4)" "$T/p1b1" test_phase2               # expect 4 failures (~2 min: two 60 s harness budgets)
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_graph.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_graph_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS graph differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential seed $sd: $bad"; FAIL=1; fi; done
(cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_malformed.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 5 > diff_malformed.log 2>&1)
bad=$(python3 -c "import json;print(json.load(open('$O/diff_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then echo "PASS malformed-input differential: 0 mismatches"; else echo "MISMATCH malformed differential: $bad"; FAIL=1; fi
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase1b/scripts/differential_old_vs_new.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_text_p2_seed$sd.log 2>&1 && mv differential_result.json diff_text_p2_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_text_p2_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then echo "PASS text differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH text differential seed $sd: $bad"; FAIL=1; fi; done
find "$R" -name __pycache__ -exec rm -rf {} + 2>/dev/null; rm -rf "$T"
[ $FAIL -eq 0 ] && echo "ALL EXPECTED RESULTS MATCHED" || echo "SOME RESULTS DID NOT MATCH"; exit $FAIL
