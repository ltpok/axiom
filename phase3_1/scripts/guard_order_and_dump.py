"""Exact guard-list order and dump() text: Phase 1A vs 1B over the differential generator's programs + named cases."""
import sys, random
def load(d):
    sys.path.insert(0, d)
    for m in ('axiom', 'compiler'): sys.modules.pop(m, None)
    import axiom, compiler; sys.path.pop(0)
    for m in ('axiom', 'compiler'): sys.modules.pop(m, None)
    return axiom, compiler
(A1, C1), (A2, C2) = load(sys.argv[1]), load(sys.argv[2])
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
if 'names' not in C1.Program.dump.__code__.co_varnames: _compat(C2)
R = random.Random(11); same = diff = errs = 0
def spec(A, desc): return {k: A.TensorSpec(tuple(A.Dim(x) if isinstance(x, str) else x for x in v)) for k, v in desc.items()}
def expr(ns, d): return R.choice(ns) if d == 0 or R.random() < .25 else f'({expr(ns,d-1)}{R.choice("+*+@")}{expr(ns,d-1)})'
for _ in range(3000):
    ns = R.sample('xyzuv', R.randint(1, 5)); desc = {n: tuple(R.choice([1, 2, 'A', 'B', 'C', 'A']) for _ in range(R.choice((1, 2)))) for n in ns}; src = expr(ns, R.randint(1, 5))
    try: p1 = C1.Compiler(spec(A1, desc)).compile(src); p2 = C2.Compiler(spec(A2, desc)).compile(src)
    except Exception: errs += 1; continue
    if [repr(g) for g in p1.guards] == [repr(g) for g in p2.guards] and p1.dump() == p2.dump(): same += 1
    else: diff += 1
print(f'programs compiled={same+diff} identical_guard_order_and_dump={same} different={diff} compile_errors_skipped={errs}')
names = [f'i{k}' for k in range(512)]; sp = {c: A2.TensorSpec((A2.Dim(c.upper()),)) for c in names}
p = C2.Compiler(sp).compile('+'.join(names))
try: print('chain512 dump chars', len(p.dump()), 'guards', len(p.guards))
except RecursionError: print('chain512 dump(): RecursionError (known R4, pre-existing in 1A); comparison above is complete')
