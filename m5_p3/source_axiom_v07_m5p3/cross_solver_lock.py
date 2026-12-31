"""M5-P3 cross-solver differential lock (test support only, not imported by production code).

Phillip approved M5 = P3 (2026-12-30 21:24 ET): keep BOTH pipelines (axiom.Graph with its Solver, and
compiler.Compiler with its Solver) and lock them together with a permanent differential, no merge.

For each program (same random text-program generator family as the earlier differentials) the lock checks:
  L1 compile acceptance agrees (both compile, or both raise AxiomError); differing first-error codes are allowed
     only for the DECLARED pairs in ALLOWED_COMPILE_CODE_PAIRS.
  L2 the number of computed (non-input) IR nodes agrees (both pipelines do structural CSE).
  L3 EXHAUSTIVE runtime check over a small binding domain: every assignment of the dimension variables used by
     the program (values 0..3 when <=3 variables, 1..3 when 4) is run through BOTH runtimes with zero arrays:
       - acceptance agrees (both run, or both raise AxiomError);
       - when both run: identical output shape;
       - when both reject with different codes: only DECLARED pairs in ALLOWED_RUN_CODE_PAIRS.
     This is how guards are compared: semantically (same accepted bindings), not as syntactic lists, because the
     Graph solver deliberately infers less at compile time (see AXIOM_M5_P3.md, class S1).
  L4 for up to 2 accepted bindings per program: random float64 inputs, outputs must be bit-identical
     (np.array_equal, NaN-equal).
Any non-AxiomError exception counts as 'crash'. All mismatch counters must be 0.
"""
import itertools, json, random, sys
import numpy as np

# Declared, explained differences (FACT, found on exploration seeds 7 and 20261230, see AXIOM_M5_P3.md):
# D1 (runtime): both reject the same binding, but Compiler substitutes statically learned equalities into INPUT
#    shapes, so its input/binding check fires first, while Graph keeps the declared input shape and fails later
#    on the equality/broadcast guard.
ALLOWED_RUN_CODE_PAIRS = frozenset({
    ('EQUALITY_GUARD_FAILED', 'INPUT_MISMATCH'), ('EQUALITY_GUARD_FAILED', 'DIMENSION_BINDING'),
    ('BROADCAST_GUARD_FAILED', 'INPUT_MISMATCH'), ('BROADCAST_GUARD_FAILED', 'DIMENSION_BINDING'),
})
# D2 (compile): both reject the program, but the Compiler resolves broadcast operands eagerly, so it can meet a
#    static broadcast contradiction before Graph meets a rank / equality error (first-error order differs).
ALLOWED_COMPILE_CODE_PAIRS = frozenset({
    ('MATMUL_RANK', 'INCOMPATIBLE_BROADCAST'), ('SHAPE_CONTRADICTION', 'INCOMPATIBLE_BROADCAST'),
})
# D3 (compile vs runtime): the Graph solver does not re-resolve equalities that involve broadcast terms, so a
#    static contradiction that the Compiler proves at compile time (e.g. broadcast(broadcast(3,A),3) == 1 with A
#    known to be 3) is left in Graph as a runtime equality constraint. Allowed ONLY when Graph's runtime then rejects
#    every binding of the exhaustive domain (checked per program). The reverse (Compiler accepts, Graph rejects) is
#    never allowed.
DEFERRED_STATIC_CODES = frozenset({'SHAPE_CONTRADICTION', 'INCOMPATIBLE_BROADCAST'})
MISMATCH_KEYS = ('compile_accept_mismatch', 'compile_code_undeclared', 'node_count_mismatch',
                 'run_accept_mismatch', 'run_code_undeclared', 'shape_mismatch', 'value_mismatch', 'crash')
DIMS = ('A', 'B', 'C', 'D')


def _outcome(A, fn):
    try:
        return ('ok', fn())
    except A.AxiomError as e:
        return ('err', getattr(e, 'code', None), str(e))
    except Exception as e:  # anything else is a crash of one pipeline
        return ('crash', type(e).__name__, str(e))


def _domain(desc):
    used = sorted({d for v in desc.values() for d in v if isinstance(d, str)})
    return used, ((0, 1, 2, 3) if len(used) <= 3 else (1, 2, 3))


def _graph_rejects_all(A, g, node, desc):
    used, domain = _domain(desc)
    for combo in itertools.product(domain, repeat=len(used)):
        bind = dict(zip(used, combo))
        vals = {k: np.zeros(tuple(bind[d] if isinstance(d, str) else d for d in v)) for k, v in desc.items()}
        if _outcome(A, lambda: g.run(node, vals))[0] != 'err':
            return False
    return True


def gen_program(R):
    def spec_desc():
        rank = R.choice((1, 2))
        return tuple(R.choice([1, 2, 3, 'A', 'B', 'C', 'D', 'A', 'B']) for _ in range(rank))

    def expr(names, depth):
        if depth == 0 or R.random() < 0.25:
            return R.choice(names)
        return f'({expr(names, depth - 1)}{R.choice(["+", "*", "+", "@"])}{expr(names, depth - 1)})'
    names = R.sample('xyzuv', R.randint(1, 5))
    desc = {n: spec_desc() for n in names}
    return desc, expr(names, R.randint(1, 4))


