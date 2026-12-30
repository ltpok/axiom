"""Phase 1A scaling: chain a+b+... and balanced tree over n symbolic 1-D inputs.
Usage: python3 scaling_before_after.py <axiom_dir> <label> <n,n,...> [reps]
Reports per n: guards, unique guards, compile time (median of reps), Runtime.run time (median of reps, inputs np.ones(3)).
Timings are noisy (shared ~1.5 CPU container); descriptive data only."""
import sys, time, json, statistics, numpy as np
sys.path.insert(0, sys.argv[1]); from axiom import TensorSpec, Dim; from compiler import Compiler, Runtime
label = sys.argv[2]; ns = [int(x) for x in sys.argv[3].split(',')]; reps = int(sys.argv[4]) if len(sys.argv) > 4 else 5
def balanced(xs): return xs[0] if len(xs) == 1 else f'({balanced(xs[:len(xs)//2])}+{balanced(xs[len(xs)//2:])})'
rows = []
def mixed(n):
    specs = {'x': TensorSpec((Dim('X'), Dim('F0')))}; src = 'x'
    for k in range(1, n + 1):
        specs[f'y{k}'] = TensorSpec((Dim(f'Y{k}'), 1)); specs[f'w{k}'] = TensorSpec((Dim(f'E{k}'), Dim(f'F{k}')))
        src = f'(({src})+y{k})@w{k}'
    return specs, src
for shape in ('chain', 'balanced', 'mixed'):
    for n in ns:
        names = [f'i{k}' for k in range(n)]; spec = {c: TensorSpec((Dim(c.upper()),)) for c in names}
        src = '+'.join(names) if shape == 'chain' else balanced(names)
        if shape == 'mixed': spec, src = mixed(n)
        ct = []
        for _ in range(reps):
            t = time.perf_counter(); p = Compiler(spec).compile(src); ct.append(time.perf_counter() - t)
        vals = {c: np.ones(3) for c in names} if shape != 'mixed' else {k: np.ones(tuple(3 if not isinstance(d, int) else d for d in v.shape)) for k, v in spec.items()}
        rt = []
        for _ in range(reps):
            t = time.perf_counter(); out = Runtime().run(p, vals); rt.append(time.perf_counter() - t)
        if shape != 'mixed': assert np.array_equal(out, np.full(3, float(n)))
        else:
            ref = vals['x']
            for k in range(1, n + 1): ref = (ref + vals[f'y{k}']) @ vals[f'w{k}']
            assert np.allclose(out, ref)
        r = {'label': label, 'shape': shape, 'n': n, 'guards': len(p.guards), 'unique': len(set(p.guards)), 'instrs': len(p.code),
             'compile_median_s': round(statistics.median(ct), 6), 'run_median_s': round(statistics.median(rt), 6), 'reps': reps}
        rows.append(r); print(json.dumps(r), flush=True)
