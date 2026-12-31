"""Phase 1A regression tests for H1 (compiler guard explosion). Pre-registered: all FAIL or ERROR on
unmodified v07 for the guard-count/purity tests; all PASS on the fix. Semantics tests pass on both."""
import unittest
import numpy as np
from axiom import Dim, TensorSpec, AxiomError
from compiler import Compiler, Runtime, Solver, Broadcast

def sym(names): return {c: TensorSpec((Dim(c.upper()),)) for c in names}

class GuardExplosion(unittest.TestCase):
    def test_resolve_is_pure(self):
        s = Solver(); A, B, C = Dim('A'), Dim('B'), Dim('C')
        t = s.broadcast(s.broadcast(A, B), C); n = len(s.guards)
        for _ in range(5): s.resolve(t)
        self.assertEqual(len(s.guards), n)
    def test_chain_guard_count_linear(self):
        for n in (2, 4, 6, 8, 10):
            p = Compiler(sym('abcdefghij'[:n])).compile('+'.join('abcdefghij'[:n]))
            self.assertEqual(len(p.guards), len(set(p.guards)), n)
            self.assertLessEqual(len(p.guards), n - 1, n)
    def test_balanced_tree_no_duplicates(self):
        p = Compiler(sym('abcdefgh')).compile('((a+b)+(c+d))+((e+f)+(g+h))')
        self.assertEqual(len(p.guards), len(set(p.guards))); self.assertLessEqual(len(p.guards), 7)
    def test_repeated_subexpression(self):
        p = Compiler(sym('xyz')).compile('((x+y)*z)+((x+y)*z)+(x+y)')
        self.assertEqual(len(p.guards), len(set(p.guards))); self.assertLessEqual(len(p.guards), 3)

class SemanticsPreserved(unittest.TestCase):
    def test_static_shapes_have_no_guards(self):
        p = Compiler({'x': TensorSpec((2, 3)), 'y': TensorSpec((1, 3)), 'w': TensorSpec((3, 4))}).compile('(x+y)@w')
        self.assertEqual(p.guards, ()); self.assertEqual(p.code[-1].shape, (2, 4))
    def test_static_contradiction_compile_time(self):
        with self.assertRaises(AxiomError): Compiler({'x': TensorSpec((3,)), 'y': TensorSpec((4,))}).compile('x+y')
        A, B = Dim('A'), Dim('B')
        specs = {'x': TensorSpec((1, A)), 'y': TensorSpec((1, B)), 's': TensorSpec((3, 1)), 't': TensorSpec((4, 1))}
        with self.assertRaises(AxiomError): Compiler(specs).compile('(x+y)+(x@s)*(y@t)')
    def test_late_equality_folds_to_int(self):
        A, B = Dim('A'), Dim('B')
        specs = {'x': TensorSpec((4, A)), 'y': TensorSpec((4, B)), 's': TensorSpec((4, 4)), 't': TensorSpec((4, 4))}
        p = Compiler(specs).compile('(x+y)+(x@s)*(y@t)')
        self.assertEqual(p.code[2].shape, (4, 4))
    def test_dynamic_valid_and_invalid(self):
        names = 'abcdef'; p = Compiler(sym(names)).compile('+'.join(names))
        rng = np.random.default_rng(7)
        for sizes in ((1, 1, 1, 1, 1, 1), (5, 1, 5, 1, 1, 5), (1, 1, 1, 1, 1, 4), (0, 1, 0, 1, 1, 1), (3,) * 6):
            v = {c: rng.normal(size=k) for c, k in zip(names, sizes)}
            np.testing.assert_array_equal(Runtime().run(p, v), sum(v[c] for c in names))
        with self.assertRaises(AxiomError):
            Runtime().run(p, {c: np.ones(k) for c, k in zip(names, (2, 1, 1, 1, 1, 3))})
    def test_repeated_input_runtime(self):
        p = Compiler(sym('xy')).compile('(x+x)*(x+y)')
        for a, b in ((3, 3), (3, 1), (1, 3)):
            x, y = np.arange(a, dtype=float) + 1, np.arange(b, dtype=float) + 2
            np.testing.assert_array_equal(Runtime().run(p, {'x': x, 'y': y}), (x + x) * (x + y))
        with self.assertRaises(AxiomError): Runtime().run(p, {'x': np.ones(2), 'y': np.ones(3)})
    def test_symbolic_matmul_equality_guard(self):
        A, B, C = Dim('A'), Dim('B'), Dim('C')
        specs = {'x': TensorSpec((1, A)), 'y': TensorSpec((1, B)), 'w': TensorSpec((C, 2))}
        p = Compiler(specs).compile('(x+y)@w'); self.assertEqual(len(p.guards), len(set(p.guards)))
        x, y, w = np.ones((1, 3)), np.ones((1, 1)), np.ones((3, 2))
        np.testing.assert_array_equal(Runtime().run(p, {'x': x, 'y': y, 'w': w}), (x + y) @ w)
        with self.assertRaises(AxiomError): Runtime().run(p, {'x': np.ones((1, 3)), 'y': np.ones((1, 3)), 'w': np.ones((4, 2))})

if __name__ == '__main__': unittest.main()
