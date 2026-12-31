#!/bin/sh
# Self-contained reproduction for auditors without GitHub network access. Needs python3 + numpy only.
# Usage: sh run_audit.sh [full|quick] [PART]     (default: full, all parts)
#        sh run_audit.sh list                    (parts and typical durations)
# quick (Phase 2.1, audit 0003/0004 exit -9 = likely sandbox time limit): skips the budgeted negative-control tests
# that wait out 60 s / 30 s harness budgets on old code; expectations below switch accordingly.
# Phase 3: quick runs every unit suite and every negative control, but only the LATEST differentials.
# Phase 3.1: full mode can be run in PARTS (1..9) so a sandbox with a ~2-3 min limit can finish it in chunks:
#   sh run_audit.sh full 1 ; sh run_audit.sh full 2 ; ... ; sh run_audit.sh full 9   == sh run_audit.sh full
# Each part prints its own PASS/MISMATCH lines and final verdict and exits non-zero on mismatch.
# The mutation campaign is separate: see phase3_1/mutation/README.md (sh run_mutation_campaign.sh).
set -u; MODE=${1:-full}; PART=${2:-all}; FAIL=0; export OPENBLAS_NUM_THREADS=1; R=$(cd "$(dirname "$0")" && pwd); O="$R/audit_out"; mkdir -p "$O"
if [ "$MODE" = list ]; then cat <<'L'
part 1  unit suites v07..1B.1 + negative controls (v07, 1A, 1B)          ~3 s
part 2  [full only] text differential v07 vs 1B.1, 2 seeds x 3000         ~5 s
part 3  Phase 2 suite + 1B.1 negative control (full: two 60 s budgets)    full ~121 s (longest part), quick ~2 s
part 4  [full only] Phase 2 differentials vs 1B.1 (graph, malformed, text) ~20 s
part 5  Phase 2.1 suite + Phase 2 negative control (full: 30 s budget)     full ~33 s, quick ~2 s
part 6  [full only] Phase 2.1 differentials vs Phase 2                     ~23 s
part 7  Phase 3 suite + 2.1 negative control + differentials 2.1 vs 3      full ~32 s, quick ~12 s
part 8  [full only] guard order + dump 2.1 vs 3                            ~1 s
part 9  Phase 3.1 suite + Phase 3 negative control + differentials 3 vs 3.1 full ~33 s, quick ~13 s
whole run: full ~4.5 min, quick ~30 s. Each run also checks the NUMBER of PASS lines per part (full 7 2 2 5 2 7 11 1 12, quick 7 0 2 0 2 0 7 0 7).
(durations measured on 1.5 shared CPUs; see phase3_1/raw/run_audit_parts_timing.log)
L
exit 0; fi
case "$MODE" in full|quick) ;; *) echo "usage: sh run_audit.sh [full|quick] [1-9]  |  sh run_audit.sh list"; exit 2;; esac
case "$PART" in all|1|2|3|4|5|6|7|8|9) ;; *) echo "unknown part '$PART' (use 1-9 or omit)"; exit 2;; esac
want() { [ "$PART" = all ] || [ "$PART" = "$1" ]; }
# Phase 3.1: every check calls pass() on success; the PASS count per part is compared with EXPECTED_CHECKS below,
# so a check that silently does not run (e.g. a missing shell function) can no longer end in ALL EXPECTED RESULTS MATCHED.
NPASS=0; pass() { echo "PASS $*"; NPASS=$((NPASS+1)); }
# run <name> <expected last line> <dir> [unittest args]; exits non-zero at the end if any line differs (audit 0002 LOW finding)
run() { name=$1; want=$2; dir=$3; shift 3; (cd "$dir" && python3 -m unittest "$@" -v) > "$O/$name.log" 2>&1; got=$(tail -1 "$O/$name.log")
  if [ "$got" = "$want" ]; then pass "$name: $got"; else echo "MISMATCH $name: got '$got' want '$want'"; FAIL=1; fi; }
