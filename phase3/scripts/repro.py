"""Phase 3 reproduction of every backlog item on a given source dir (run before = Phase 2.1, after = Phase 3).
Usage: python3 repro.py <source_dir>   (cwd-independent; runs benchmark scripts as subprocesses inside the dir)
Each item prints one line: ITEM | observation. Expectations are written in AXIOM_PHASE3.md before the after-run."""
import sys, os, json, time, subprocess, tempfile, shutil, re, itertools, pathlib
D = os.path.realpath(sys.argv[1]); sys.path.insert(0, D); os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
from axiom import TensorSpec, Dim, AxiomError
from compiler import Compiler
from structured import compile_graph, StructuredError
from compact import load_compact, compile_compact
from native import emit_executable
def out(item, obs): print(f'{item} | {obs}', flush=True)
S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}

# H3 + L5: synthetic replay, 2 trials: trial 1 correct at attempt 1; trial 2 wrong twice (SYNTHETIC, generation_ms=0)
rows = [dict(case='linear', format='text', trial=1, attempt=1, model='SYNTHETIC', source='x @ w + b', generation_ms=0),
        dict(case='linear', format='text', trial=2, attempt=1, model='SYNTHETIC', source='x @ w', generation_ms=0),
        dict(case='linear', format='text', trial=2, attempt=2, model='SYNTHETIC', source='w @ x + b', generation_ms=0)]
td = tempfile.mkdtemp(); f = pathlib.Path(td) / 'r.jsonl'; f.write_text('\n'.join(map(json.dumps, rows)) + '\n')
r = subprocess.run([sys.executable, 'benchmark_ai.py', str(f)], cwd=D, capture_output=True, text=True)
lines = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
trials = [l for l in lines if 'trial' in l]; summ = [l for l in lines if 'summary' in l]
out('H3', f'rc={r.returncode} trial_rows={len(trials)} (2 trials in input) failed_trial_reported={any(t.get("success") is False for t in trials)} '
    f'summary={summ[0]["summary"] if summ else None}')
bad = f.with_name('bad.jsonl'); bad.write_text(json.dumps({**rows[0], 'attempt': 0}) + '\n')
r2 = subprocess.run([sys.executable, '-O', 'benchmark_ai.py', str(bad)], cwd=D, capture_output=True, text=True)
out('L5', f'python -O with attempt=0 row: rc={r2.returncode} stdout_rows={len([l for l in r2.stdout.splitlines() if l.strip()])} stderr_tail={r2.stderr.strip().splitlines()[-1:]}')

# M1: operand swap visible in dump?
p1 = Compiler(S2).compile('x @ w'); p2 = Compiler(S2).compile('w @ x')
out('M1', f'dump(x@w)==dump(w@x): {p1.dump() == p2.dump()}  first line: {p1.dump().splitlines()[0]!r}')

# M2: depth<=2 expressions accepted by the benchmark oracle but non-equivalent on random 2x2 inputs
sys.path.insert(0, D); import benchmark_ai as BA
def exprs(depth):
    leaves = ['x', 'w', 'b']
    if depth == 0: return leaves
    sub = exprs(depth - 1); res = set(sub)
    for l, rr in itertools.product(sub, repeat=2):
        for op in '+*@': res.add(f'({l}{op}{rr})')
    return sorted(res)
rng = np.random.default_rng(2026); RND = [{k: rng.normal(size=(2, 2)) for k in 'xwb'} for _ in range(3)]
REF = {'linear': 'x@w+b', 'mixed': '(x@w+b)*x', 'branch': '(x@w)+(x*b)'}
cands = exprs(2)
def ev(e, v): return eval(e, {}, v)
for case, ref in REF.items():
    noneq = [c for c in cands if not all(np.allclose(ev(c, v), ev(ref, v)) for v in RND)]
    eqv = [c for c in cands if c not in set(noneq)]
    if hasattr(BA, 'oracle'):
        acc = lambda c: BA.oracle(case, 'text', c, backend='runtime')['verdict'] == 'correct'
    else:  # Phase 2.1 oracle: one fixed input set, compare against EXPECTED (same numbers verify() uses, minus cc)
        acc = lambda c: bool(np.allclose(ev(c, BA.VALUES), BA.EXPECTED[case], rtol=1e-12, atol=1e-12))
    fa = [c for c in noneq if acc(c)]; fr = [c for c in eqv if not acc(c)]
    out('M2', f'{case}: candidates={len(cands)} false_accepts={len(fa)} {fa[:4]} true_equivalents={len(eqv)} rejected_equivalents={len(fr)} {fr[:4]}')

# M3: tokens field when no tokenizer
r = subprocess.run([sys.executable, '-c', 'import json,benchmark_v07 as B; import inspect; kw={"cases":["linear"]} if "cases" in inspect.signature(B.run).parameters else {}; r=B.run(3,2,"o200k_base",**kw); c=r["cases"]["linear"]["text"]; '
                    'print(json.dumps({k:c.get(k,"<absent>") for k in ("tokens","tokens_status","tokens_unavailable_reason")}), json.dumps({k:r.get(k) for k in ("tokenizer_error","tokenizer_status")}))'],
                   cwd=D, capture_output=True, text=True)
out('M3', (r.stdout.strip() or r.stderr.strip().splitlines()[-1]).replace('\n', ' '))

