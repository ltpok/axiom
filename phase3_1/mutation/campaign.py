"""Axiom mutation campaign (Phase 3.1). Reproducible, shardable, auditor-sandbox friendly. Needs python3 + numpy only.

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
killed = some test failed/errored (or the suite crashed). Status compared strictly with expected.json; the killing-test
list is recorded and compared as information only (a different killer does not fail the run).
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
    if r.returncode != 0 and not killers: killers = ['<suite crashed: ' + (text.strip().splitlines() or ['no output'])[-1][:120] + '>']
    ran = [int(m.group(1)) for m in re.finditer(r'^Ran (\d+) tests? in', text, re.M)]
    return r.returncode != 0, killers, (last[-1] if last else '?'), (ran[-1] if ran else 0)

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
                k, killers, last, ran1 = run_tests(dst, [], True); stage = 1; ran2 = None
                if not k: k, killers, last, ran2 = run_tests(dst, ['-f'] + BUDGETED, False); stage = 2
            finally:
                open(p, 'w').write(base)
            r = {'unit': uid, 'status': 'killed' if k else 'survived', 'killers': killers, 'stage': stage, 'last_line': last, 'tests_ran': [ran1, ran2]}
            # a survivor only counts if stage 1 ran the whole suite and stage 2 ran every budgeted test (no silent shrink)
            if not k and (ran1 != SUITE_TESTS[s] or ran2 != BUDGETED_N):
                r['status'] = 'incomplete_run'; r['reason'] = f'ran {ran1}/{SUITE_TESTS[s]} + {ran2}/{BUDGETED_N}'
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
    json.dump({'python': sys.version.split()[0], 'results': res, 'all_ok': ok}, open(out_path, 'w'), indent=1)
    return ok

def main():
    a = argparse.ArgumentParser(); a.add_argument('--set', default='all', choices=['current', 'p3claim', 'all'])
    a.add_argument('--shard'); a.add_argument('--plan', type=int); a.add_argument('--only'); a.add_argument('--merge', action='store_true')
    a.add_argument('--out', default=os.path.join(ROOT, 'audit_out', 'mutation')); a = a.parse_args()
    exp = json.load(open(os.path.join(HERE, 'expected.json'))) if os.path.exists(os.path.join(HERE, 'expected.json')) else {}
    us = units(a.set); os.makedirs(a.out, exist_ok=True)
    if a.plan:
        shards, load = plan(us, a.plan, exp)
        for i, (sh, l) in enumerate(zip(shards, load), 1): print(f'shard {i}/{a.plan}: {len(sh)} units, est {l:.0f} s')
        return 0
    if a.merge:
        rows = {}
        for f in sorted(glob.glob(os.path.join(a.out, 'results_*.json'))):
            for r in json.load(open(f))['results']: rows.setdefault(r['unit'], []).append(r)
        want = {f'{s}:{m["id"]}' for s, m in us}; missing = sorted(want - set(rows)); dup = sorted(k for k, v in rows.items() if len(v) > 1)
        bad = sorted(k for k, v in rows.items() if k in want and not all(r['status_match'] and not r.get('restore_error') for r in v))
        summ = {}
        for k in want & set(rows):
            s = k.split(':')[0]; summ.setdefault(s, {}); st = rows[k][0]['status']; summ[s][st] = summ[s].get(st, 0) + 1
        print(json.dumps({'units_expected': len(want), 'units_run': len(want & set(rows)), 'missing': missing, 'run_more_than_once': dup, 'status_mismatch': bad, 'summary': summ}, indent=1))
        ok = not missing and not bad
        print('ALL MUTATION RESULTS MATCHED' if ok else 'MUTATION CAMPAIGN INCOMPLETE OR MISMATCHED'); return 0 if ok else 1
    if a.only:
        sel = set(a.only.split(',')); us = [u for u in us if u[1]['id'] in sel or f'{u[0]}:{u[1]["id"]}' in sel]; tag = 'only_' + hashlib.sha1(a.only.encode()).hexdigest()[:8]
    elif a.shard:
        i, n = map(int, a.shard.split('/')); us = plan(us, n, exp)[0][i - 1]; tag = f'{a.set}_shard{i}of{n}'
    else: tag = f'{a.set}_all'
    t0 = time.time(); ok = run_units(us, exp, os.path.join(a.out, f'results_{tag}.json'))
    print(f'{len(us)} units in {time.time() - t0:.0f} s -> {os.path.join(a.out, "results_" + tag + ".json")}')
    print('ALL EXPECTED RESULTS MATCHED' if ok else 'SOME RESULTS DID NOT MATCH'); return 0 if ok else 1

if __name__ == '__main__': sys.exit(main())
