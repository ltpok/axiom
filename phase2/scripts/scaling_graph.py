"""Descriptive scaling (not an official benchmark; shared noisy CPU). Usage: scaling_graph.py <dir> <tag> <max_n_doubling> <reps>
Shapes: doubling (compact + json), random shared DAG (compact, symbolic 1-D dims, operands from a recent window,
expanded tree grows fast), linear chain (json). Median compile time; Runtime run for doubling. Prints JSONL."""
import sys, json, time, random, statistics, numpy as np
sys.path.insert(0, sys.argv[1])
from axiom import TensorSpec, Dim
from compact import compile_compact
from structured import compile_graph
from compiler import Runtime
tag, maxd, reps = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}
def ref(i): return str(i) if i < 10 else '{%d}' % i
def doubling(n): return 'A00 ' + ' '.join('A' + ref(i) + ref(i) for i in range(3, 3 + n - 1))
def chain_json(n): return json.dumps({'inputs': list(S2), 'nodes': [['add', 0, 1]] + [['add', 2 + k, 2] for k in range(1, n)], 'output': 2 + n})
SY = {f'i{j}': TensorSpec((Dim(f'D{j}'),)) for j in range(8)}
def rand_dag(n, seed=0):
    R = random.Random(seed); k = 8; parts = []
    for i in range(n):
        c = k + i; a = c - 1; b = max(0, c - 1 - R.randint(0, 3)); parts.append(R.choice('AP') + ref(a) + ref(b))
    return ' '.join(parts)
def med(fn):
    ts = []
    for _ in range(reps): t = time.perf_counter(); r = fn(); ts.append(time.perf_counter() - t)
    return statistics.median(ts), r
sizes = [n for n in (8, 12, 16, 20, 22, 24, 32, 64, 128, 256, 512) if n <= maxd]
for n in sizes:
    for shape, fn in (('doubling_compact', lambda: compile_compact(doubling(n), S2)), ('doubling_json', lambda: compile_graph(json.dumps({'inputs': list(S2), 'nodes': [['add', 0, 0]] + [['add', 2 + k, 2 + k] for k in range(1, n)], 'output': 2 + n}), S2)),
                      ('random_shared_compact', lambda: compile_compact(rand_dag(n), SY)), ('chain_json', lambda: compile_graph(chain_json(n), S2))):
        c, p = med(fn); row = {'tag': tag, 'shape': shape, 'n': n, 'instrs': len(p.code), 'guards': len(p.guards), 'compile_median_s': round(c, 6)}
        if shape == 'doubling_compact':
            x = np.ones((2, 2)); r, out = med(lambda: Runtime().run(p, {'x': x})); row['run_median_s'] = round(r, 6); row['correct'] = bool(np.array_equal(out, x * 2.0 ** n))
        print(json.dumps(row), flush=True)
