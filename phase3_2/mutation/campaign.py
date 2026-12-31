"""Axiom mutation campaign (Phase 3.2; Phase 3.1 runner + audit 0010 false-positive fixes). Reproducible, shardable, auditor-sandbox friendly. Needs python3 + numpy only.

Usage (from the repo root, or anywhere):
  python3 phase3_1/mutation/campaign.py --plan N            # show the shard plan for N shards with estimated seconds
  python3 phase3_1/mutation/campaign.py --shard i/N         # run shard i of N (1-based); writes audit_out/mutation/
  python3 phase3_1/mutation/campaign.py --only ID[,ID...]   # run selected mutants (set:ID or ID; ID matches all sets)
  python3 phase3_1/mutation/campaign.py --merge             # combine every shard result in audit_out/mutation/, check coverage
  options: --set current|p3claim|all (default all), --out DIR

Sets (each unit = one mutant applied to one target):
  current : every catalog mutant (mutants.json) on the Phase 3.1 source. Spot must occur exactly once, else NOT_APPLICABLE.
  p3claim : the 30 Phase 3 mutants on the unmodified Phase 3 source (reproduces the "29/30" claim audit 0007 left open).

Per unit: copy target into a temp dir once per run, apply the one-spot edit, run
  stage 1: `python3 -m unittest` (whole suite discovered in the target) with AXIOM_AUDIT_QUICK=1 (budgeted tests skipped);
  stage 2: only if stage 1 did not kill: the budgeted tests (test_phase2.Scale, test_phase2_1.SlowDirectTree) without
           AXIOM_AUDIT_QUICK, failfast. Stage 1 + stage 2 together = the full suite.
then restore the file and verify its SHA-256 equals the original. At the end of the run the temp copy's tree hash must
equal the target's pinned tree hash (expected.json) and the target directory itself must be unchanged.
Classification (Phase 3.2, audit 0010 defect 3):
  killed   = unittest itself reported >=1 NAMED failing/erroring test, printed its normal summary ("FAILED (...)"), exited 1,
             AND stage 1 ran the COMPLETE suite (exact test count). A stage-2 kill additionally needs stage 1 complete;
             stage 2 keeps failfast (documented: only after a named budgeted-test failure, to keep shards under ~2 min).
  survived = stage 1 complete and OK, stage 2 ran all budgeted tests and OK.
  crashed  = anything else with a nonzero exit: process killed/exited abnormally, no summary, import failure that shrinks
             the discovered suite, wrong exit code. Never counted as killed; never expected -> always a mismatch.
Status compared strictly with expected.json; the killing-test list is informational.
Output (defect 4): results files are never overwritten; rerunning into a dir that already holds the same results file
exits 2. Merge (defects 1, 6): rejects duplicate units, unknown units, missing units, any crashed/restore error, any file
written against a different expected.json, and RECOMPUTES every status against expected.json (stored status_match ignored).
Exit code: 0 iff every unit ran, matched its expected status and all hash checks passed.
No timeouts are added: budgeted tests carry their own documented 60 s / 30 s budgets."""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
TARGETS = {'current': 'phase3_1/source_axiom_v07_phase3_1', 'p3claim': 'phase3/source_axiom_v07_phase3'}
BUDGETED = ['test_phase2.Scale', 'test_phase2_1.SlowDirectTree']
SUITE_TESTS = {'current': 172, 'p3claim': 163}          # unittest discover counts (quick-mode skips still count as run)
BUDGETED_TESTS = {'current': BUDGETED, 'p3claim': BUDGETED}  # 3 test methods in both targets
BUDGETED_N = 3
DEFAULT_EST = 7.0
EXP_SHA = None

def tree_hash(d):
    h = hashlib.sha256()
    for dp, dn, fn in os.walk(d):
        dn[:] = sorted(x for x in dn if x != '__pycache__')
        for f in sorted(fn):
            if f.endswith('.pyc'): continue
            p = os.path.join(dp, f); h.update(os.path.relpath(p, d).encode() + b'\0'); h.update(open(p, 'rb').read() + b'\0')
    return h.hexdigest()

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def units(sel):
    cat = json.load(open(os.path.join(HERE, 'mutants.json')))['mutants']
    out = []
    if sel in ('current', 'all'): out += [('current', m) for m in cat]
    if sel in ('p3claim', 'all'): out += [('p3claim', m) for m in cat if 'phase3' in m['origins']]
    return out