def check_program(A, C, desc, src, rng, stats, examples, max_examples=40):
    def specs():
        return {k: A.TensorSpec(tuple(A.Dim(d) if isinstance(d, str) else d for d in v)) for k, v in desc.items()}

    def note(kind, **kw):
        stats[kind] += 1
        if len(examples) < max_examples:
            examples.append(dict(kind=kind, src=src, desc={k: list(v) for k, v in desc.items()}, **kw))
    stats['programs'] += 1
    g = A.Graph(specs())
    go = _outcome(A, lambda: g.compile(src))
    co = _outcome(A, lambda: C.Compiler(specs()).compile(src))
    if 'crash' in (go[0], co[0]):
        note('crash', where='compile', graph=str(go[1:]), compiler=str(co[1:])); return
    if go[0] == 'ok' and co[0] == 'err' and co[1] in DEFERRED_STATIC_CODES:
        # D3: allowed only if Graph's runtime rejects EVERY binding of the exhaustive domain (the program is
        # unsatisfiable in both pipelines; Graph just finds it later). Any accepted binding is a mismatch.
        if _graph_rejects_all(A, g, go[1], desc):
            stats['compile_deferred_declared_D3'] += 1; return
        note('compile_accept_mismatch', graph='ok but accepts some binding', compiler=str(co[1:])[:160]); return
    if go[0] != co[0]:
        note('compile_accept_mismatch', graph=str(go[1:])[:160] if go[0] == 'err' else 'ok',
             compiler=str(co[1:])[:160] if co[0] == 'err' else 'ok'); return
    if go[0] == 'err':
        stats['compile_err_both'] += 1
        if go[1] != co[1]:
            if (go[1], co[1]) in ALLOWED_COMPILE_CODE_PAIRS:
                stats['compile_code_declared_D2'] += 1
            else:
                note('compile_code_undeclared', graph=go[1], compiler=co[1])
        return
    stats['compiled_both'] += 1
    node, prog = go[1], co[1]
    gn = sum(1 for n in g.plans[node].nodes if n.op != 'input')
    cn = sum(1 for i in prog.code if i.op != 'input')
    if gn != cn:
        note('node_count_mismatch', graph=gn, compiler=cn)
    used, domain = _domain(desc)
    accepted = []
    for combo in itertools.product(domain, repeat=len(used)):
        bind = dict(zip(used, combo))
        vals = {k: np.zeros(tuple(bind[d] if isinstance(d, str) else d for d in v)) for k, v in desc.items()}
        gr = _outcome(A, lambda: g.run(node, vals))
        cr = _outcome(A, lambda: C.Runtime().run(prog, vals))
        stats['runs'] += 1
        if 'crash' in (gr[0], cr[0]):
            note('crash', where='run', bind=bind, graph=str(gr[1:])[:160], compiler=str(cr[1:])[:160]); continue
        if gr[0] != cr[0]:
            note('run_accept_mismatch', bind=bind, graph=str(gr[1:])[:160] if gr[0] == 'err' else 'ok',
                 compiler=str(cr[1:])[:160] if cr[0] == 'err' else 'ok'); continue
        if gr[0] == 'ok':
            stats['runs_ok_both'] += 1
            if gr[1].shape != cr[1].shape:
                note('shape_mismatch', bind=bind, graph=list(gr[1].shape), compiler=list(cr[1].shape))
            else:
                accepted.append(bind)
        else:
            stats['runs_err_both'] += 1
            if gr[1] != cr[1]:
                if (gr[1], cr[1]) in ALLOWED_RUN_CODE_PAIRS:
                    stats['run_code_declared_D1'] += 1
                else:
                    note('run_code_undeclared', bind=bind, graph=gr[1], compiler=cr[1])
    for bind in accepted[:1] + accepted[-1:] if len(accepted) > 1 else accepted:
        vals = {k: rng.normal(size=tuple(bind[d] if isinstance(d, str) else d for d in v)) for k, v in desc.items()}
        gr = _outcome(A, lambda: g.run(node, vals))
        cr = _outcome(A, lambda: C.Runtime().run(prog, vals))
        stats['value_runs'] += 1
        if gr[0] != 'ok' or cr[0] != 'ok' or not (gr[1].shape == cr[1].shape and np.array_equal(gr[1], cr[1], equal_nan=True)):
            note('value_mismatch', bind=bind, graph=str(gr[0]), compiler=str(cr[0]))


def run_lock(A, C, n, seed, max_examples=40):
    R = random.Random(seed)
    rng = np.random.default_rng(seed)
    stats = {k: 0 for k in MISMATCH_KEYS}
    stats.update(programs=0, compiled_both=0, compile_err_both=0, compile_code_declared_D2=0, compile_deferred_declared_D3=0, runs=0,
                 runs_ok_both=0, runs_err_both=0, run_code_declared_D1=0, value_runs=0)
    examples = []
    for _ in range(n):
        desc, src = gen_program(R)
        check_program(A, C, desc, src, rng, stats, examples, max_examples)
    stats['seed'] = seed
    stats['total_mismatches'] = sum(stats[k] for k in MISMATCH_KEYS)
    return stats, examples


if __name__ == '__main__':
    # usage: python3 cross_solver_lock.py <source_dir> [n] [seed]   -> writes cross_solver_lock.json in CWD
    src_dir = sys.argv[1]
    sys.path.insert(0, src_dir)
    import axiom as A_, compiler as C_
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 20261231
    stats, examples = run_lock(A_, C_, n, seed)
    print(json.dumps(stats, indent=1))
    json.dump({'stats': stats, 'examples': examples}, open('cross_solver_lock.json', 'w'), indent=1, default=str)
