"""M5-P3: permanent cross-solver differential lock between axiom.Graph (Solver A) and compiler.Compiler (Solver B).
Phillip approved P3 (keep both solvers, lock them with a differential, no merge). See cross_solver_lock.py."""
import unittest
import numpy as np
import axiom as A
import compiler as C
import cross_solver_lock as L


def specs(desc):
    return {k: A.TensorSpec(tuple(A.Dim(d) if isinstance(d, str) else d for d in v)) for k, v in desc.items()}


def zeros(desc, bind):
    return {k: np.zeros(tuple(bind[d] if isinstance(d, str) else d for d in v)) for k, v in desc.items()}


class LockRandom(unittest.TestCase):
    def test_lock_random_programs(self):
        stats, examples = L.run_lock(A, C, 600, 20261231)
        self.assertEqual(stats['total_mismatches'], 0, examples[:3])
        self.assertGreater(stats['compiled_both'], 300)
        self.assertGreater(stats['runs_ok_both'], 5000)
        self.assertGreater(stats['value_runs'], 500)

    def test_allowlist_is_frozen(self):
        # Changing the declared differences must be a visible, reviewed edit of this test.
        self.assertEqual(L.ALLOWED_RUN_CODE_PAIRS, frozenset({
            ('EQUALITY_GUARD_FAILED', 'INPUT_MISMATCH'), ('EQUALITY_GUARD_FAILED', 'DIMENSION_BINDING'),
            ('BROADCAST_GUARD_FAILED', 'INPUT_MISMATCH'), ('BROADCAST_GUARD_FAILED', 'DIMENSION_BINDING')}))
        self.assertEqual(L.ALLOWED_COMPILE_CODE_PAIRS, frozenset({
            ('MATMUL_RANK', 'INCOMPATIBLE_BROADCAST'), ('SHAPE_CONTRADICTION', 'INCOMPATIBLE_BROADCAST')}))
        self.assertEqual(L.DEFERRED_STATIC_CODES, frozenset({'SHAPE_CONTRADICTION', 'INCOMPATIBLE_BROADCAST'}))


class LockPinned(unittest.TestCase):
    def check(self, desc, src):
        import random
        stats = {k: 0 for k in L.MISMATCH_KEYS}
        stats.update(programs=0, compiled_both=0, compile_err_both=0, compile_code_declared_D2=0,
                     compile_deferred_declared_D3=0, runs=0, runs_ok_both=0, runs_err_both=0,
                     run_code_declared_D1=0, value_runs=0)
        ex = []
        L.check_program(A, C, desc, src, np.random.default_rng(1), stats, ex)
        self.assertEqual(sum(stats[k] for k in L.MISMATCH_KEYS), 0, ex)
        return stats

    def test_d1_same_rejection_different_code(self):
        desc = {'x': ('A', 2)}
        st = self.check(desc, '(x@x)')
        self.assertGreater(st['run_code_declared_D1'], 0)
        g = A.Graph(specs(desc)); n = g.compile('(x@x)'); p = C.Compiler(specs(desc)).compile('(x@x)')
        for bad in (1, 3):
            with self.assertRaises(A.AxiomError) as eg: g.run(n, zeros(desc, {'A': bad}))
            with self.assertRaises(A.AxiomError) as ec: C.Runtime().run(p, zeros(desc, {'A': bad}))
            self.assertEqual((eg.exception.code, ec.exception.code), ('EQUALITY_GUARD_FAILED', 'INPUT_MISMATCH'))
        np.testing.assert_array_equal(g.run(n, zeros(desc, {'A': 2})), C.Runtime().run(p, zeros(desc, {'A': 2})))

    def test_d3_graph_defers_unsatisfiable_program(self):
        desc = {'v': ('A', 3), 'u': ('A', 3), 'z': (1, 1), 'x': ('B', 'A'), 'y': (1, 'C')}
        src = '((((y+z)*v)@z)@(((v+x)*(u@v))@((y@v)@v)))'
        st = self.check(desc, src)
        self.assertEqual(st['compile_deferred_declared_D3'], 1)
        with self.assertRaises(A.AxiomError) as ec: C.Compiler(specs(desc)).compile(src)
        self.assertEqual(ec.exception.code, 'SHAPE_CONTRADICTION')

    def test_s1_static_shapes_differ_semantics_agree(self):
        desc = {'y': ('D', 2), 'x': (2, 'C')}
        src = '((((x+y)@(x@x))*((y*x)@(y+y)))@((y+(x@x))+(x@x)))'
        g = A.Graph(specs(desc)); n = g.compile(src); p = C.Compiler(specs(desc)).compile(src)
        self.assertEqual(p.code[p.output].shape, (2, 2))
        self.assertNotEqual(n.shape, (2, 2))      # Graph keeps broadcast terms it could have folded
        st = self.check(desc, src)
        self.assertGreater(st['runs_ok_both'], 0)

    def test_d2_first_error_order(self):
        desc = {'z': (3, 'A'), 'u': (1, 2)}
        src = '((((z@z)+(u+u))*u)+(((z+u)+(u@u))+((u*u)+u)))'
        st = self.check(desc, src)
        self.assertEqual(st['compile_code_declared_D2'], 1)

    def test_static_value_conflict_is_a_compile_error_in_both(self):
        # Added after the first lock-mutation round (M5-P3 addendum 1): mutant g_equal_no_conflict survived
        # test_m5p3 (the lock caught it once in 3000 programs, as a first-error code change). Rule D3 would
        # tolerate Graph deferring this contradiction to runtime, so the compile-time behaviour is pinned here.
        for desc, src in (({'z': (3, 2), 'y': ('D', 1)}, '((((y+y)@(y+y))+((y+y)+(y*z)))+(z@y))'),
                          ({'x': (2, 'A'), 'p': (3, 2), 'q': (2, 2)}, '((x@p)+(x@q))')):
            with self.assertRaises(A.AxiomError) as eg: A.Graph(specs(desc)).compile(src)
            with self.assertRaises(A.AxiomError) as ec: C.Compiler(specs(desc)).compile(src)
            self.assertEqual((eg.exception.code, ec.exception.code), ('SHAPE_CONTRADICTION', 'SHAPE_CONTRADICTION'))


if __name__ == '__main__':
    unittest.main()