T=$(mktemp -d)
P2="$R/phase2/source_axiom_v07_phase2"; P21="$R/phase2_1/source_axiom_v07_phase2_1"; P3="$R/phase3/source_axiom_v07_phase3"; S3="$R/phase3/scripts"
P31="$R/phase3_1/source_axiom_v07_phase3_1"; S31="$R/phase3_1/scripts"
[ "$MODE" = quick ] && export AXIOM_AUDIT_QUICK=1   # Phase 3.1: set once up front so any single part behaves as in a full run
v07copy() { [ -d "$T/v07" ] || { cp -r "$R/baseline" "$T/v07"; rm -f "$T/v07/AXIOM_PHASE0_AUDIT.md"; }; }
if want 1; then v07copy
run v07_suite "OK" "$T/v07"                                                   # expect 64 OK
cp "$R/phase1a/source_axiom_v07_phase1a/test_phase1a.py" "$T/v07/"; run v07_test_phase1a "FAILED (failures=5)" "$T/v07" test_phase1a     # expect 5 failures
run p1a_suite "OK" "$R/phase1a/source_axiom_v07_phase1a"                      # expect 74 OK
cp -r "$R/phase1a/source_axiom_v07_phase1a" "$T/p1a"; cp "$R/phase1b/source_axiom_v07_phase1b/test_phase1b.py" "$T/p1a/"; run p1a_test_phase1b "FAILED (failures=3)" "$T/p1a" test_phase1b   # expect 3 failures
run p1b_suite "OK" "$R/phase1b/source_axiom_v07_phase1b"                      # expect 84 OK
cp -r "$R/phase1b/source_axiom_v07_phase1b" "$T/p1b"; cp "$R/phase1b1/source_axiom_v07_phase1b1/test_phase1b.py" "$T/p1b/"; run p1b_test_audit0001 "FAILED (failures=2)" "$T/p1b" test_phase1b.Audit0001   # expect 2 failures
run p1b1_suite "OK" "$R/phase1b1/source_axiom_v07_phase1b1"                   # expect 86 OK
fi
if [ "$MODE" != quick ] && want 2; then v07copy  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 "$R/phase1b/scripts/differential_old_vs_new.py" "$T/v07" "$R/phase1b1/source_axiom_v07_phase1b1" 3000 $sd > diff_seed$sd.log 2>&1 && mv differential_result.json diff_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "differential v07 vs 1B.1 seed $sd: 0 mismatches"; else echo "MISMATCH differential seed $sd: $bad"; FAIL=1; fi; done
fi
# ---- Phase 2 (H2: graph frontends lowered by node ID) ----
if want 3; then
run p2_suite "OK" "$R/phase2/source_axiom_v07_phase2"                          # expect 100 OK
cp -r "$R/phase1b1/source_axiom_v07_phase1b1" "$T/p1b1"
if [ "$MODE" = quick ]; then cp "$R/phase2_1/source_axiom_v07_phase2_1/test_phase2.py" "$T/p1b1/"   # same tests + quick skip
  run p1b1_test_phase2 "FAILED (failures=2, skipped=2)" "$T/p1b1" test_phase2   # quick: 2 FrontendPath failures, Scale skipped
else cp "$R/phase2/source_axiom_v07_phase2/test_phase2.py" "$T/p1b1/"
  run p1b1_test_phase2 "FAILED (failures=4)" "$T/p1b1" test_phase2               # expect 4 failures (~2 min: two 60 s harness budgets)
