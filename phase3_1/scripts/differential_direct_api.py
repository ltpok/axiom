"""Phase 2.1 direct-API differential: OLD (Phase 2) vs NEW (Phase 2.1).
Usage: python3 differential_direct_api.py <old_dir> <new_dir> <n> <seed>
(a) valid random (names, nodes, output) -> Compiler.compile_nodes; (b) the same program as a nested tuple tree
    (shared tuple objects AND structurally-equal distinct objects) -> Compiler.compile_tree.
    Compared: outcome, exception type+message, dump(), guards (order), output, 3 runtime bindings vs each other + NumPy.
(c) random INVALID compile_nodes arguments -> NEW must raise exactly AxiomError (never a raw Python exception,
    never succeed); OLD outcome recorded by class (changed error types are intentional and counted, not mismatches).
Pre-registered: (a),(b) 0 mismatches; (c) NEW non-AxiomError or success = 0."""
import sys, json, random, numpy as np
MODS = ('axiom', 'compiler', 'structured', 'compact')
def load(d):
    sys.path.insert(0, d)
    for m in MODS: sys.modules.pop(m, None)
    import axiom, compiler
    r = (axiom, compiler); sys.path.pop(0)
    for m in MODS: sys.modules.pop(m, None)
    return r
(OA, OC), (NA, NC) = load(sys.argv[1]), load(sys.argv[2])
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
if 'names' not in OC.Program.dump.__code__.co_varnames: _compat(NC)
N, seed = int(sys.argv[3]), int(sys.argv[4]); rng = random.Random(seed)
SYM = ['+', '*', '@']
def specs(A, names):
    out = {}
    for nm in names:
        r = rng.choice([1, 2]); dims = tuple(rng.choice([1, 2, 3, 'A', 'B', 'C']) for _ in range(r))
        out[nm] = A.TensorSpec(tuple(A.Dim(d) if isinstance(d, str) else d for d in dims), rng.choice(['float64'] * 5 + ['float32']))
    return out
def outcome(fn):
    try: p = fn(); return ('ok', p.dump(), tuple(map(repr, p.guards)), p.output, p)
    except Exception as e: return ('err', type(e).__module__ + '.' + type(e).__name__, str(e), None, None)
st = dict(valid_programs=0, nodes_mismatch=0, tree_mismatch=0, tree_vs_nodes_mismatch=0, compiled=0, runs=0,
          run_mismatch=0, numpy_mismatch=0, invalid_cases=0, new_not_axiomerror=0, old_raw_python_error=0, old_succeeded=0)
