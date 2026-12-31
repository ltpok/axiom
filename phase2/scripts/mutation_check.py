"""Mutation check of Phase 2 code. Run on a COPY of the Phase 2 source dir: python3 mutation_check.py <copy_dir>
Each mutant edits one spot, runs the full suite (incl. test_phase2 Scale tests with 60 s harness budget) and
a short graph differential vs the unmutated copy is NOT used (suite only). Restores the file after each mutant."""
import sys, os, subprocess, shutil
d = sys.argv[1]
M = {
 'op_key_drops_right': ('compiler.py', "key=(sym,a.id,b.id)", "key=(sym,a.id)"),
 'op_key_drops_op': ('compiler.py', "key=(sym,a.id,b.id)", "key=(a.id,b.id)"),
 'input_key_not_cached': ('compiler.py', "        key=('name',name)\n        if key in self.cache: return self.cache[key]", "        key=('name',name,len(self.code))"),
 'nodes_memo_removed': ('compiler.py', "            if v in memo: return memo[v]\n            if v<n", "            if v<n"),
 'nodes_right_first': ('compiler.py', "op,a,b=nodes[v-n]; x=lower(a); y=lower(b)", "op,a,b=nodes[v-n]; y=lower(b); x=lower(a)"),
 'nodes_operands_swapped': ('compiler.py', "ins=low.op(op,x,y)", "ins=low.op(op,y,x)"),
 'structured_ref_bound_off_by_one': ('structured.py', "r>=count for r in node[1:]", "r>count for r in node[1:]"),
 'structured_count_not_incremented': ('structured.py', "ops.append((OPS[node[0]], node[1], node[2])); count += 1", "ops.append((OPS[node[0]], node[1], node[2]))"),
 'compact_wrong_op_map': ('compact.py', "ops=[(GRAPH_OPS[op],a,b)", "ops=[('+',a,b)"),
}
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
for name, (f, o, n) in M.items():
    if ONLY and name not in ONLY: continue
    p = os.path.join(d, f); base = open(p).read(); assert base.count(o) == 1, name
    open(p, 'w').write(base.replace(o, n)); shutil.rmtree(os.path.join(d, '__pycache__'), ignore_errors=True)
    r = subprocess.run([sys.executable, '-m', 'unittest'], cwd=d, capture_output=True, text=True, env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})
    last = [l for l in r.stderr.splitlines() if l.startswith(('OK', 'FAILED'))]
    fails = sorted({l.split('(')[0].split()[-1] for l in r.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))})
    print(f'{name}: killed={r.returncode != 0} {last[-1] if last else "?"} {fails[:4]}', flush=True)
    open(p, 'w').write(base)
