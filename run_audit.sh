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
# Phase 3.2 (audit 0010 defects 2 and 4):
#   - every invocation writes into its OWN run directory audit_out/runs/<mode>_part<part>_<UTC>_<pid>/ (printed first);
#     quick and full can no longer overwrite each other's evidence. AXIOM_AUDIT_OUT=DIR overrides it, but a
#     non-empty DIR is refused (exit 2).
#   - every differential: its result files are deleted BEFORE it runs, it must exit 0, and it must write a fresh
#     result file; otherwise MISMATCH. Stale JSON from an earlier run can no longer turn into PASS.
#   - guard-order checks must exit 0 as well as print different=0.
#   Harness self-tests that prove these refusals: python3 phase3_2/harness_tests/test_harness.py .
# The mutation campaign is separate: see phase3_2/mutation/README.md (sh run_mutation_campaign.sh).
set -u; MODE=${1:-full}; PART=${2:-all}; FAIL=0; export OPENBLAS_NUM_THREADS=1; R=$(cd "$(dirname "$0")" && pwd)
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
part 10 M5-P3 suite (179) + cross-solver lock Graph vs Compiler            full ~50 s (3 seeds x 10000), quick ~10 s
whole run: full ~4.5 min, quick ~30 s. Each run also checks the NUMBER of PASS lines per part (full 7 2 2 5 2 7 11 1 12 4, quick 7 0 2 0 2 0 7 0 7 2).
Phase 3.2 changed only the harness (production source byte-identical to Phase 3.1), so the parts and counts are unchanged.
M5-P3 added part 10 (production source still byte-identical to Phase 3.1; only tests + cross_solver_lock.py added).
The lock's own mutation check is separate: python3 m5_p3/scripts/lock_mutation_check.py m5_p3/source_axiom_v07_m5p3
(durations measured on 1.5 shared CPUs; see phase3_2/raw/clean_rerun_timing.log)
L
exit 0; fi
case "$MODE" in full|quick) ;; *) echo "usage: sh run_audit.sh [full|quick] [1-10]  |  sh run_audit.sh list"; exit 2;; esac
case "$PART" in all|1|2|3|4|5|6|7|8|9|10) ;; *) echo "unknown part '$PART' (use 1-10 or omit)"; exit 2;; esac
O=${AXIOM_AUDIT_OUT:-"$R/audit_out/runs/${MODE}_part${PART}_$(date -u +%Y%m%dT%H%M%SZ)_$$"}
if [ -e "$O" ] && [ -n "$(ls -A "$O" 2>/dev/null)" ]; then echo "REFUSING to reuse non-empty output directory $O"; exit 2; fi
mkdir -p "$O" || exit 2; echo "run directory: $O"
want() { [ "$PART" = all ] || [ "$PART" = "$1" ]; }
# Phase 3.1: every check calls pass() on success; the PASS count per part is compared with EXPECTED_CHECKS below,
# so a check that silently does not run (e.g. a missing shell function) can no longer end in ALL EXPECTED RESULTS MATCHED.
NPASS=0; pass() { echo "PASS $*"; NPASS=$((NPASS+1)); }
# run <name> <expected last line> <dir> [unittest args]; exits non-zero at the end if any line differs (audit 0002 LOW finding)
run() { name=$1; want=$2; dir=$3; shift 3; rm -f "$O/$name.log"; (cd "$dir" && python3 -m unittest "$@" -v) > "$O/$name.log" 2>&1; got=$(tail -1 "$O/$name.log")
  if [ "$got" = "$want" ]; then pass "$name: $got"; else echo "MISMATCH $name: got '$got' want '$want'"; FAIL=1; fi; }
# Phase 3.2: dif <label> <comma-separated stat keys> <json the script writes> <name to keep it under> <log> <command...>
# deletes both json names first, runs the command in $O, requires exit 0 and a fresh non-empty json, then sums the keys.
dif() { label=$1; keys=$2; produced=$3; final=$4; log=$5; shift 5; rm -f "$O/$produced" "$O/$final" "$O/$log"
  (cd "$O" && "$@" > "$log" 2>&1); rc=$?
  if [ $rc -ne 0 ]; then echo "MISMATCH $label: differential exited $rc (see $log)"; FAIL=1; return 0; fi
  if [ ! -s "$O/$produced" ]; then echo "MISMATCH $label: differential exited 0 but wrote no $produced"; FAIL=1; return 0; fi
  [ "$produced" = "$final" ] || mv "$O/$produced" "$O/$final"
  bad=$(python3 -c 'import json,sys;d=json.load(open(sys.argv[1]))["stats"];print(sum(d[k] for k in sys.argv[2].split(",")))' "$O/$final" "$keys" 2>&1) || bad="unreadable result ($bad)"
  if [ "$bad" = "0" ]; then pass "$label: 0 mismatches"; else echo "MISMATCH $label: $bad"; FAIL=1; fi; }
