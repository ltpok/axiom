"""Mutants of the Phase 3.2 HARNESS fixes: each reverts/weakens one fix in a temp copy; the listed self-test probes must catch it.
Usage: python3 phase3_2/harness_tests/harness_mutation_check.py   (about 35 s). Expected: 7 killed, 2 survived (both are redundant
second defenses, see AXIOM_PHASE3_2.md): dif_no_delete_and_no_fresh_check, results_overwrite. Exit 1 if any survives."""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); ST = os.path.join(HERE, 'test_harness.py')
M = [  # id, file, old, new, probes that must catch it
 ('merge_dup_ignored', 'phase3_2/mutation/campaign.py', 'missing or unknown or dup or bad', 'missing or unknown or bad', 'P1'),
 ('merge_trusts_status_match', 'phase3_2/mutation/campaign.py', "r.get('status') == exp.get(k, {}).get('status')", "r.get('status_match')", 'P6'),
 ('dif_ignores_exit', 'run_audit.sh', 'if [ $rc -ne 0 ]; then echo "MISMATCH $label: differential exited', 'if false; then echo "MISMATCH $label: differential exited', 'P2a,P2c'),
 ('dif_no_delete_and_no_fresh_check', 'run_audit.sh', 'shift 5; rm -f "$O/$produced" "$O/$final" "$O/$log"', 'shift 5; O=$R/audit_out; rm -f "$O/$log"', 'P2b'),
 ('shared_out_dir', 'run_audit.sh', 'O=${AXIOM_AUDIT_OUT:-"$R/audit_out/runs/${MODE}_part${PART}_$(date -u +%Y%m%dT%H%M%SZ)_$$"}\nif', 'O="$R/audit_out"\nif false &&', 'P4'),
 ('crash_counts_as_kill', 'phase3_2/mutation/campaign.py', "if rc == 1 and last.startswith('FAILED') and killers and count_ok: return 'killed'", "if rc != 0: return 'killed'", 'P3'),
 ('count_not_required_for_kill', 'phase3_2/mutation/campaign.py', "and killers and count_ok: return 'killed'", "and killers: return 'killed'", 'P3'),
 ('results_overwrite', 'phase3_2/mutation/campaign.py', '    if os.path.exists(outp):', '    if False:', 'P5'),
 ('survivor_ignores_exit', 'phase3_2/mutation/survivor_evidence.py', "if r.returncode != 0: failures.append(f'{label}: {script} exited {r.returncode}'); return", 'pass', 'P7'),
]
fails = 0
for mid, f, old, new, probes in M:
    tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, 'repo'); shutil.copytree(REPO, dst, ignore=shutil.ignore_patterns('.git', 'audit_out', '__pycache__'))
    p = os.path.join(dst, f); s = open(p).read(); assert s.count(old) == 1, (mid, s.count(old)); open(p, 'w').write(s.replace(old, new))
    r = subprocess.run([sys.executable, ST, dst, '--only', probes], capture_output=True, text=True)
    killed = r.returncode != 0; fails += not killed
    print(f'{"KILLED " if killed else "SURVIVED"} {mid} (probes {probes}): ' + ' | '.join(l for l in r.stdout.splitlines() if l.startswith(('PASS', 'FAIL'))), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
print(f'harness mutants killed: {len(M) - fails}/{len(M)}'); sys.exit(1 if fails else 0)