# M4: what does the end-to-end report contain (2 native iterations, linear only, descriptive smoke run, NOT a benchmark)
r = subprocess.run([sys.executable, '-c', 'import json,benchmark_v07 as B; import inspect; kw={"cases":["linear"]} if "cases" in inspect.signature(B.run).parameters else {}; '
                    'r=B.run(5,3,"o200k_base",**kw); c=r["cases"]["linear"]["text"]; print(sorted(c)); print(sorted(c.get("cc_O2_only",{}))); print(json.dumps(r.get("noise")))'],
                   cwd=D, capture_output=True, text=True)
out('M4', (r.stdout.strip() or r.stderr.strip().splitlines()[-1]).replace('\n', ' || '))

# M6: semantic error through JSON: code / node?
js = json.dumps({'inputs': ['x', 'w'], 'nodes': [['add', 0, 1], ['matmul', 2, 0]], 'output': 3})
try: compile_graph(js, {'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))})
except AxiomError as e: out('M6', f'{type(e).__name__}: {e} | code={getattr(e, "code", None)} node={getattr(e, "node", None)} value={getattr(e, "value", None)}')
try: compile_compact('A01 M20', {'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))})
except AxiomError as e: out('M6', f'compact {type(e).__name__}: {e} | code={getattr(e, "code", None)} node={getattr(e, "node", None)} value={getattr(e, "value", None)}')
try: Compiler(S2).compile('x @ $')
except AxiomError as e: out('M6', f'text {e} | code={getattr(e, "code", None)} offset={getattr(e, "offset", None)}')

# R4: dump() on a 512-deep symbolic chain
names = [f'x{i}' for i in range(512)]; sp = {n: TensorSpec((Dim(n),)) for n in names}
p = Compiler(sp).compile('+'.join(names))
try: t = time.perf_counter(); s = p.dump(); out('R4', f'dump ok chars={len(s)} {time.perf_counter() - t:.3f}s')
except RecursionError: out('R4', 'dump RecursionError')
names = [f'x{i}' for i in range(3)]; sp = {n: TensorSpec((Dim(n),)) for n in names}
out('R4', f'shallow dump: {Compiler(sp).compile("x0+x1+x2").dump()!r}')

# L1: generated C under -Wall -Wextra -Werror for zero-size dims
cc = shutil.which('cc')
for name, src, spec in [('zero_k', 'x @ w', {'x': TensorSpec((2, 0)), 'w': TensorSpec((0, 3))}),
                        ('zero_n', 'x @ w', {'x': TensorSpec((0, 2)), 'w': TensorSpec((2, 3))}),
                        ('zero_add', 'x + w', {'x': TensorSpec((0, 2)), 'w': TensorSpec((0, 2))})]:
    p = Compiler(spec).compile(src); d = pathlib.Path(tempfile.mkdtemp()); (d / 'p.c').write_text(emit_executable(p))
    b = subprocess.run([cc, '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', str(d / 'p.c'), '-o', str(d / 'p')], capture_output=True, text=True)
    msg = 'build ok' if b.returncode == 0 else 'build FAIL ' + ';'.join(sorted(set(re.findall(r'\[-W[^\]]+\]', b.stderr))))
    if b.returncode == 0:
        data = b''.join(np.zeros(spec[n].shape).tobytes() for n in p.input_order)
        rr = subprocess.run([str(d / 'p')], input=data, capture_output=True); res = np.frombuffer(rr.stdout)
        msg += f' rc={rr.returncode} out_len={len(res)} out_all_zero={bool(np.all(res == 0))}'
    out('L1', f'{name}: {msg}')

# L2: size-limit units
big = '{"inputs":["x","w","b"],"nodes":[],"output":0,"pad":"' + 'é' * 600000 + '"}'
for label, src in [('structured str 600k chars / 1.2MB UTF-8', big), ('structured bytes 1.2MB', big.encode())]:
    try: compile_graph(src, S2); res = 'accepted'
    except StructuredError as e: res = e.code
    out('L2', f'{label}: {res}')
try: load_compact('M01' + ' ' * 999_998, S2); res = 'accepted'
except StructuredError as e: res = e.code
out('L2', f'compact 1,000,001 bytes: {res}')

# L3: compact O0 (zero operations, explicit output selects an input)
try: p = compile_compact('O0', S2); out('L3', f'O0 accepted: {p.dump()!r}')
except StructuredError as e: out('L3', f'O0 rejected {e.code}')
txt = open(os.path.join(D, 'COMPACT_ENCODING.md')).read()
out('L3', 'doc mentions O0/zero-operation output: ' + str(bool(re.search(r'O0|zero operations', txt))))

# L4: text parser scaling (descriptive)
from axiom import parse
for n in (20000, 40000, 80000, 160000):
    src = ' + '.join(['x'] * (n // 4)) + ' ' * 8
    t = time.perf_counter(); parse(src); dt = time.perf_counter() - t
    out('L4', f'parse {len(src)} chars: {dt * 1000:.1f} ms')

# L6: version labels
import axiom
labels = {'axiom.__version__': getattr(axiom, '__version__', None), 'axiom docstring': axiom.__doc__.split(':')[0]}
for fn in ('DESIGN.md', 'COMPACT_ENCODING.md', 'STRUCTURED_IR.md'):
    labels[fn] = open(os.path.join(D, fn)).readline().strip()
out('L6', json.dumps(labels, ensure_ascii=False))
