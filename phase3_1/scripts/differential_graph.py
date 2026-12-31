"""Phase 2 differential for graph frontends: OLD (1B.1) vs NEW (Phase 2) vs NumPy.
Usage: python3 differential_graph.py <old_dir> <new_dir> <n_programs> <seed>
Random DAGs with sharing (operands drawn from all earlier values, biased to recent ones -> heavy reuse),
symbolic and static dims incl. 1, contradictions, dtype mixes, unreachable nodes, explicit/implicit output.
Each program compiled through JSON and compact. OLD is only run when the expanded tree of the output has
<= 20000 nodes (OLD is exponential); larger programs are compared NEW-vs-NumPy only and counted separately.
Compared: outcome, exception type, message, StructuredError.code; dump(); input shapes; output; guard list
(order included); 4 runtime bindings: OLD vs NEW outcome/values, NEW vs NumPy.
Pre-registered: 0 mismatches of every kind."""
import sys, json, random, numpy as np
MODS = ('axiom', 'compiler', 'structured', 'compact')
def load(d):
    sys.path.insert(0, d)
    for m in MODS: sys.modules.pop(m, None)
    import axiom, compiler, structured, compact
    r = (axiom, compiler, structured, compact); sys.path.pop(0)
    for m in MODS: sys.modules.pop(m, None)
    return r
OLD = load(sys.argv[1]); NEW = load(sys.argv[2])
# Phase 3 compat (declared in AXIOM_PHASE3.md): M1 adds input names to dump(); NEW is compared with names hidden and
# the named text is checked to differ only on input lines. M6 adds .code to semantic AxiomErrors: only StructuredError
# codes (which existed before) are compared.
def _compat(C):
    import re as _re
    o = C.Program.dump
    if 'names' not in o.__code__.co_varnames: return
    def d(self, o=o):
        a, b = o(self, names=False), o(self)
        if _re.sub(r"= input (?:'[^'\n]*'|\"[^\"\n]*\") :", '= input () :', b) != a: raise AssertionError('named dump differs beyond input names')
        return a
    C.Program.dump = d
# Phase 3.1: compare the full NAMED dump when OLD also supports names (Phase 3 -> 3.1); hide names only vs pre-M1 OLD.
if 'names' not in OLD[1].Program.dump.__code__.co_varnames: _compat(NEW[1])
N = int(sys.argv[3]); seed = int(sys.argv[4]); R = random.Random(seed); rng = np.random.default_rng(seed)
DIMS = ['A', 'B', 'C']; OPN = ['add', 'mul', 'matmul']; CODE = {'add': 'A', 'mul': 'P', 'matmul': 'M'}
def ref(i): return str(i) if i < 10 else '{%d}' % i
def gen():
    k = R.randint(1, 4); names = R.sample('xyzuv', k)
    desc = {n: (tuple(R.choice([1, 2, 3, 'A', 'B', 'C', 'A']) for _ in range(R.choice((1, 2, 2)))), 'float32' if R.random() < .05 else 'float64') for n in names}
    nn = R.randint(1, 40); nodes = []
    for i in range(nn):
        c = k + i
        pick = lambda: R.randrange(c) if R.random() < .4 else max(0, c - 1 - int(R.expovariate(.7)))
        nodes.append([R.choice(['add', 'add', 'mul', 'matmul']), pick(), pick()])
    out = k + nn - 1 if R.random() < .85 else R.randrange(k + nn)
    return names, desc, nodes, out
def expanded(k, nodes, out):
    memo = {}
    def s(v):
        if v < k: return 1
        if v in memo: return memo[v]
        _, a, b = nodes[v - k]; memo[v] = 1 + s(a) + s(b); return memo[v]
    return s(out)
def specs(A, desc): return {n: A.TensorSpec(tuple(A.Dim(d) if isinstance(d, str) else d for d in sh), dt) for n, (sh, dt) in desc.items()}
def outcome(fn):
    try: return ('ok', fn())
    except Exception as e: return ('err', type(e).__name__, str(e), getattr(e, 'code', None) if type(e).__name__ == 'StructuredError' else None)
def sig(p): return (p.dump(), p.output, [repr(i.shape) for i in p.code], [i.name for i in p.code], [repr(g) for g in p.guards])
def npeval(k, names, nodes, out, vals):
    memo = {}
    def e(v):
        if v < k: return vals[names[v]]
        if v in memo: return memo[v]
        op, a, b = nodes[v - k]; x, y = e(a), e(b)
        memo[v] = {'add': np.add, 'mul': np.multiply, 'matmul': np.matmul}[op](x, y); return memo[v]
    return e(out)