# grd <label> <log> <command...>: guard-order/dump comparison must exit 0 AND print different=0
grd() { label=$1; log=$2; shift 2; rm -f "$O/$log"; (cd "$O" && "$@" > "$log" 2>&1); rc=$?
  if [ $rc -eq 0 ] && grep -q "different=0" "$O/$log"; then pass "$label: identical"; else echo "MISMATCH $label: exit $rc, different=0 present: $(grep -c 'different=0' "$O/$log")"; FAIL=1; fi; }
KT=compile_outcome_mismatch,ir_mismatch,guard_set_mismatch,run_outcome_mismatch_old_new,new_vs_numpy_value_mismatch,new_err_numpy_ok,new_ok_numpy_err
KG=outcome_mismatch,ir_or_guard_mismatch,json_vs_compact_mismatch,run_mismatch_old_new,new_vs_numpy_value_mismatch,new_err_numpy_ok,new_ok_numpy_err
KD=nodes_mismatch,tree_mismatch,tree_vs_nodes_mismatch,run_mismatch,numpy_mismatch,new_not_axiomerror
T=$(mktemp -d)
P2="$R/phase2/source_axiom_v07_phase2"; P21="$R/phase2_1/source_axiom_v07_phase2_1"; P3="$R/phase3/source_axiom_v07_phase3"; S3="$R/phase3/scripts"
P31="$R/phase3_1/source_axiom_v07_phase3_1"; S31="$R/phase3_1/scripts"; S1B="$R/phase1b/scripts"; S2="$R/phase2/scripts"; S21="$R/phase2_1/scripts"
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
for sd in 20261230 7; do
  dif "differential v07 vs 1B.1 seed $sd" $KT differential_result.json diff_seed$sd.json diff_seed$sd.log python3 "$S1B/differential_old_vs_new.py" "$T/v07" "$R/phase1b1/source_axiom_v07_phase1b1" 3000 $sd
done
fi
# ---- Phase 2 (H2: graph frontends lowered by node ID) ----
if want 3; then
run p2_suite "OK" "$P2"                                                       # expect 100 OK
cp -r "$R/phase1b1/source_axiom_v07_phase1b1" "$T/p1b1"
if [ "$MODE" = quick ]; then cp "$P21/test_phase2.py" "$T/p1b1/"   # same tests + quick skip
  run p1b1_test_phase2 "FAILED (failures=2, skipped=2)" "$T/p1b1" test_phase2   # quick: 2 FrontendPath failures, Scale skipped
else cp "$P2/test_phase2.py" "$T/p1b1/"
  run p1b1_test_phase2 "FAILED (failures=4)" "$T/p1b1" test_phase2               # expect 4 failures (~2 min: two 60 s harness budgets)
fi
fi
if [ "$MODE" != quick ] && want 4; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do
  dif "graph differential 1B.1 vs Phase 2 seed $sd" $KG diff_graph_seed$sd.json diff_graph_seed$sd.json diff_graph_seed$sd.log python3 -W ignore "$S2/differential_graph.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$P2" 3000 $sd
done
dif "malformed-input differential" mismatch diff_malformed.json diff_malformed.json diff_malformed.log python3 -W ignore "$S2/differential_malformed.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$P2" 3000 5
for sd in 20261230 7; do
  dif "text differential 1B.1 vs Phase 2 seed $sd" $KT differential_result.json diff_text_p2_seed$sd.json diff_text_p2_seed$sd.log python3 -W ignore "$S1B/differential_old_vs_new.py" "$R/phase1b1/source_axiom_v07_phase1b1" "$P2" 3000 $sd