fi
fi
if [ "$MODE" != quick ] && want 4; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_graph.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_graph_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "graph differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential seed $sd: $bad"; FAIL=1; fi; done
(cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_malformed.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 5 > diff_malformed.log 2>&1)
bad=$(python3 -c "import json;print(json.load(open('$O/diff_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then pass "malformed-input differential: 0 mismatches"; else echo "MISMATCH malformed differential: $bad"; FAIL=1; fi
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase1b/scripts/differential_old_vs_new.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$R/phase2/source_axiom_v07_phase2" 3000 $sd > diff_text_p2_seed$sd.log 2>&1 && mv differential_result.json diff_text_p2_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_text_p2_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "text differential 1B.1 vs Phase 2 seed $sd: 0 mismatches"; else echo "MISMATCH text differential seed $sd: $bad"; FAIL=1; fi; done
fi
# ---- Phase 2.1 (audit 0005 + 0004 fixes) ----
if want 5; then
if [ "$MODE" = quick ]; then run p21_suite "OK (skipped=3)" "$P21"; else run p21_suite "OK" "$P21"; fi          # 123 tests
cp -r "$P2" "$T/p2"; cp "$P21/test_phase2_1.py" "$T/p2/"
if [ "$MODE" = quick ]; then run p2_test_phase2_1 "FAILED (failures=5, errors=9, skipped=1)" "$T/p2" test_phase2_1
else run p2_test_phase2_1 "FAILED (failures=6, errors=9)" "$T/p2" test_phase2_1; fi                           # 15 expected failures (~30 s budget in full)
fi
if [ "$MODE" != quick ] && want 6; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do (cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_graph.py" "$P2" "$P21" 3000 $sd > diff21_graph_seed$sd.log 2>&1 && mv diff_graph_seed$sd.json diff21_graph_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff21_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "graph differential Phase 2 vs 2.1 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential 2.1 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$R/phase2_1/scripts/differential_direct_api.py" "$P2" "$P21" 3000 $sd > diff21_direct_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff_direct_api_seed$sd.json'))['stats'];print(sum(d[k] for k in ('nodes_mismatch','tree_mismatch','tree_vs_nodes_mismatch','run_mismatch','numpy_mismatch','new_not_axiomerror')))")
  if [ "$bad" = "0" ]; then pass "direct-API differential Phase 2 vs 2.1 seed $sd: 0 mismatches, 0 non-AxiomError"; else echo "MISMATCH direct-API seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$R/phase1b/scripts/differential_old_vs_new.py" "$P2" "$P21" 3000 $sd > diff21_text_seed$sd.log 2>&1 && mv differential_result.json diff21_text_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff21_text_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "text differential Phase 2 vs 2.1 seed $sd: 0 mismatches"; else echo "MISMATCH text 2.1 seed $sd: $bad"; FAIL=1; fi; done
(cd "$O" && python3 -W ignore "$R/phase2/scripts/differential_malformed.py" "$P2" "$P21" 3000 5 > diff21_malformed.log 2>&1 && mv diff_malformed.json diff21_malformed.json)
bad=$(python3 -c "import json;print(json.load(open('$O/diff21_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then pass "malformed-input differential Phase 2 vs 2.1: 0 mismatches"; else echo "MISMATCH malformed 2.1: $bad"; FAIL=1; fi
fi
# ---- Phase 3 (audit backlog H3, M1-M4, M6, R4, L1-L6 + audit 0006 F1) ----
if want 7; then
if [ "$MODE" = quick ]; then run p3_suite "OK (skipped=3)" "$P3"; else run p3_suite "OK" "$P3"; fi            # 163 tests
cp -r "$P21" "$T/p21"; cp "$P3/test_phase3.py" "$T/p21/"
run p21_test_phase3 "FAILED (failures=8, errors=29)" "$T/p21" test_phase3   # 37 non-Pin tests fail on 2.1, 3 Pin* pass
if [ "$MODE" = quick ]; then SEEDS=20261230; K=1000; else SEEDS="20261230 7"; K=3000; fi
for sd in $SEEDS; do
  (cd "$O" && python3 -W ignore "$S3/differential_graph.py" "$P21" "$P3" $K $sd > diff3_graph_seed$sd.log 2>&1 && mv diff_graph_seed$sd.json diff3_graph_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "graph differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH graph differential 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S3/differential_direct_api.py" "$P21" "$P3" $K $sd > diff3_direct_seed$sd.log 2>&1 && mv diff_direct_api_seed$sd.json diff3_direct_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_direct_seed$sd.json'))['stats'];print(sum(d[k] for k in ('nodes_mismatch','tree_mismatch','tree_vs_nodes_mismatch','run_mismatch','numpy_mismatch','new_not_axiomerror')))")
  if [ "$bad" = "0" ]; then pass "direct-API differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH direct-API 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S3/differential_old_vs_new.py" "$P21" "$P3" $K $sd > diff3_text_seed$sd.log 2>&1 && mv differential_result.json diff3_text_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff3_text_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "text differential 2.1 vs 3 seed $sd: 0 mismatches"; else echo "MISMATCH text 3 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 "$S3/f1_tree_first_error.py" "$P2" "$P21" "$P3" $K $sd > diff3_f1_seed$sd.log 2>&1 && mv f1_tree_first_error.json diff3_f1_seed$sd.json)
  bad=$(python3 -c "import json;print(json.load(open('$O/diff3_f1_seed$sd.json'))['stats']['mismatch_other'])")
  if [ "$bad" = "0" ]; then pass "F1 tree first-error order vs Phase 2 seed $sd: 0 undeclared mismatches"; else echo "MISMATCH F1 seed $sd: $bad"; FAIL=1; fi
done
(cd "$O" && python3 -W ignore "$S3/differential_malformed.py" "$P21" "$P3" $K 5 > diff3_malformed.log 2>&1 && mv diff_malformed.json diff3_malformed.json)
bad=$(python3 -c "import json;print(json.load(open('$O/diff3_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then pass "malformed-input differential 2.1 vs 3: 0 mismatches"; else echo "MISMATCH malformed 3: $bad"; FAIL=1; fi
fi
if [ "$MODE" != quick ] && want 8; then (cd "$O" && python3 "$S3/guard_order_and_dump.py" "$P21" "$P3" > diff3_guard_order.log 2>&1)
  if grep -q "different=0" "$O/diff3_guard_order.log"; then pass "guard order + dump 2.1 vs 3: identical"; else echo "MISMATCH guard order 3"; FAIL=1; fi; fi
# ---- Phase 3.1 (parse-offset LOW fix; Addendum 1 benchmark arg test; scripts compare the full NAMED dump) ----
if want 9; then
if [ "$MODE" = quick ]; then run p31_suite "OK (skipped=3)" "$P31"; else run p31_suite "OK" "$P31"; fi          # 172 tests
cp -r "$P3" "$T/p3"; cp "$P31/test_phase3_1.py" "$T/p3/"
run p3_test_phase3_1 "FAILED (failures=5)" "$T/p3" test_phase3_1   # 5 ParseOffset fail on Phase 3; 3 Pin + BenchArgs pass
if [ "$MODE" = quick ]; then SEEDS=20261230; K=1000; KP=5000; else SEEDS="20261230 7"; K=3000; KP=20000; fi
for sd in $SEEDS; do
  (cd "$O" && python3 -W ignore "$S31/differential_graph.py" "$P3" "$P31" $K $sd > diff31_graph_seed$sd.log 2>&1 && mv diff_graph_seed$sd.json diff31_graph_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff31_graph_seed$sd.json'))['stats'];print(sum(d[k] for k in ('outcome_mismatch','ir_or_guard_mismatch','json_vs_compact_mismatch','run_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "graph differential 3 vs 3.1 seed $sd: 0 mismatches (named dump)"; else echo "MISMATCH graph differential 3.1 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S31/differential_direct_api.py" "$P3" "$P31" $K $sd > diff31_direct_seed$sd.log 2>&1 && mv diff_direct_api_seed$sd.json diff31_direct_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff31_direct_seed$sd.json'))['stats'];print(sum(d[k] for k in ('nodes_mismatch','tree_mismatch','tree_vs_nodes_mismatch','run_mismatch','numpy_mismatch','new_not_axiomerror')))")
  if [ "$bad" = "0" ]; then pass "direct-API differential 3 vs 3.1 seed $sd: 0 mismatches"; else echo "MISMATCH direct-API 3.1 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 -W ignore "$S31/differential_old_vs_new.py" "$P3" "$P31" $K $sd > diff31_text_seed$sd.log 2>&1 && mv differential_result.json diff31_text_seed$sd.json)
  bad=$(python3 -c "import json;d=json.load(open('$O/diff31_text_seed$sd.json'))['stats'];print(sum(d[k] for k in ('compile_outcome_mismatch','ir_mismatch','guard_set_mismatch','run_outcome_mismatch_old_new','new_vs_numpy_value_mismatch','new_err_numpy_ok','new_ok_numpy_err')))")
  if [ "$bad" = "0" ]; then pass "text differential 3 vs 3.1 seed $sd: 0 mismatches"; else echo "MISMATCH text 3.1 seed $sd: $bad"; FAIL=1; fi
  (cd "$O" && python3 "$S31/differential_parse_offset.py" "$P3" "$P31" $KP $sd > diff31_parse_offset_seed$sd.log 2>&1)
  bad=$(python3 -c "import json;d=json.load(open('$O/parse_offset_diff_seed$sd.json'))['stats'];print(d['mismatch']+d['ws_class_disagree'])")
  if [ "$bad" = "0" ]; then pass "parse-offset differential 3 vs 3.1 seed $sd: 0 undeclared mismatches"; else echo "MISMATCH parse-offset seed $sd: $bad"; FAIL=1; fi
done
(cd "$O" && python3 -W ignore "$S31/differential_malformed.py" "$P3" "$P31" $K 5 > diff31_malformed.log 2>&1 && mv diff_malformed.json diff31_malformed.json)
bad=$(python3 -c "import json;print(json.load(open('$O/diff31_malformed.json'))['stats']['mismatch'])")
if [ "$bad" = "0" ]; then pass "malformed-input differential 3 vs 3.1: 0 mismatches (incl. M6 codes)"; else echo "MISMATCH malformed 3.1: $bad"; FAIL=1; fi
if [ "$MODE" != quick ]; then (cd "$O" && python3 "$S31/guard_order_and_dump.py" "$P3" "$P31" > diff31_guard_order.log 2>&1)
  if grep -q "different=0" "$O/diff31_guard_order.log"; then pass "guard order + named dump 3 vs 3.1: identical"; else echo "MISMATCH guard order 3.1"; FAIL=1; fi; fi
fi
# expected PASS counts per part 1..9 (full / quick); measured with the run() fix and cross-checked against the Phase 3 harness output
EXPECTED_FULL="7 2 2 5 2 7 11 1 12"; EXPECTED_QUICK="7 0 2 0 2 0 7 0 7"
WANT=0; i=0; for k in 1 2 3 4 5 6 7 8 9; do i=$((i+1)); if want $k; then
  if [ "$MODE" = quick ]; then c=$(echo $EXPECTED_QUICK | cut -d' ' -f$i); else c=$(echo $EXPECTED_FULL | cut -d' ' -f$i); fi; WANT=$((WANT+c)); fi; done
if [ "$NPASS" -eq "$WANT" ]; then echo "checks passed: $NPASS of $WANT expected"; else echo "MISMATCH number of passed checks: got $NPASS want $WANT"; FAIL=1; fi
find "$R" -name __pycache__ -exec rm -rf {} + 2>/dev/null; rm -rf "$T"
[ $FAIL -eq 0 ] && echo "ALL EXPECTED RESULTS MATCHED" || echo "SOME RESULTS DID NOT MATCH"; exit $FAIL