st = dict(programs=0, frontend_cases=0, old_compared=0, new_only_large=0, max_expanded_compared=0, max_expanded_seen=0,
          compiled=0, compile_err=0, outcome_mismatch=0, ir_or_guard_mismatch=0, json_vs_compact_mismatch=0,
          runs=0, run_mismatch_old_new=0, new_vs_numpy_value_mismatch=0, new_err_numpy_ok=0, new_ok_numpy_err=0)
ex = []
for _ in range(N):
    names, desc, nodes, out = gen(); k = len(names); st['programs'] += 1
    size = expanded(k, nodes, out); st['max_expanded_seen'] = max(st['max_expanded_seen'], size)
    js = json.dumps({'inputs': names, 'nodes': nodes, 'output': out})
    cp = ' '.join(CODE[o] + ref(a) + ref(b) for o, a, b in nodes) + ('' if out == k + len(nodes) - 1 else ' O' + ref(out))
    news = {}
    for fe, src in (('json', js), ('compact', cp)):
        st['frontend_cases'] += 1
        f = (lambda M: M[2].compile_graph(src, specs(M[0], desc))) if fe == 'json' else (lambda M: M[3].compile_compact(src, specs(M[0], desc)))
        n = outcome(lambda: f(NEW)); news[fe] = n
        if size <= 20000:
            st['old_compared'] += 1; st['max_expanded_compared'] = max(st['max_expanded_compared'], size)
            o = outcome(lambda: f(OLD))
            if o[0] != n[0] or (o[0] == 'err' and o[1:] != n[1:]):
                st['outcome_mismatch'] += 1; ex.append({'fe': fe, 'src': src, 'desc': desc, 'old': o[1:] if o[0]=='err' else 'ok', 'new': n[1:] if n[0]=='err' else 'ok'}); continue
            if o[0] == 'ok' and sig(o[1]) != sig(n[1]): st['ir_or_guard_mismatch'] += 1; ex.append({'fe': fe, 'src': src, 'kind': 'sig'})
        else: st['new_only_large'] += 1; o = None
        if n[0] == 'err': st['compile_err'] += 1; continue
        st['compiled'] += 1; p = n[1]
        for _ in range(4):
            bind = {d: R.choice((0, 1, 1, 2, 3)) for d in DIMS}
            vals = {nm: rng.normal(size=tuple(bind[d] if isinstance(d, str) else d for d in sh)).astype(dt) for nm, (sh, dt) in desc.items()}
            used = {i.name for i in p.code if i.op == 'input'}; v2 = {a: b for a, b in vals.items() if a in used}
            rn = outcome(lambda: NEW[1].Runtime().run(p, v2)); st['runs'] += 1
            if o is not None and o[0] == 'ok':
                ro = outcome(lambda: OLD[1].Runtime().run(o[1], v2))
                same = ro[0] == rn[0] and (ro[0] == 'err' and ro[1:] == rn[1:] or ro[0] == 'ok' and ro[1].shape == rn[1].shape and np.array_equal(ro[1], rn[1], equal_nan=True))
                if not same: st['run_mismatch_old_new'] += 1; ex.append({'fe': fe, 'src': src, 'kind': 'run', 'bind': bind})
            with np.errstate(all='ignore'): npo = outcome(lambda: npeval(k, names, nodes, out, vals))
            if rn[0] == 'ok' and npo[0] == 'ok' and not (rn[1].shape == npo[1].shape and np.allclose(rn[1], npo[1], equal_nan=True)): st['new_vs_numpy_value_mismatch'] += 1; ex.append({'fe': fe, 'src': src, 'kind': 'value'})
            if rn[0] == 'err' and npo[0] == 'ok': st['new_err_numpy_ok'] += 1; ex.append({'fe': fe, 'src': src, 'desc': desc, 'bind': bind, 'kind': 'new_err_numpy_ok', 'new': rn[1:]})
            if rn[0] == 'ok' and npo[0] == 'err': st['new_ok_numpy_err'] += 1; ex.append({'fe': fe, 'src': src, 'kind': 'new_ok_numpy_err'})
    a, b = news['json'], news['compact']
    if a[0] != b[0] or (a[0] == 'ok' and sig(a[1]) != sig(b[1])) or (a[0] == 'err' and a[1:3] != b[1:3]): st['json_vs_compact_mismatch'] += 1; ex.append({'kind': 'json_vs_compact', 'js': js, 'cp': cp, 'a': str(a[1:])[:150], 'b': str(b[1:])[:150]})
st['seed'] = seed; print(json.dumps(st, indent=1)); json.dump({'stats': st, 'examples': ex[:40]}, open(f'diff_graph_seed{seed}.json', 'w'), indent=1, default=str)
