"""Standalone evidence for every mutant that SURVIVES the campaign (or whose survival claim was withdrawn).
Usage: python3 phase3_2/mutation/survivor_evidence.py [ID ...] [--n 3000] [--seeds 20261230,7]
  no ID = all documented survivors. Builds the mutant in a temp copy of its target, then:
   - kind 'differential': mutant vs unmutated target through the Phase 3.1 differential scripts (graph JSON+compact,
     direct API, text, guard order + named dump). Verdict EQUIVALENT-IN-SAMPLE iff every mismatch counter is 0.
     (Random sampling is evidence, not a proof of equivalence.)
   - kind 'probe': runs scripts/probe_min_iterations.py on both and compares the printed behaviour.
     Verdict NOT-EQUIVALENT iff the outputs differ.
Exit 0 iff every verdict equals the documented one in DOC below.
Phase 3.2 (audit 0010 defects 2/4 class): every evidence subprocess must exit 0 and write a FRESH result file (deleted
before each call, per-seed names), otherwise the verdict is EVIDENCE-RUN-FAILED (a mismatch). Each run writes a new
audit_out/survivors/survivor_evidence_<UTC>_<pid>.json and never overwrites an earlier one."""
import json, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); S = os.path.join(ROOT, 'phase3_1', 'scripts')
T = {'current': 'phase3_1/source_axiom_v07_phase3_1', 'p3claim': 'phase3/source_axiom_v07_phase3'}
DOC = {  # unit -> (kind, documented verdict, why)
 'current:input_key_not_cached': ('differential', 'EQUIVALENT-IN-SAMPLE', 'both callers memoize per value before _Lowering.input; input names unique (audit 0004)'),
 'current:flatten_right_first': ('differential', 'EQUIVALENT-IN-SAMPLE', 'visit order of the flatten walk changes node numbering only; lowering order is fixed by _compile_nodes (Phase 2.1)'),
 'p3claim:v07_min_iterations_removed': ('probe', 'NOT-EQUIVALENT', 'Phase 3 called it equivalent; without a C compiler the mutant accepts native_iterations=1/-1 (Phase 3.1 Addendum 1; killed on 3.1 by BenchArgs)'),
}
KEYS = {'diff_graph': ('outcome_mismatch', 'ir_or_guard_mismatch', 'json_vs_compact_mismatch', 'run_mismatch_old_new', 'new_vs_numpy_value_mismatch', 'new_err_numpy_ok', 'new_ok_numpy_err'),
        'diff_direct_api': ('nodes_mismatch', 'tree_mismatch', 'tree_vs_nodes_mismatch', 'run_mismatch', 'numpy_mismatch', 'new_not_axiomerror'),
        'differential_result': ('compile_outcome_mismatch', 'ir_mismatch', 'guard_set_mismatch', 'run_outcome_mismatch_old_new', 'new_vs_numpy_value_mismatch', 'new_err_numpy_ok', 'new_ok_numpy_err')}
def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})
def main(argv):
    n, seeds, ids = 3000, ['20261230', '7'], []
    it = iter(argv)
    for a in it:
        if a == '--n': n = int(next(it))
        elif a == '--seeds': seeds = next(it).split(',')
        else: ids.append(a)
    cat = {m['id']: m for m in json.load(open(os.path.join(HERE, 'mutants.json')))['mutants']}
    units = [u for u in DOC if not ids or u in ids or u.split(':')[1] in ids]; allok = True; report = {}
    for u in units:
        s, mid = u.split(':'); kind, doc, why = DOC[u]; m = cat[mid]; tmp = tempfile.mkdtemp(prefix='axsurv_')
        orig = os.path.join(ROOT, T[s]); mut = os.path.join(tmp, 'mutant'); shutil.copytree(orig, mut, ignore=shutil.ignore_patterns('__pycache__'))
        p = os.path.join(mut, m['file']); src = open(p).read(); assert src.count(m['old']) == 1, u; open(p, 'w').write(src.replace(m['old'], m['new']))
        detail = {}; failures = []
        def step(script, produced, keys, label, *args):  # Phase 3.2: delete output first, require exit 0 + fresh file
            out = os.path.join(tmp, produced)
            if os.path.exists(out): os.remove(out)
            r = sh([sys.executable, '-W', 'ignore', f'{S}/{script}', *args], tmp)
            if r.returncode != 0: failures.append(f'{label}: {script} exited {r.returncode}'); return
            if not os.path.exists(out): failures.append(f'{label}: {script} wrote no {produced}'); return
            st = json.load(open(out))['stats']; detail[label] = sum(st[k] for k in keys); os.remove(out)
        if kind == 'differential':
            for sd in seeds:
                step('differential_graph.py', 'diff_graph_seed%s.json' % sd, KEYS['diff_graph'], f'diff_graph_seed{sd}', orig, mut, str(n), sd)
                step('differential_direct_api.py', 'diff_direct_api_seed%s.json' % sd, KEYS['diff_direct_api'], f'diff_direct_api_seed{sd}', orig, mut, str(n), sd)
                step('differential_old_vs_new.py', 'differential_result.json', KEYS['differential_result'], f'differential_result_seed{sd}', orig, mut, str(n), sd)
            g = sh([sys.executable, f'{S}/guard_order_and_dump.py', orig, mut], tmp)
            if g.returncode != 0 or 'different=' not in g.stdout: failures.append(f'guard_order_and_dump.py exited {g.returncode}')
            else: detail['guard_order_and_named_dump_different'] = int(g.stdout.split('different=')[1].split()[0])
            verdict = 'EVIDENCE-RUN-FAILED' if failures else ('EQUIVALENT-IN-SAMPLE' if all(v == 0 for v in detail.values()) else 'DIFFERENCE-FOUND')
        else:
            a = sh([sys.executable, f'{S}/probe_min_iterations.py', orig], tmp); b = sh([sys.executable, f'{S}/probe_min_iterations.py', mut], tmp)
            if a.returncode != 0 or b.returncode != 0: failures.append(f'probe exited original={a.returncode} mutant={b.returncode}')
            detail = {'original': a.stdout.splitlines(), 'mutant': b.stdout.splitlines()}
            verdict = 'EVIDENCE-RUN-FAILED' if failures else ('NOT-EQUIVALENT' if a.stdout != b.stdout else 'SAME-OUTPUT')
        if failures: detail['failures'] = failures
        shutil.rmtree(tmp, ignore_errors=True); ok = verdict == doc; allok &= ok
        report[u] = {'kind': kind, 'verdict': verdict, 'documented': doc, 'match': ok, 'why': why, 'detail': detail, 'n': n, 'seeds': seeds}
        print(f'{"OK " if ok else "MISMATCH"} {u}: {verdict} (documented {doc}) {json.dumps(detail) if kind == "differential" else ""}', flush=True)
    out = os.path.join(ROOT, 'audit_out', 'survivors'); os.makedirs(out, exist_ok=True)  # Phase 3.2: one new file per run
    path = os.path.join(out, time.strftime('survivor_evidence_%Y%m%dT%H%M%SZ', time.gmtime()) + f'_{os.getpid()}.json')
    json.dump(report, open(path, 'x'), indent=1); print(f'evidence written to {path}')
    print('ALL SURVIVOR EVIDENCE MATCHED' if allok else 'SURVIVOR EVIDENCE MISMATCH'); return 0 if allok else 1
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
