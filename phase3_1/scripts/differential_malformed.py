"""Malformed-input differential: OLD (1B.1) vs NEW (Phase 2), JSON + compact frontends.
Random byte/char mutations and schema edits of valid small sources; compare (ok/err, type, message, code) and dump.
Pre-registered: 0 mismatches."""
import sys, json, random
MODS = ('axiom', 'compiler', 'structured', 'compact')
def load(d):
    sys.path.insert(0, d)
    for m in MODS: sys.modules.pop(m, None)
    import axiom, compiler, structured, compact
    r = (axiom, compiler, structured, compact); sys.path.pop(0)
    for m in MODS: sys.modules.pop(m, None)
    return r
# Phase 3.1: ALLCODES -> compare M6 semantic codes too when OLD has them
OLD = load(sys.argv[1]); NEW = load(sys.argv[2]); ALLCODES = 'code' in vars(OLD[0].AxiomError('probe')) or hasattr(OLD[0].AxiomError('probe'), 'code'); R = random.Random(int(sys.argv[4])); N = int(sys.argv[3])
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
def specs(M): return {'x': M[0].TensorSpec((2, 2)), 'w': M[0].TensorSpec((2, M[0].Dim('K'))), 'b': M[0].TensorSpec((1,))}
def out(fn):
    try: p = fn(); return ('ok', p.dump(), p.output, [repr(g) for g in p.guards])
    except Exception as e: return ('err', type(e).__name__, str(e), getattr(e, 'code', None) if (type(e).__name__ == 'StructuredError' or ALLCODES) else None)
ALPH = 'AMPO0123456789{}[]",: adlmutx' + "\n"
def mutate(s):
    s = list(s)
    for _ in range(R.randint(1, 3)):
        op = R.random(); i = R.randrange(len(s) + 1)
        if op < .4 and s: s[min(i, len(s) - 1)] = R.choice(ALPH)
        elif op < .7: s.insert(i, R.choice(ALPH))
        elif s: del s[min(i, len(s) - 1)]
    return ''.join(s)
st = {'cases': 0, 'mismatch': 0, 'ok_both': 0, 'err_both': 0}; ex = []
for _ in range(N):
    k = 3; nodes = [[R.choice(['add', 'mul', 'matmul']), R.randrange(k + i), R.randrange(k + i)] for i in range(R.randint(1, 6))]
    js = json.dumps({'inputs': ['x', 'w', 'b'], 'nodes': nodes, 'output': k + len(nodes) - 1})
    cp = ' '.join({'add': 'A', 'mul': 'P', 'matmul': 'M'}[o] + str(a) + str(b) for o, a, b in nodes)
    cases = [('json', mutate(js)), ('compact', mutate(cp)), ('json', js), ('compact', cp)]
    if R.random() < .3: cases.append(('json', json.dumps({'inputs': ['x', 'w'], 'nodes': nodes, 'output': 3})))
    for fe, src in cases:
        st['cases'] += 1
        f = (lambda M: M[2].compile_graph(src, specs(M))) if fe == 'json' else (lambda M: M[3].compile_compact(src, specs(M)))
        a, b = out(lambda: f(OLD)), out(lambda: f(NEW))
        if a != b: st['mismatch'] += 1; ex.append({'fe': fe, 'src': src, 'old': a, 'new': b})
        else: st['ok_both' if a[0] == 'ok' else 'err_both'] += 1
print(json.dumps(st)); json.dump({'stats': st, 'examples': ex[:20]}, open('diff_malformed.json', 'w'), indent=1, default=str)
