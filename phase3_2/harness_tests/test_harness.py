"""Axiom audit-harness self-tests (Phase 3.2, response to audit 0010).

Usage:  python3 test_harness.py REPO_ROOT [--only P1,P2a,...]

Copies REPO_ROOT (without .git / audit_out / caches) to a temp dir and probes the audit machinery for
FALSE POSITIVES. A probe PASSES when the harness correctly REFUSES the bad situation (non-zero exit, no
"ALL ... MATCHED", or a non-'killed' status for a crash). Every probe that feeds the harness bad input also
has a CONTROL that must be accepted, so a refusal cannot come from an unrelated breakage.
Exit code 0 iff every probe passes. Pre-registered: on the Phase 3.1 harness (63c35e0) every probe FAILS;
on the Phase 3.2 harness every probe PASSES (see phase3_2/raw/preregistration_harness.txt).

Probes (audit 0010 defect numbers in brackets):
  P1  [1] merge with all expected units + one duplicate unit must fail (control: same units without dup pass)
  P6  [1] merge must recompute status vs expected.json, not trust a stored status_match=True (forged row)
  P2a [2] full part 2 with the differential exiting 99 must fail, even after a good run left result JSON behind
  P2b [2] differential exiting 0 but writing no result JSON must fail
  P2c [2] differential writing a clean-looking (all-zero) JSON but exiting 99 must fail
  P3  [3] a mutant that kills the test PROCESS (os._exit) or breaks import (SyntaxError) must not count as killed;
          control: a genuine catalog mutant (memo_noninterned) must still be killed
  P4  [4] quick part 1 then full part 1 must leave BOTH sets of logs (distinct run directories)
  P5  [4] re-running the same mutation selection into the same output dir must not overwrite earlier results
  P7  [2/3 class] survivor evidence with a differential that writes all-zero JSON but exits 99 must fail
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile

RESULTS = []

def sh(cmd, cwd, env=None):
    e = {**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
    e.pop('AXIOM_AUDIT_QUICK', None); e.pop('AXIOM_AUDIT_OUT', None)
    if env: e.update(env)
    with tempfile.TemporaryFile('w+') as log:  # file, not pipe
        r = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=e)
        log.seek(0); return r.returncode, log.read()

def record(pid, ok, detail):
    RESULTS.append((pid, ok, detail)); print(f'{"PASS" if ok else "FAIL"} {pid}: {detail}', flush=True)

def copy_repo(src):
    tmp = tempfile.mkdtemp(prefix='axharness_'); dst = os.path.join(tmp, 'repo')
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('.git', 'audit_out', '__pycache__', '*.pyc'))
    return tmp, dst

def campaign_dir(repo):
    w = open(os.path.join(repo, 'run_mutation_campaign.sh')).read()
    return os.path.join(repo, re.search(r'(phase3_\d+)/mutation/campaign\.py', w).group(1), 'mutation')

def synthetic_rows(cdir):
    exp = json.load(open(os.path.join(cdir, 'expected.json')))
    rows = [{'unit': k, 'status': v['status'], 'expected': v['status'], 'status_match': True,
             'killers': v.get('killers', []), 'stage': 1, 'seconds': 0.0} for k, v in exp.items() if not k.startswith('_')]
    esha = hashlib.sha256(open(os.path.join(cdir, 'expected.json'), 'rb').read()).hexdigest()
    return rows, esha

def write_results(d, name, rows, esha):
    os.makedirs(d, exist_ok=True)
    json.dump({'results': rows, 'all_ok': True, 'expected_sha256': esha}, open(os.path.join(d, name), 'w'))

def merge(cdir, d):
    return sh([sys.executable, os.path.join(cdir, 'campaign.py'), '--merge', '--out', d], cdir)

def p1_p6(repo, tmp):
    cdir = campaign_dir(repo); rows, esha = synthetic_rows(cdir)
    ctl = os.path.join(tmp, 'm_control'); write_results(ctl, 'results_a.json', rows, esha)
    rc0, out0 = merge(cdir, ctl)
    dup = os.path.join(tmp, 'm_dup'); write_results(dup, 'results_a.json', rows, esha); write_results(dup, 'results_b.json', rows[:1], esha)
    rc1, out1 = merge(cdir, dup)
    record('P1', rc0 == 0 and rc1 != 0 and 'ALL MUTATION RESULTS MATCHED' not in out1,
           f'control rc={rc0}; with duplicate {rows[0]["unit"]}: rc={rc1}, matched_line={"ALL MUTATION RESULTS MATCHED" in out1}')
    forged = [dict(r) for r in rows]; k = next(i for i, r in enumerate(forged) if r['status'] == 'killed')
    forged[k]['status'] = 'survived'  # status_match left True on purpose
    fd = os.path.join(tmp, 'm_forged'); write_results(fd, 'results_a.json', forged, esha)
    rc2, out2 = merge(cdir, fd)
    record('P6', rc0 == 0 and rc2 != 0, f'forged {forged[k]["unit"]} killed->survived with status_match=True: rc={rc2}')

SAB = {'exit99': 'import sys\nsys.exit(99)\n',
       'nojson': 'import sys\nsys.exit(0)\n',
       'zerojson99': ('import json, sys\nkeys = ["compile_outcome_mismatch", "ir_mismatch", "guard_set_mismatch", '
                      '"run_outcome_mismatch_old_new", "new_vs_numpy_value_mismatch", "new_err_numpy_ok", "new_ok_numpy_err"]\n'
                      'json.dump({"stats": {k: 0 for k in keys}}, open("differential_result.json", "w"))\nsys.exit(99)\n')}

def p2(repo):
    target = os.path.join(repo, 'phase1b', 'scripts', 'differential_old_vs_new.py'); orig = open(target).read()
    rc0, out0 = sh(['sh', 'run_audit.sh', 'full', '2'], repo)
    ctl_ok = rc0 == 0 and 'ALL EXPECTED RESULTS MATCHED' in out0
    for pid, kind in (('P2a', 'exit99'), ('P2b', 'nojson'), ('P2c', 'zerojson99')):
        open(target, 'w').write(SAB[kind])
        try: rc, out = sh(['sh', 'run_audit.sh', 'full', '2'], repo)
        finally: open(target, 'w').write(orig)
        record(pid, ctl_ok and rc != 0 and 'ALL EXPECTED RESULTS MATCHED' not in out and out.count('PASS differential') == 0,
               f'control rc={rc0}; sabotage {kind}: rc={rc}, PASS lines={out.count("PASS differential")}')

def unique_import_line(path):
    lines = open(path).read().splitlines(keepends=True); src = ''.join(lines)
    return next(l for l in lines if l.startswith(('import ', 'from ')) and src.count(l) == 1)

def p3(repo, tmp):
    cdir = campaign_dir(repo); cat = json.load(open(os.path.join(cdir, 'mutants.json')))
    exp = json.load(open(os.path.join(cdir, 'expected.json')))
    real = next(m for m in cat['mutants'] if m['id'] == 'memo_noninterned')
    tgt = os.path.join(repo, 'phase3_1', 'source_axiom_v07_phase3_1', 'compiler.py'); line = unique_import_line(tgt)
    syn = [real,
           {'id': 'selftest_process_exit', 'file': 'compiler.py', 'old': line, 'new': 'import os; os._exit(3)\n' + line, 'origins': ['selftest']},
           {'id': 'selftest_syntax_error', 'file': 'compiler.py', 'old': line, 'new': line + 'def (\n', 'origins': ['selftest']}]
    json.dump({**cat, 'mutants': syn}, open(os.path.join(cdir, 'mutants.json'), 'w'))
    exp['current:selftest_process_exit'] = {'status': 'killed'}; exp['current:selftest_syntax_error'] = {'status': 'killed'}
    json.dump(exp, open(os.path.join(cdir, 'expected.json'), 'w'))
    d = os.path.join(tmp, 'm_crash')
    rc, out = sh([sys.executable, os.path.join(cdir, 'campaign.py'), '--only',
                  'current:memo_noninterned,current:selftest_process_exit,current:selftest_syntax_error', '--out', d], cdir)
    st = {}
    for f in glob.glob(os.path.join(d, 'results_*.json')):
        for r in json.load(open(f))['results']: st[r['unit']] = r['status']
    ok = (st.get('current:memo_noninterned') == 'killed' and st.get('current:selftest_process_exit') not in (None, 'killed')
          and st.get('current:selftest_syntax_error') not in (None, 'killed'))
    record('P3', ok, f'statuses={st} rc={rc}')

def p4(repo):
    rq, oq = sh(['sh', 'run_audit.sh', 'quick', '1'], repo); rf, of = sh(['sh', 'run_audit.sh', 'full', '1'], repo)
    logs = sorted(glob.glob(os.path.join(repo, 'audit_out', '**', 'v07_suite.log'), recursive=True))
    record('P4', rq == 0 and rf == 0 and len(logs) >= 2, f'quick rc={rq}, full rc={rf}, v07_suite.log copies={len(logs)}')

def p5(repo, tmp):
    cdir = campaign_dir(repo); d = os.path.join(tmp, 'm_rerun'); cmd = [sys.executable, os.path.join(cdir, 'campaign.py'), '--only', 'current:check_dup_names_allowed', '--out', d]
    r1, o1 = sh(cmd, cdir); files = sorted(glob.glob(os.path.join(d, 'results_*.json')))
    before = {f: open(f, 'rb').read() for f in files}
    r2, o2 = sh(cmd, cdir); after = {f: open(f, 'rb').read() for f in sorted(glob.glob(os.path.join(d, 'results_*.json')))}
    kept = all(after.get(f) == b for f, b in before.items())
    record('P5', r1 == 0 and len(files) == 1 and r2 != 0 and kept, f'first rc={r1} files={len(files)}; second rc={r2}; first result kept={kept}')

def p7(repo):
    cdir = campaign_dir(repo); g = os.path.join(repo, 'phase3_1', 'scripts', 'differential_graph.py'); orig = open(g).read()
    ev = os.path.join(cdir, 'survivor_evidence.py'); args = [sys.executable, ev, '--n', '30', '--seeds', '5', 'current:input_key_not_cached']
    rc0, out0 = sh(args, cdir)
    zero = ('import json, sys\nkeys = ["outcome_mismatch", "ir_or_guard_mismatch", "json_vs_compact_mismatch", "run_mismatch_old_new", '
            '"new_vs_numpy_value_mismatch", "new_err_numpy_ok", "new_ok_numpy_err"]\nsd = sys.argv[4]\n'
            'json.dump({"stats": {k: 0 for k in keys}}, open("diff_graph_seed%s.json" % sd, "w"))\nsys.exit(99)\n')
    open(g, 'w').write(zero)
    try: rc1, out1 = sh(args, cdir)
    finally: open(g, 'w').write(orig)
    record('P7', rc0 == 0 and rc1 != 0 and 'ALL SURVIVOR EVIDENCE MATCHED' not in out1, f'control rc={rc0}; sabotaged graph differential: rc={rc1}')

def main(argv):
    root = os.path.abspath(argv[0]); only = None
    if '--only' in argv: only = set(argv[argv.index('--only') + 1].split(','))
    want = lambda *ids: only is None or any(i in only for i in ids)
    tmp, repo = copy_repo(root)
    try:
        if want('P1', 'P6'): p1_p6(repo, tmp)
        if want('P2', 'P2a', 'P2b', 'P2c'): p2(repo)
        if want('P4'): p4(repo)
        if want('P5'): p5(repo, tmp)
        if want('P7'): p7(repo)
        if want('P3'): p3(repo, tmp)  # last: rewrites the copy's catalog
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [p for p, ok, _ in RESULTS if not ok]
    print(f'harness self-tests: {len(RESULTS) - len(bad)} of {len(RESULTS)} passed' + (f'; FAILED: {",".join(bad)}' if bad else ''))
    print('ALL HARNESS SELF-TESTS PASSED' if not bad else 'HARNESS SELF-TESTS FAILED'); return 0 if not bad else 1

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
