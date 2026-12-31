"""Audit 0006 F1 differential: direct compile_tree on random trees mixing valid nodes, unknown names, shape errors and
malformed nodes. Compares the error message (or success + dump(names=False)) of Phase 2 (reference for first-error
order), Phase 2.1 and Phase 3. Usage: python3 f1_tree_first_error.py <phase2_dir> <phase2_1_dir> <phase3_dir> N seed"""
import sys, importlib, random, json
def load(d):
    for m in ('axiom', 'compiler'): sys.modules.pop(m, None)
    sys.path.insert(0, d); A = importlib.import_module('axiom'); C = importlib.import_module('compiler'); sys.path.pop(0)
    return A, C
P = [load(d) for d in sys.argv[1:4]]; N = int(sys.argv[4]); R = random.Random(int(sys.argv[5]))
BAD = [lambda: ('-', ('name', 'x'), ('name', 'y')), lambda: ['list'], lambda: 7, lambda: (), lambda: ('name',), lambda: ('name', 3),
       lambda: ('+', ('name', 'x')), lambda: None]
def gen(d):
    r = R.random()
    if d == 0 or r < 0.3:
        if R.random() < 0.12: return R.choice(BAD)()
        return ('name', R.choice(['x', 'w', 'b', 'v', 'missing']))
    if R.random() < 0.08: return R.choice(BAD)()
    return (R.choice('+*@'), gen(d - 1), gen(d - 1))
def outcome(A, C, t):
    specs = {'x': A.TensorSpec((2, 3)), 'w': A.TensorSpec((3, 2)), 'b': A.TensorSpec((2, 2)), 'v': A.TensorSpec((3,))}
    try: return ('ok', C.Compiler(specs).compile_tree(t).dump(**({'names': False} if 'names' in C.Program.dump.__code__.co_varnames else {})))
    except A.AxiomError as e: return ('err', str(e))
    except Exception as e: return ('raw', type(e).__name__)
st = {'mismatch_declared_nonstr_name': 0, 'mismatch_other': 0, 'cases': 0, 'phase3_vs_phase2_mismatch': 0, 'phase2_1_vs_phase2_mismatch': 0, 'phase2_raw_errors': 0, 'with_malformed': 0}
ex = []
for _ in range(N):
    t = gen(R.randint(1, 5)); o2, o21, o3 = (outcome(A, C, t) for A, C in P); st['cases'] += 1
    st['with_malformed'] += 'Invalid expression tree node' in (o3[1] if o3[0] == 'err' else '') or 'Invalid' in repr(o21)
    if o2[0] == 'raw': st['phase2_raw_errors'] += 1; continue  # Phase 2 leaked raw errors on some malformed trees (fixed in 2.1)
    if o3 != o2:
        st['phase3_vs_phase2_mismatch'] += 1
        # Declared intentional (kept from 2.1): ('name', <non-str>) is INVALID_TREE; Phase 2 said 'Unknown input: 3'.
        if o2 == ('err', 'Unknown input: 3') and o3 == ('err', 'Invalid expression tree node'): st['mismatch_declared_nonstr_name'] += 1
        else: st['mismatch_other'] += 1; ex.append((repr(t), o2, o3))
    if o21 != o2: st['phase2_1_vs_phase2_mismatch'] += 1
print(json.dumps(st)); print(json.dumps(ex[:5]))
json.dump({'stats': st, 'examples': ex[:20]}, open('f1_tree_first_error.json', 'w'), indent=1)
