"""Phase 1A scaling: chain a+b+... and balanced tree over n symbolic 1-D inputs.
Usage: python3 scaling_before_after.py <axiom_dir> <label> <n,n,...> [reps]
Reports per n: guards, unique guards, compile time (median of reps), Runtime.run time (median of reps, inputs np.ones(3)).
Timings are noisy (shared ~1.5 CPU container); descriptive data only."""
import sys, time, json, statistics, numpy as np
sys.path.insert(0, sys.argv[1]); from axiom import TensorSpec, Dim; from compiler import Compiler, Runtime
label = sys.argv[2]; ns = [int(x) for x in sys.argv[3].split(',')]; reps = int(sys.argv[4]) if len(sys.argv) > 4 else 5
def balanced(xs): return xs[0] if len(xs) == 1 else f'({balanced(xs[:len(xs)//2])}+{balanced(xs[len(xs)//2:])})'
rows = []
for shape in ('chain', 'balanced'):
    for n in ns:
        names = [f'i{k}' for k in range(n)]; spec = {c: TensorSpec((Dim(c.upper()),)) for c in names}
        src = '+'.join(names) if shape == 'chain' else balanced(names)
        ct = []
        for _ in range(reps):
            t = time.perf_counter(); p = Compiler(spec).compile(src); ct.append(time.perf_counter() - t)
        vals = {c: np.ones(3) for c in names}; rt = []
        for _ in range(reps):
            t = time.perf_counter(); out = Runtime().run(p, vals); rt.append(time.perf_counter() - t)
        assert np.array_equal(out, np.full(3, float(n)))
        r = {'label': label, 'shape': shape, 'n': n, 'guards': len(p.guards), 'unique': len(set(p.guards)), 'instrs': len(p.code),
             'compile_median_s': round(statistics.median(ct), 6), 'run_median_s': round(statistics.median(rt), 6), 'reps': reps}
        rows.append(r); print(json.dumps(r), flush=True)
