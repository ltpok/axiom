"""Phase 1A differential: unmodified v07 compiler (OLD) vs Phase 1A compiler (NEW) vs NumPy.
Usage: python3 differential_old_vs_new.py <old_dir> <new_dir> [n_programs] [seed]
Per random program: compare compile outcome, IR (resolved shapes), SET of guards, and for several random runtime
bindings compare OLD Runtime, NEW Runtime, NumPy (error <-> NumPy ValueError or IR-level rejection).
Pre-registered expectation: 0 mismatches OLD vs NEW on everything except guard multiplicity; 0 NEW vs NumPy value mismatches."""
import sys, json, random, importlib.util, numpy as np
def load(d, tag):
    sys.path.insert(0, d)
    for m in ('axiom', 'compiler'): sys.modules.pop(m, None)
    import axiom, compiler
    mods = (axiom, compiler); sys.path.pop(0)
    for m in ('axiom', 'compiler'): sys.modules.pop(m, None)
    return mods
oldA, oldC = load(sys.argv[1], 'old'); newA, newC = load(sys.argv[2], 'new')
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
if 'names' not in oldC.Program.dump.__code__.co_varnames: _compat(newC)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 2000; seed = int(sys.argv[4]) if len(sys.argv) > 4 else 20261230
R = random.Random(seed); rng = np.random.default_rng(seed)
DIMS = ['A', 'B', 'C', 'D']
def spec_desc():
    rank = R.choice((1, 2)); return tuple(R.choice([1, 2, 3, 'A', 'B', 'C', 'D', 'A', 'B']) for _ in range(rank))
def expr(names, depth):
    if depth == 0 or R.random() < 0.25: return R.choice(names)
    op = R.choice(['+', '*', '+', '@']); return f'({expr(names, depth-1)}{op}{expr(names, depth-1)})'
def mk_specs(A, desc): return {k: A.TensorSpec(tuple(A.Dim(d) if isinstance(d, str) else d for d in v)) for k, v in desc.items()}
def outcome(fn):
    try: return ('ok', fn())
    except Exception as e: return ('err', type(e).__name__, str(e))
stats = {'programs': N, 'compiled_both': 0, 'compile_err_both': 0, 'compile_outcome_mismatch': 0, 'ir_mismatch': 0,
         'guard_set_mismatch': 0, 'old_dup_guards_programs': 0, 'new_dup_guards_programs': 0, 'runs': 0,
         'run_outcome_mismatch_old_new': 0, 'new_vs_numpy_value_mismatch': 0, 'new_err_numpy_ok': 0, 'new_ok_numpy_err': 0,
         'max_old_guards': 0, 'runs_ok_new': 0, 'runs_err_new': 0, 'max_new_guards': 0}
examples = []
for i in range(N):
    names = R.sample('xyzuv', R.randint(1, 5)); desc = {n: spec_desc() for n in names}; src = expr(names, R.randint(1, 4))
    o = outcome(lambda: oldC.Compiler(mk_specs(oldA, desc)).compile(src)); n = outcome(lambda: newC.Compiler(mk_specs(newA, desc)).compile(src))
    if o[0] != n[0] or (o[0] == 'err' and o[1:] != n[1:]):
        stats['compile_outcome_mismatch'] += 1; examples.append({'src': src, 'desc': desc, 'old': o[1:], 'new': n[1:]}); continue
    if o[0] == 'err': stats['compile_err_both'] += 1; continue
    stats['compiled_both'] += 1; po, pn = o[1], n[1]
    if po.dump() != pn.dump() or [repr(x.shape) for x in po.code] != [repr(x.shape) for x in pn.code] or po.output != pn.output:
        stats['ir_mismatch'] += 1; examples.append({'src': src, 'desc': desc, 'kind': 'ir'})
    so = {repr(g) for g in po.guards}; sn = {repr(g) for g in pn.guards}
    if so != sn: stats['guard_set_mismatch'] += 1; examples.append({'src': src, 'desc': desc, 'kind': 'guards', 'old_only': sorted(so - sn)[:3], 'new_only': sorted(sn - so)[:3]})
    stats['old_dup_guards_programs'] += len(po.guards) != len(so); stats['new_dup_guards_programs'] += len(pn.guards) != len(sn)
    stats['max_old_guards'] = max(stats['max_old_guards'], len(po.guards)); stats['max_new_guards'] = max(stats['max_new_guards'], len(pn.guards))
    for _ in range(4):
        bind = {d: R.choice((0, 1, 1, 2, 3)) for d in DIMS}
        vals = {k: rng.normal(size=tuple(bind[d] if isinstance(d, str) else d for d in v)) for k, v in desc.items()}
        used = {x.name for x in pn.code if x.op == 'input'}; vals = {k: v for k, v in vals.items() if k in used}
        ro = outcome(lambda: oldC.Runtime().run(po, vals)); rn = outcome(lambda: newC.Runtime().run(pn, vals))
        npo = outcome(lambda: eval(src, {}, vals)); stats['runs'] += 1; stats['runs_ok_new' if rn[0]=='ok' else 'runs_err_new'] += 1
        same = ro[0] == rn[0] and (ro[0] == 'err' and ro[1:] == rn[1:] or ro[0] == 'ok' and ro[1].shape == rn[1].shape and np.array_equal(ro[1], rn[1], equal_nan=True))
        if not same: stats['run_outcome_mismatch_old_new'] += 1; examples.append({'src': src, 'desc': desc, 'bind': bind, 'kind': 'run', 'old': str(ro)[:200], 'new': str(rn)[:200]})
        if rn[0] == 'ok' and npo[0] == 'ok' and not (rn[1].shape == npo[1].shape and np.allclose(rn[1], npo[1], equal_nan=True)): stats['new_vs_numpy_value_mismatch'] += 1
        if rn[0] == 'err' and npo[0] == 'ok': stats['new_err_numpy_ok'] += 1; examples.append({'src': src, 'desc': desc, 'bind': bind, 'kind': 'new_err_numpy_ok', 'new': rn[1:]})
        if rn[0] == 'ok' and npo[0] == 'err': stats['new_ok_numpy_err'] += 1; examples.append({'src': src, 'desc': desc, 'bind': bind, 'kind': 'new_ok_numpy_err'})
stats['seed'] = seed; print(json.dumps(stats, indent=1)); json.dump({'stats': stats, 'examples': examples[:40]}, open('differential_result.json', 'w'), indent=1, default=str)