done
fi
# ---- Phase 2.1 (audit 0005 + 0004 fixes) ----
if want 5; then
if [ "$MODE" = quick ]; then run p21_suite "OK (skipped=3)" "$P21"; else run p21_suite "OK" "$P21"; fi          # 123 tests
cp -r "$P2" "$T/p2"; cp "$P21/test_phase2_1.py" "$T/p2/"
if [ "$MODE" = quick ]; then run p2_test_phase2_1 "FAILED (failures=5, errors=9, skipped=1)" "$T/p2" test_phase2_1
else run p2_test_phase2_1 "FAILED (failures=6, errors=9)" "$T/p2" test_phase2_1; fi                           # 15 expected failures (~30 s budget in full)
fi
if [ "$MODE" != quick ] && want 6; then  # older differentials: full mode only (Phase 3)
for sd in 20261230 7; do
  dif "graph differential Phase 2 vs 2.1 seed $sd" $KG diff_graph_seed$sd.json diff21_graph_seed$sd.json diff21_graph_seed$sd.log python3 -W ignore "$S2/differential_graph.py" "$P2" "$P21" 3000 $sd
  dif "direct-API differential Phase 2 vs 2.1 seed $sd" $KD diff_direct_api_seed$sd.json diff21_direct_seed$sd.json diff21_direct_seed$sd.log python3 -W ignore "$S21/differential_direct_api.py" "$P2" "$P21" 3000 $sd
  dif "text differential Phase 2 vs 2.1 seed $sd" $KT differential_result.json diff21_text_seed$sd.json diff21_text_seed$sd.log python3 -W ignore "$S1B/differential_old_vs_new.py" "$P2" "$P21" 3000 $sd
done
dif "malformed-input differential Phase 2 vs 2.1" mismatch diff_malformed.json diff21_malformed.json diff21_malformed.log python3 -W ignore "$S2/differential_malformed.py" "$P2" "$P21" 3000 5
fi
# ---- Phase 3 (audit backlog H3, M1-M4, M6, R4, L1-L6 + audit 0006 F1) ----
if want 7; then
if [ "$MODE" = quick ]; then run p3_suite "OK (skipped=3)" "$P3"; else run p3_suite "OK" "$P3"; fi            # 163 tests
cp -r "$P21" "$T/p21"; cp "$P3/test_phase3.py" "$T/p21/"
run p21_test_phase3 "FAILED (failures=8, errors=29)" "$T/p21" test_phase3   # 37 non-Pin tests fail on 2.1, 3 Pin* pass
if [ "$MODE" = quick ]; then SEEDS=20261230; K=1000; else SEEDS="20261230 7"; K=3000; fi
for sd in $SEEDS; do
  dif "graph differential 2.1 vs 3 seed $sd" $KG diff_graph_seed$sd.json diff3_graph_seed$sd.json diff3_graph_seed$sd.log python3 -W ignore "$S3/differential_graph.py" "$P21" "$P3" $K $sd
  dif "direct-API differential 2.1 vs 3 seed $sd" $KD diff_direct_api_seed$sd.json diff3_direct_seed$sd.json diff3_direct_seed$sd.log python3 -W ignore "$S3/differential_direct_api.py" "$P21" "$P3" $K $sd
  dif "text differential 2.1 vs 3 seed $sd" $KT differential_result.json diff3_text_seed$sd.json diff3_text_seed$sd.log python3 -W ignore "$S3/differential_old_vs_new.py" "$P21" "$P3" $K $sd
  dif "F1 tree first-error order vs Phase 2 seed $sd (undeclared)" mismatch_other f1_tree_first_error.json diff3_f1_seed$sd.json diff3_f1_seed$sd.log python3 "$S3/f1_tree_first_error.py" "$P2" "$P21" "$P3" $K $sd