def plan(us, n, exp):
    est = lambda u: exp.get(f'{u[0]}:{u[1]["id"]}', {}).get('seconds', DEFAULT_EST)
    shards = [[] for _ in range(n)]; load = [0.0] * n
    for u in sorted(us, key=lambda u: (-est(u), u[0], u[1]['id'])):  # deterministic LPT
        k = min(range(n), key=lambda i: (load[i], i)); shards[k].append(u); load[k] += est(u)
    return shards, load

def run_tests(d, args, quick):
    env = {**os.environ, 'OPENBLAS_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1'}
    if quick: env['AXIOM_AUDIT_QUICK'] = '1'
    else: env.pop('AXIOM_AUDIT_QUICK', None)
    with tempfile.TemporaryFile('w+') as log:  # file, not pipe: inherited-pipe daemons cannot block us (audit 0007 note)
        r = subprocess.run([sys.executable, '-m', 'unittest'] + args, cwd=d, stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env)
        log.seek(0); text = log.read()
    killers = sorted({m.group(1) for m in re.finditer(r'^(?:FAIL|ERROR): \S+ \(([^)]+)\)', text, re.M)})
    last = [l for l in text.splitlines() if l.startswith(('OK', 'FAILED'))]
    ran = [int(m.group(1)) for m in re.finditer(r'^Ran (\d+) tests? in', text, re.M)]
    tail = (text.strip().splitlines() or ['no output'])[-1][:160]
    return r.returncode, killers, (last[-1] if last else '?'), (ran[-1] if ran else 0), tail

def classify(rc, killers, last, ran, want_ran, exact):
    """-> 'ok' | 'killed' | 'crashed:<reason>' for one unittest invocation (Phase 3.2)."""
    count_ok = (ran == want_ran) if exact else (1 <= ran <= want_ran)
    if rc == 0 and last.startswith('OK') and ran == want_ran: return 'ok'
    if rc == 1 and last.startswith('FAILED') and killers and count_ok: return 'killed'
    return f'crashed:rc={rc} ran={ran}/{want_ran} last={last!r} named_failures={len(killers)}'

