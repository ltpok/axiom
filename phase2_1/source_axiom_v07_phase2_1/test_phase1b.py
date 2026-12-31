"""Phase 1B regression tests for R1 (quadratic resolve on tree-shaped Broadcast terms).
Pre-registered: the complexity tests FAIL on Phase 1A source and PASS here; semantic/invalidation tests pass on both
(on 1A they pass trivially because 1A has no memo). Complexity is measured by counting Solver.resolve calls,
not wall time, so the tests are deterministic."""
import unittest
import numpy as np
from axiom import Dim, TensorSpec, AxiomError
import compiler
from compiler import Compiler, Runtime, Solver, Broadcast

def count_resolve(fn):
    orig = Solver.resolve; n = [0]
    def wrapped(self, d): n[0] += 1; return orig(self, d)
    Solver.resolve = wrapped
    try: fn()
    finally: Solver.resolve = orig
    return n[0]

def chain(n):
    names = [f'i{k}' for k in range(n)]
    return {c: TensorSpec((Dim(c.upper()),)) for c in names}, '+'.join(names)

def mixed(n):
    # acc = (acc + y_k) @ w_k : dim0 grows a nested Broadcast, dim1 is unified by matmul every step
    specs = {'x': TensorSpec((Dim('X'), Dim('F0')))}; src = 'x'
    for k in range(1, n + 1):
        specs[f'y{k}'] = TensorSpec((Dim(f'Y{k}'), 1)); specs[f'w{k}'] = TensorSpec((Dim(f'E{k}'), Dim(f'F{k}')))
        src = f'(({src})+y{k})@w{k}'
    return specs, src

class ResolveComplexity(unittest.TestCase):
    def ratio(self, make, n):
        a = count_resolve(lambda: Compiler(make(n)[0]).compile(make(n)[1]))
        b = count_resolve(lambda: Compiler(make(2 * n)[0]).compile(make(2 * n)[1]))
        return b / a, a, b
    def test_chain_resolve_calls_linear(self):
        r, a, b = self.ratio(chain, 64)
        self.assertLess(r, 2.5, (a, b))   # linear ~2x; quadratic ~4x
    def test_mixed_matmul_resolve_calls_linear(self):
        r, a, b = self.ratio(mixed, 32)
        self.assertLess(r, 2.5, (a, b))
    def test_terms_are_shared(self):
        s = Solver(); A, B = Dim('A'), Dim('B')
        self.assertIs(s.broadcast(A, B), s.broadcast(A, B))

class TermSemantics(unittest.TestCase):
    def test_repr_hash_eq_unchanged(self):
        A, B = Dim('A'), Dim('B'); t = Broadcast(Broadcast(A, B), A)
        self.assertEqual(repr(t), 'Broadcast(left=Broadcast(left=A, right=B), right=A)')
        self.assertEqual(hash(t), hash((Broadcast(A, B), A)))
        self.assertEqual(t, Broadcast(Broadcast(A, B), A)); self.assertNotEqual(t, Broadcast(A, Broadcast(A, B)))
    def test_memo_invalidated_by_relevant_equalities(self):
        s = Solver(); A, B, C, D, E = (Dim(c) for c in 'ABCDE')
        t = s.broadcast(A, B); self.assertEqual(s.resolve(t), Broadcast(A, B))
        s.equal(C, D)                                   # unrelated class: result must not change
        self.assertEqual(s.resolve(t), Broadcast(A, B))
        s.equal(A, E)                                   # equal() swaps so A's class (a term leaf) is merged into E
        self.assertEqual(s.resolve(t), Broadcast(E, B))
        s.equal(E, 3)                                   # constant on the merged class
        self.assertEqual(s.resolve(t), Broadcast(3, B))
        s.equal(B, 1)
        self.assertEqual(s.resolve(t), 3)
    def test_memo_contradiction_after_caching(self):
        s = Solver(); A, B = Dim('A'), Dim('B'); t = s.broadcast(s.broadcast(A, B), A); s.resolve(t)
        s.equal(A, 3); s.equal(B, 4)
        with self.assertRaises(AxiomError): s.resolve(t)
    def test_external_noninterned_term(self):
        s = Solver(); A, B = Dim('A'), Dim('B'); s.equal(A, 1)
        self.assertEqual(s.resolve(Broadcast(A, B)), B)
    def test_mixed_program_runtime_correct(self):
        specs, src = mixed(6); p = Compiler(specs).compile(src); rng = np.random.default_rng(3)
        for y0 in (1, 4):
            v = {'x': rng.normal(size=(4, 2))}; f = 2
            for k in range(1, 7):
                v[f'y{k}'] = rng.normal(size=(y0 if k == 3 else 1, 1)); v[f'w{k}'] = rng.normal(size=(f, 3)); f = 3
            ref = v['x']
            for k in range(1, 7): ref = (ref + v[f'y{k}']) @ v[f'w{k}']
            np.testing.assert_allclose(Runtime().run(p, v), ref)
        bad = dict(v); bad['y2'] = np.ones((3, 1))
        with self.assertRaises(AxiomError): Runtime().run(p, bad)
        self.assertEqual(len(p.guards), len(set(p.guards)))


class FlagMergeOnUnion(unittest.TestCase):
    def test_memoized_value_without_term_still_invalidated(self):
        # memo[t] becomes a bare Dim (nothing re-interned flags its class); a later constant on that class must still
        # invalidate. This needs the union to carry the 'appears in a term' flag from A's class to E's class.
        s = Solver(); A, C, E = Dim('A'), Dim('C'), Dim('E')
        t = s.broadcast(A, C)
        s.equal(A, E)                     # A's class merged into E
        s.equal(C, 1)
        self.assertEqual(s.resolve(t), E) # memoized as bare E
        s.equal(E, 3)
        self.assertEqual(s.resolve(t), 3)

    def test_external_term_folding_to_dim_not_cached_stale(self):
        s = Solver(); A = Dim('A'); ext = Broadcast(A, 1)   # built outside the solver, folds to bare A
        self.assertEqual(s.resolve(ext), A)
        s.equal(A, 3)
        self.assertEqual(s.resolve(ext), 3)

class Audit0001(unittest.TestCase):
    def test_repeated_broadcast_same_pair_records_one_guard(self):
        # Audit 0001 (ChatGPT, 2026-12-30): broadcast(A,B) twice appended two identical guards at Solver level.
        s = Solver(); A, B = Dim('A'), Dim('B')
        s.broadcast(A, B); s.broadcast(A, B)
        self.assertEqual(len(s.guards), 1)
    def test_compiled_raw_guards_no_duplicates_before_finalization(self):
        orig = Solver.broadcast; seen = []
        def spy(self, a, b):
            r = orig(self, a, b); seen.append(list(self.guards)); return r
        Solver.broadcast = spy
        try: Compiler({'x': TensorSpec((Dim('A'),)), 'y': TensorSpec((Dim('B'),))}).compile('(x+y)*(x*y)')
        finally: Solver.broadcast = orig
        self.assertEqual(len(seen[-1]), len(set(seen[-1])))

if __name__ == '__main__': unittest.main()