done
dif "malformed-input differential 2.1 vs 3" mismatch diff_malformed.json diff3_malformed.json diff3_malformed.log python3 -W ignore "$S3/differential_malformed.py" "$P21" "$P3" $K 5
fi
if [ "$MODE" != quick ] && want 8; then grd "guard order + dump 2.1 vs 3" diff3_guard_order.log python3 "$S3/guard_order_and_dump.py" "$P21" "$P3"; fi
# ---- Phase 3.1 (parse-offset LOW fix; Addendum 1 benchmark arg test; scripts compare the full NAMED dump) ----
if want 9; then
if [ "$MODE" = quick ]; then run p31_suite "OK (skipped=3)" "$P31"; else run p31_suite "OK" "$P31"; fi          # 172 tests
cp -r "$P3" "$T/p3"; cp "$P31/test_phase3_1.py" "$T/p3/"
run p3_test_phase3_1 "FAILED (failures=5)" "$T/p3" test_phase3_1   # 5 ParseOffset fail on Phase 3; 3 Pin + BenchArgs pass
if [ "$MODE" = quick ]; then SEEDS=20261230; K=1000; KP=5000; else SEEDS="20261230 7"; K=3000; KP=20000; fi
for sd in $SEEDS; do
  dif "graph differential 3 vs 3.1 seed $sd (named dump)" $KG diff_graph_seed$sd.json diff31_graph_seed$sd.json diff31_graph_seed$sd.log python3 -W ignore "$S31/differential_graph.py" "$P3" "$P31" $K $sd
  dif "direct-API differential 3 vs 3.1 seed $sd" $KD diff_direct_api_seed$sd.json diff31_direct_seed$sd.json diff31_direct_seed$sd.log python3 -W ignore "$S31/differential_direct_api.py" "$P3" "$P31" $K $sd
  dif "text differential 3 vs 3.1 seed $sd" $KT differential_result.json diff31_text_seed$sd.json diff31_text_seed$sd.log python3 -W ignore "$S31/differential_old_vs_new.py" "$P3" "$P31" $K $sd
  dif "parse-offset differential 3 vs 3.1 seed $sd (undeclared)" mismatch,ws_class_disagree parse_offset_diff_seed$sd.json parse_offset_diff_seed$sd.json diff31_parse_offset_seed$sd.log python3 "$S31/differential_parse_offset.py" "$P3" "$P31" $KP $sd
done
dif "malformed-input differential 3 vs 3.1 (incl. M6 codes)" mismatch diff_malformed.json diff31_malformed.json diff31_malformed.log python3 -W ignore "$S31/differential_malformed.py" "$P3" "$P31" $K 5
if [ "$MODE" != quick ]; then grd "guard order + named dump 3 vs 3.1" diff31_guard_order.log python3 "$S31/guard_order_and_dump.py" "$P3" "$P31"; fi
fi
# ---- M5-P3 (Phillip: keep both solvers, lock them with a permanent differential; no merge) ----
PM5="$R/m5_p3/source_axiom_v07_m5p3"
if want 10; then
if [ "$MODE" = quick ]; then run m5p3_suite "OK (skipped=3)" "$PM5"; else run m5p3_suite "OK" "$PM5"; fi        # 179 tests
if [ "$MODE" = quick ]; then SEEDS=20261231; K=2000; else SEEDS="101 202 303"; K=10000; fi
for sd in $SEEDS; do
  dif "cross-solver lock Graph vs Compiler seed $sd" total_mismatches cross_solver_lock.json m5p3_lock_seed$sd.json m5p3_lock_seed$sd.log python3 -W ignore "$PM5/cross_solver_lock.py" "$PM5" $K $sd
done
fi
# expected PASS counts per part 1..10 (full / quick); measured with the run() fix and cross-checked against the Phase 3 harness output
EXPECTED_FULL="7 2 2 5 2 7 11 1 12 4"; EXPECTED_QUICK="7 0 2 0 2 0 7 0 7 2"
WANT=0; i=0; for k in 1 2 3 4 5 6 7 8 9 10; do i=$((i+1)); if want $k; then
  if [ "$MODE" = quick ]; then c=$(echo $EXPECTED_QUICK | cut -d' ' -f$i); else c=$(echo $EXPECTED_FULL | cut -d' ' -f$i); fi; WANT=$((WANT+c)); fi; done
if [ "$NPASS" -eq "$WANT" ]; then echo "checks passed: $NPASS of $WANT expected"; else echo "MISMATCH number of passed checks: got $NPASS want $WANT"; FAIL=1; fi
find "$R" -name __pycache__ -exec rm -rf {} + 2>/dev/null; rm -rf "$T"
echo "evidence kept in: $O"
[ $FAIL -eq 0 ] && echo "ALL EXPECTED RESULTS MATCHED" || echo "SOME RESULTS DID NOT MATCH"; exit $FAIL