for it in range(N):
    k = rng.randint(1, 4); names = [f'i{j}' for j in range(k)]; nn = rng.randint(1, 12)
    nodes = []
    for j in range(nn):
        hi = k + j; a = rng.randrange(hi) if rng.random() < 0.4 else max(0, hi - 1 - rng.randrange(min(hi, 3))); b = rng.randrange(hi)
        nodes.append((rng.choice(SYM), a, b))
    out = rng.randrange(k + nn) if rng.random() < 0.2 else k + nn - 1
    seed_specs = rng.random(); state = rng.getstate()
    rng.setstate(state); so = specs(OA, names); rng.setstate(state); sn = specs(NA, names)
    st['valid_programs'] += 1
    o1 = outcome(lambda: OC.Compiler(so).compile_nodes(names, nodes, out)); n1 = outcome(lambda: NC.Compiler(sn).compile_nodes(names, nodes, out))
    if o1[:4] != n1[:4]: st['nodes_mismatch'] += 1
    def tree(v, share):  # share: reuse built objects; else rebuild (structurally equal distinct objects)
        memo = {}
        def go(v):
            if share and v in memo: return memo[v]
            t = ('name', names[v]) if v < k else (nodes[v - k][0], go(nodes[v - k][1]), go(nodes[v - k][2]))
            memo[v] = t; return t
        return go(v)
    share = rng.random() < 0.5
    try: t = tree(out, share)
    except RecursionError: continue
    o2 = outcome(lambda: OC.Compiler(so).compile_tree(t)); n2 = outcome(lambda: NC.Compiler(sn).compile_tree(t))
    if o2[:4] != n2[:4]: st['tree_mismatch'] += 1
    if n1[:4] != n2[:4]: st['tree_vs_nodes_mismatch'] += 1
    if n1[0] == 'ok':
        st['compiled'] += 1; po, pn = o1[4], n1[4]
        for _ in range(3):
            bind = {d: rng.choice([1, 2, 3]) for d in 'ABC'}
            def vals(A, S):
                return {nm: np.asarray(rng.random() + np.arange(int(np.prod([bind[d.name] if isinstance(d, A.Dim) else d for d in S[nm].shape]))).reshape(
                    [bind[d.name] if isinstance(d, A.Dim) else d for d in S[nm].shape]), dtype=S[nm].dtype) for nm in names}
            st_ = rng.getstate(); vo = vals(OA, so); rng.setstate(st_); vn = vals(NA, sn)
            st['runs'] += 1
            def run(R, p, v):
                try: return ('ok', R.Runtime().run(p, v))
                except Exception as e: return ('err', type(e).__name__ + str(e))
            ro, rn = run(OC, po, vo), run(NC, pn, vn)
            if ro[0] != rn[0] or (ro[0] == 'ok' and not np.array_equal(ro[1], rn[1])) or (ro[0] == 'err' and ro[1] != rn[1]): st['run_mismatch'] += 1
            if rn[0] == 'ok':
                em = {}
                def ev(v):  # reachable values only
                    if v in em: return em[v]
                    r = vn[names[v]] if v < k else {'+': np.add, '*': np.multiply, '@': np.matmul}[nodes[v - k][0]](ev(nodes[v - k][1]), ev(nodes[v - k][2]))
                    em[v] = r; return r
                if not np.array_equal(ev(out), rn[1]): st['numpy_mismatch'] += 1
    # (c) invalid arguments
    bad = rng.choice(['out_neg', 'out_big', 'out_bool', 'fwd', 'self', 'neg_ref', 'bool_ref', 'op', 'arity', 'name_type', 'dup', 'nodes_type'])
    bn, bnodes, bout = list(names), [list(x) for x in nodes], out
    if bad == 'out_neg': bout = -rng.randint(1, 5)
    elif bad == 'out_big': bout = k + nn + rng.randint(0, 5)
    elif bad == 'out_bool': bout = True
    elif bad in ('fwd', 'self', 'neg_ref', 'bool_ref'):
        j = rng.randrange(nn); bnodes[j][rng.choice([1, 2])] = {'fwd': k + j + rng.randint(1, 4), 'self': k + j, 'neg_ref': -1, 'bool_ref': True}[bad]
    elif bad == 'op': bnodes[rng.randrange(nn)][0] = rng.choice(['add', '-', '', None])
    elif bad == 'arity': j = rng.randrange(nn); bnodes[j] = bnodes[j][:2] if rng.random() < 0.5 else bnodes[j] + [0]
    elif bad == 'name_type': bn[0] = rng.choice([0, None, b'i0'])
    elif bad == 'dup': bn = bn + [bn[0]]; bnodes = [[o, a, b] for o, a, b in bnodes]
    elif bad == 'nodes_type': bnodes = 'garbage'
    if bad == 'dup':  # shift node refs so the extra name does not change node semantics validity
        bnodes = [[o, a + (a >= k), b + (b >= k)] for o, a, b in bnodes]; bout = bout + (bout >= k)
    st['invalid_cases'] += 1
    no = outcome(lambda: NC.Compiler(sn).compile_nodes(bn, bnodes, bout))
    if not (no[0] == 'err' and no[1] == 'axiom.AxiomError'): st['new_not_axiomerror'] += 1; print('NEW not AxiomError', bad, no[:3])
    oo = outcome(lambda: OC.Compiler(so).compile_nodes(bn, bnodes, bout))
    if oo[0] == 'ok': st['old_succeeded'] += 1
    elif oo[1] not in ('axiom.AxiomError', 'structured.StructuredError'): st['old_raw_python_error'] += 1
print(json.dumps(st, indent=1)); json.dump({'seed': seed, 'stats': st}, open(f'diff_direct_api_seed{seed}.json', 'w'))
