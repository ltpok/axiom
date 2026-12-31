"""M5-P3 lock mutation check. Usage: python3 lock_mutation_check.py <m5p3_source_dir> [lock_programs] [seed]
Each mutant breaks ONE pipeline (Graph/Solver A or Compiler/Solver B) on a temporary copy. For each mutant:
  lock        = cross_solver_lock total_mismatches > 0 (killed) on <lock_programs> programs of <seed>
  test_m5p3   = `python3 -m unittest test_m5p3` exits non-zero (killed)
  old_suite   = the pre-existing 172-test suite (all test_*.py except test_m5p3) exits non-zero (recorded only)
The source directory itself is never modified; its file hashes are checked before and after.
Writes lock_mutation_results.json in CWD and exits 1 unless every mutant is killed by lock AND test_m5p3."""
import hashlib, json, os, shutil, subprocess, sys, tempfile

MUTANTS = [
    ('g_bcast_one_left', 'axiom.py', "        if a==1:return b\n", ""),
    ('g_equal_no_conflict', 'axiom.py',
     "            if a in self.value and self.value[a]!=b: raise AxiomError(f'Incompatible dimensions: {self.value[a]} != {b}', code='SHAPE_CONTRADICTION')\n", ""),
    ('g_evaldim_accept', 'axiom.py',
     "    raise AxiomError(f'Runtime broadcast mismatch: {a}, {b}', code='BROADCAST_GUARD_FAILED')", "    return a"),
    ('g_matmul_wrong_dim', 'axiom.py', "solver.equal(a.shape[1],b.shape[0]);shape", "solver.equal(a.shape[0],b.shape[0]);shape"),
    ('c_fold_one_right', 'compiler.py', "        if b==1: return a\n", ""),
    ('c_equal_drop_guard', 'compiler.py', "            self.guards.append(Guard('equal',a,b)); return", "            return"),
    ('c_runtime_accept', 'compiler.py',
     "            if g.kind=='broadcast' and a!=b and a!=1 and b!=1: raise AxiomError(f'Broadcast guard failed: {a}, {b}', code='BROADCAST_GUARD_FAILED')",
     "            pass"),
    ('c_matmul_wrong_dim', 'compiler.py', "solver.equal(a.shape[1],b.shape[0]); shape", "solver.equal(a.shape[0],b.shape[0]); shape"),
]


def tree_hash(d):
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        if os.path.isfile(p) and f.endswith(('.py', '.md', '.json', '.txt')):
            h.update(f.encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()


def main():
    src = os.path.abspath(sys.argv[1]); n = sys.argv[2] if len(sys.argv) > 2 else '3000'
    seed = sys.argv[3] if len(sys.argv) > 3 else '101'
    before = tree_hash(src); results = []
    old_tests = sorted(f[:-3] for f in os.listdir(src) if f.startswith('test_') and f.endswith('.py') and f != 'test_m5p3.py')
    env = dict(os.environ, AXIOM_AUDIT_QUICK='1', OPENBLAS_NUM_THREADS='1')
    for name, fname, old, new in MUTANTS:
        tmp = tempfile.mkdtemp(prefix='m5p3mut_')
        try:
            work = os.path.join(tmp, 'src'); shutil.copytree(src, work, ignore=shutil.ignore_patterns('__pycache__'))
            path = os.path.join(work, fname); text = open(path).read()
            if text.count(old) != 1:
                results.append({'mutant': name, 'status': 'not_applicable', 'occurrences': text.count(old)}); continue
            open(path, 'w').write(text.replace(old, new))
            lock = subprocess.run([sys.executable, '-W', 'ignore', os.path.join(work, 'cross_solver_lock.py'), work, n, seed],
                                  cwd=tmp, capture_output=True, text=True, env=env, timeout=600)
            try:
                st = json.load(open(os.path.join(tmp, 'cross_solver_lock.json')))['stats']
                lock_mm = st['total_mismatches']; lock_detail = {k: st[k] for k in st if k in (
                    'compile_accept_mismatch', 'compile_code_undeclared', 'node_count_mismatch', 'run_accept_mismatch',
                    'run_code_undeclared', 'shape_mismatch', 'value_mismatch', 'crash') and st[k]}
            except Exception as e:
                lock_mm = None; lock_detail = {'lock_script_failed': lock.returncode, 'err': lock.stderr[-300:]}
            t = subprocess.run([sys.executable, '-m', 'unittest', 'test_m5p3'], cwd=work, capture_output=True, text=True, env=env, timeout=600)
            o = subprocess.run([sys.executable, '-m', 'unittest'] + old_tests, cwd=work, capture_output=True, text=True, env=env, timeout=900)
            results.append({'mutant': name, 'file': fname,
                            'lock_killed': bool(lock_mm), 'lock_mismatches': lock_mm, 'lock_detail': lock_detail,
                            'test_m5p3_killed': t.returncode != 0, 'test_m5p3_tail': t.stderr.strip().splitlines()[-1:],
                            'old_suite_killed': o.returncode != 0, 'old_suite_tail': o.stderr.strip().splitlines()[-1:]})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print(json.dumps(results[-1]))
    after = tree_hash(src)
    ok = before == after and all(r.get('lock_killed') and r.get('test_m5p3_killed') for r in results)
    summary = {'source_tree_hash_before': before, 'source_tree_hash_after': after, 'unchanged': before == after,
               'mutants': len(results), 'lock_killed': sum(bool(r.get('lock_killed')) for r in results),
               'test_m5p3_killed': sum(bool(r.get('test_m5p3_killed')) for r in results),
               'old_suite_killed': sum(bool(r.get('old_suite_killed')) for r in results), 'all_killed_by_lock': ok}
    print(json.dumps(summary, indent=1))
    json.dump({'summary': summary, 'results': results}, open('lock_mutation_results.json', 'w'), indent=1)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