def run_units(us, exp, out_path):
    copies = {}; res = []; ok = True
    for s in sorted({u[0] for u in us}):
        src = os.path.join(ROOT, TARGETS[s]); th = tree_hash(src); want = exp.get('_tree_hash', {}).get(s)
        if want and th != want: print(f'TARGET HASH MISMATCH {s}: {th} != pinned {want}'); ok = False
        tmp = tempfile.mkdtemp(prefix=f'axmut_{s}_'); dst = os.path.join(tmp, 'src'); shutil.copytree(src, dst, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        copies[s] = (src, th, dst, tmp)
    for s, m in us:
        uid = f'{s}:{m["id"]}'; src, th, dst, _ = copies[s]; p = os.path.join(dst, m['file']); base = open(p).read(); h0 = sha(p)
        t0 = time.time(); e = exp.get(uid, {})
        if base.count(m['old']) != 1:
            r = {'unit': uid, 'status': 'not_applicable', 'reason': f'spot occurs {base.count(m["old"])} times in {m["file"]}', 'killers': [], 'stage': None}
        else:
            open(p, 'w').write(base.replace(m['old'], m['new']))
            try:
                rc, killers, last, ran1, tail = run_tests(dst, [], True); stage = 1; ran2 = None
                c = classify(rc, killers, last, ran1, SUITE_TESTS[s], True)
                if c == 'ok':  # stage 1 complete and green -> stage 2 (budgeted tests, failfast)
                    rc, killers, last, ran2, tail = run_tests(dst, ['-f'] + BUDGETED, False); stage = 2
                    c = classify(rc, killers, last, ran2, BUDGETED_N, False)
            finally:
                open(p, 'w').write(base)
            status = {'ok': 'survived', 'killed': 'killed'}.get(c, 'crashed')
            r = {'unit': uid, 'status': status, 'killers': killers, 'stage': stage, 'last_line': last, 'tests_ran': [ran1, ran2], 'exit_code': rc}
            if status == 'crashed': r['reason'] = c[len('crashed:'):] + f' tail={tail!r}'
            if sha(p) != h0: r['restore_error'] = True; ok = False
        r['seconds'] = round(time.time() - t0, 1); r['origins'] = m['origins']; r['file'] = m['file']
        r['expected'] = e.get('status'); r['status_match'] = r['status'] == e.get('status')
        r['killers_match'] = (r['killers'] == e.get('killers')) if e else None
        ok &= r['status_match'] and not r.get('restore_error'); res.append(r)
        flag = 'OK ' if r['status_match'] else 'MISMATCH'
        print(f'{flag} {uid}: {r["status"]} (expected {r["expected"]}) stage={r["stage"]} {r["seconds"]}s killers={r["killers"][:3]}', flush=True)
    for s, (src, th, dst, tmp) in copies.items():
        after_copy, after_src = tree_hash(dst), tree_hash(src)
        if after_copy != th or after_src != th: print(f'TREE HASH CHANGED {s}: copy={after_copy == th} target={after_src == th}'); ok = False
        else: print(f'tree hash verified {s}: {th[:16]}... (copy restored byte-identical, target untouched)')
        shutil.rmtree(tmp, ignore_errors=True)
    json.dump({'python': sys.version.split()[0], 'results': res, 'all_ok': ok, 'expected_sha256': EXP_SHA}, open(out_path, 'x'), indent=1)
    return ok

def main():
    a = argparse.ArgumentParser(); a.add_argument('--set', default='all', choices=['current', 'p3claim', 'all'])
    a.add_argument('--shard'); a.add_argument('--plan', type=int); a.add_argument('--only'); a.add_argument('--merge', action='store_true')
    a.add_argument('--out', default=os.path.join(ROOT, 'audit_out', 'mutation')); a = a.parse_args()
    global EXP_SHA
    ep = os.path.join(HERE, 'expected.json'); exp = json.load(open(ep)); EXP_SHA = sha(ep)
    us = units(a.set); os.makedirs(a.out, exist_ok=True)
    if a.plan:
        shards, load = plan(us, a.plan, exp)
        for i, (sh, l) in enumerate(zip(shards, load), 1): print(f'shard {i}/{a.plan}: {len(sh)} units, est {l:.0f} s')
        return 0
    if a.merge:
        rows = {}; files = sorted(glob.glob(os.path.join(a.out, 'results_*.json'))); file_problems = []
        for f in files:
            d = json.load(open(f))
            if d.get('expected_sha256') != EXP_SHA: file_problems.append(f'{os.path.basename(f)}: written against a different expected.json')
            if d.get('all_ok') is not True: file_problems.append(f'{os.path.basename(f)}: run reported all_ok={d.get("all_ok")}')
            for r in d['results']: rows.setdefault(r['unit'], []).append(r)
        want = {f'{s}:{m["id"]}' for s, m in us}; missing = sorted(want - set(rows)); unknown = sorted(set(rows) - want)
        dup = sorted(k for k, v in rows.items() if len(v) > 1)
        # recompute: never trust a stored status_match (audit 0010 defect 1 follow-up)
        bad = sorted(k for k, v in rows.items() if k in want and not all(r.get('status') == exp.get(k, {}).get('status') and not r.get('restore_error') for r in v))
        crashed = sorted(k for k, v in rows.items() if any(r.get('status') == 'crashed' for r in v))
        summ = {}
        for k in want & set(rows):
            s = k.split(':')[0]; summ.setdefault(s, {}); st = rows[k][0]['status']; summ[s][st] = summ[s].get(st, 0) + 1
        print(json.dumps({'result_files': len(files), 'units_expected': len(want), 'units_run': len(want & set(rows)), 'missing': missing,
                          'unknown_units': unknown, 'run_more_than_once': dup, 'status_mismatch': bad, 'crashed': crashed,
                          'file_problems': file_problems, 'summary': summ}, indent=1))
        ok = bool(files) and not (missing or unknown or dup or bad or crashed or file_problems)
        print('ALL MUTATION RESULTS MATCHED' if ok else 'MUTATION CAMPAIGN INCOMPLETE OR MISMATCHED'); return 0 if ok else 1
    if a.only:
        sel = set(a.only.split(',')); us = [u for u in us if u[1]['id'] in sel or f'{u[0]}:{u[1]["id"]}' in sel]; tag = 'only_' + hashlib.sha1(a.only.encode()).hexdigest()[:8]
    elif a.shard:
        i, n = map(int, a.shard.split('/')); us = plan(us, n, exp)[0][i - 1]; tag = f'{a.set}_shard{i}of{n}'
    else: tag = f'{a.set}_all'
    outp = os.path.join(a.out, f'results_{tag}.json')
    if os.path.exists(outp):  # audit 0010 defect 4: never overwrite earlier evidence
        print(f'REFUSING to overwrite existing {outp}; use a new --out directory'); return 2
    t0 = time.time(); ok = run_units(us, exp, outp)
    print(f'{len(us)} units in {time.time() - t0:.0f} s -> {os.path.join(a.out, "results_" + tag + ".json")}')
    print('ALL EXPECTED RESULTS MATCHED' if ok else 'SOME RESULTS DID NOT MATCH'); return 0 if ok else 1

if __name__ == '__main__': sys.exit(main())
