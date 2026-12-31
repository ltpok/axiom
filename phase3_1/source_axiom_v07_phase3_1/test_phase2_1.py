"""Phase 2.1 regression tests (audit 0005 findings + audit 0004 runtime-memo test gap).
Pre-registered expectations (written before running on Phase 2):
  - Surrogate.*, DirectTree.*, DirectNodes.* and SlowDirectTree.* FAIL on Phase 2 and PASS on Phase 2.1.
  - Coverage.* PASS on both (pin behaviour that must not change; 0005 asked for 512-chain / input-only coverage).
  - TextPath.* (added after mutation round 1) FAILS on Phase 2 by design (structural pin), PASSES on Phase 2.1.
  - Coverage2.* PASS on both.
  - RuntimeMemo.* PASS on both; it FAILS on the mutant that removes Runtime's per-run dim() memo store
    (audit 0004: that mutant makes runtime guard checking exponential on a shared-shape DAG).
Child processes are used only where the old code segfaults or runs exponentially, so the suite reports a failure
instead of crashing or hanging; the product code has no timeout or limit added.
Set AXIOM_AUDIT_QUICK=1 to skip the budgeted (slow on old code) tests."""
import json, os, sys, subprocess, unittest, multiprocessing as mp
import numpy as np
from axiom import Dim, TensorSpec, AxiomError
from compiler import Compiler, Runtime
from structured import compile_graph, load_graph, StructuredError
from compact import compile_compact, load_compact

QUICK = os.environ.get('AXIOM_AUDIT_QUICK') == '1'
X = {'x': TensorSpec((2, 2))}
S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}
HERE = os.path.dirname(os.path.abspath(__file__))

def chain_tree(d):
    t = ('name', 'x')
    for _ in range(d): t = ('+', t, ('name', 'x'))
    return t

def _code(tc, fn):
    with tc.assertRaises(StructuredError) as c: fn()
    return c.exception.code

class Surrogate(unittest.TestCase):
    _code = _code
    def test_load_compact_lone_high_surrogate(self):
        self.assertEqual(self._code(lambda: load_compact('\ud800', X)), 'INVALID_SOURCE')
    def test_load_compact_lone_low_surrogate(self):
        self.assertEqual(self._code(lambda: load_compact('\udc00', X)), 'INVALID_SOURCE')
    def test_compile_compact_surrogate_after_valid_tokens(self):
        self.assertEqual(self._code(lambda: compile_compact('A00 \ud800', X)), 'INVALID_SOURCE')

class DirectTree(unittest.TestCase):
    def test_deep_chain_clean_error(self):
        with self.assertRaises(AxiomError) as c: Compiler(X).compile_tree(chain_tree(1500))
        self.assertEqual(type(c.exception), AxiomError); self.assertEqual(str(c.exception), 'Expression nesting limit exceeded')
    def test_very_deep_chain_no_crash(self):  # Phase 2: tuple hash overflows the C stack (rc -11)
        code = (f"import sys; sys.path.insert(0, {HERE!r})\nfrom compiler import Compiler\nfrom axiom import TensorSpec, AxiomError\n"
                "t=('name','x')\nfor _ in range(300000): t=('+',t,('name','x'))\n"
                "try: Compiler({'x':TensorSpec((2,2))}).compile_tree(t)\nexcept AxiomError as e: print('AxiomError', e)\n")
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout.strip()), (0, 'AxiomError Expression nesting limit exceeded'))
    def test_malformed_nodes_clean_error(self):
        for bad in [('-', ('name', 'x'), ('name', 'x')), ['name', 'x'], ('name',), ('name', 1), (), ('+', ('name', 'x')),
                    ('+', ('name', 'x'), ['name', 'x'])]:
            with self.assertRaises(AxiomError, msg=repr(bad)) as c: Compiler(X).compile_tree(bad)
            self.assertEqual(str(c.exception), 'Invalid expression tree node')

class DirectNodes(unittest.TestCase):
    def _err(self, names, nodes, out):
        with self.assertRaises(AxiomError) as c: Compiler(X).compile_nodes(names, nodes, out)
        self.assertEqual(type(c.exception), AxiomError); return str(c.exception)
    def test_output_negative_rejected(self):
        self.assertIn('output must reference', self._err(['x'], [('+', 0, 0)], -1))
    def test_output_out_of_range_rejected(self):
        self.assertIn('output must reference', self._err(['x'], [('+', 0, 0)], 5))
    def test_output_bool_rejected(self):
        self.assertIn('output must reference', self._err(['x'], [('+', 0, 0)], True))
    def test_forward_and_self_reference_rejected(self):
        self.assertIn('earlier values', self._err(['x'], [('+', 0, 1)], 1))
        self.assertIn('earlier values', self._err(['x'], [('+', True, 0)], 1))
        self.assertIn('earlier values', self._err(['x'], [('+', -1, 0)], 1))
    def test_bad_node_shape_rejected(self):
        for node in [('add', 0, 0), ('+', 0), ('+', 0, 0, 0), '+00', None]:
            self.assertIn('expected (+|*|@', self._err(['x'], [node], 1))
    def test_bad_names_rejected(self):
        self.assertIn('names', self._err([1], [('+', 0, 0)], 1))
        self.assertIn('duplicate', self._err(['x', 'x'], [('+', 0, 1)], 2))
    def test_deep_direct_chain_clean_error(self):
        self.assertEqual(self._err(['x'], [('+', i, 0) for i in range(5000)], 5000), 'Expression nesting limit exceeded')

def _child_tree_doubling(n, q):
    try:
        src = json.dumps({'inputs': list(S2), 'nodes': [['add', 0, 0]] + [['add', 2 + k, 2 + k] for k in range(1, n)], 'output': 2 + n})
        p = Compiler(S2).compile_tree(load_graph(src, S2)); x = np.arange(4.0).reshape(2, 2)
        q.put(('ok', len(p.code), bool(np.array_equal(Runtime().run(p, {'x': x}), x * 2.0 ** n))))
    except Exception as e: q.put(('err', type(e).__name__, str(e)[:200]))

@unittest.skipIf(QUICK, 'AXIOM_AUDIT_QUICK=1: budgeted test skipped')
class SlowDirectTree(unittest.TestCase):
    def test_compile_tree_on_load_graph_doubling_512(self):  # Phase 2: exponential tuple hashing -> budget exceeded
        q = mp.Queue(); p = mp.Process(target=_child_tree_doubling, args=(512, q)); p.start(); p.join(30)
        if p.is_alive(): p.terminate(); p.join(); r = ('harness_budget_exceeded',)
        else: r = q.get()
        self.assertEqual(r, ('ok', 513, True))

class Coverage(unittest.TestCase):
    def test_size_limit_unchanged(self):  # 1,000,001 UTF-8 bytes rejected; 1,000,000 passes the size gate
        self.assertEqual(_code(self, lambda: load_compact(' ' * 1_000_001, X)), 'INVALID_SOURCE')
        self.assertEqual(_code(self, lambda: load_compact('é' * 500_001, X)), 'INVALID_SOURCE')  # 1,000,002 bytes
        self.assertEqual(_code(self, lambda: load_compact(' ' * 1_000_000, X)), 'INVALID_OUTPUT')
    def _chain_check(self, p, n):
        x = np.arange(3.0); out = Runtime().run(p, {'x': x}); self.assertTrue(np.array_equal(out, x * (n + 1)))
    def test_json_linear_chain_512_symbolic(self):
        S = {'x': TensorSpec((Dim('A'),))}
        p = compile_graph(json.dumps({'inputs': ['x'], 'nodes': [['add', i, 0] for i in range(512)], 'output': 512}), S)
        self.assertEqual(len(p.code), 513); self._chain_check(p, 512)
    def test_compact_linear_chain_512_symbolic(self):
        S = {'x': TensorSpec((Dim('A'),))}
        p = compile_compact(' '.join('A%s0' % (i if i < 10 else '{%d}' % i) for i in range(512)), S)
        self.assertEqual(len(p.code), 513); self._chain_check(p, 512)
    def test_direct_compile_tree_chain_512(self):
        self.assertEqual(len(Compiler(X).compile_tree(chain_tree(512)).code), 513)
    def test_direct_nodes_equals_graph_frontend(self):
        nodes = [('@', 0, 1), ('+', 3, 2), ('*', 4, 4)]
        a = Compiler(S2).compile_nodes(['x', 'w', 'b'], nodes, 5)
        b = compile_graph(json.dumps({'inputs': ['x', 'w', 'b'], 'nodes': [['matmul', 0, 1], ['add', 3, 2], ['mul', 4, 4]], 'output': 5}), S2)
        self.assertEqual((a.dump(), a.guards, a.output), (b.dump(), b.guards, b.output))
    def test_text_equals_tree_equals_nodes(self):
        S = {'x': TensorSpec((Dim('A'), 2)), 'w': TensorSpec((2, Dim('B'))), 'b': TensorSpec((Dim('B'),))}
        t = Compiler(S).compile('(x@w)+b+(x@w)')
        tr = Compiler(S).compile_tree(('+', ('+', ('@', ('name', 'x'), ('name', 'w')), ('name', 'b')), ('@', ('name', 'x'), ('name', 'w'))))
        self.assertEqual((t.dump(), t.guards), (tr.dump(), tr.guards))
class TextPath(unittest.TestCase):
    # Structural pin added after mutation round 1 (survivor text_path_via_compile_tree). FAILS on Phase 2 by design:
    # Phase 2's text path did call compile_tree (its tuple path); not a behaviour bug there.
    def test_text_path_does_not_go_through_compile_tree(self):  # keeps the text nesting-limit boundary identical to Phase 2
        orig = Compiler.compile_tree
        def boom(self, tree): raise AssertionError('text path went through compile_tree (extra stack frame per compile)')
        Compiler.compile_tree = boom
        try: self.assertEqual(len(Compiler(X).compile('x+x').code), 2)
        finally: Compiler.compile_tree = orig

class Coverage2(unittest.TestCase):
    def test_input_only_output_both_encodings(self):
        a = compile_compact('A00 O0', X); b = compile_graph(json.dumps({'inputs': ['x'], 'nodes': [['add', 0, 0]], 'output': 0}), X)
        # Phase 3 (M1): dump() names inputs; the expected string was updated intentionally (old text = dump(names=False)).
        self.assertEqual((a.dump(), b.dump()), ("%0 = input 'x' : float64(2, 2)",) * 2)
        self.assertEqual((a.dump(names=False), b.dump(names=False)), ('%0 = input () : float64(2, 2)',) * 2)

class RuntimeMemo(unittest.TestCase):
    """v_{k+1} = v_k + (v_k + y_k), all 1-D symbolic: each shape term reuses the previous one twice."""
    def _dim_calls(self, k):
        names = ['x0'] + [f'y{i}' for i in range(1, k + 1)]; S = {n: TensorSpec((Dim(n.upper()),)) for n in names}
        nodes = []; v = 0; n = len(names)
        for i in range(1, k + 1):
            nodes.append(['add', v, i]); nodes.append(['add', v, n + len(nodes) - 1]); v = n + len(nodes) - 1
        p = compile_graph(json.dumps({'inputs': names, 'nodes': nodes, 'output': v}), S)
        vals = {nm: np.ones(1 if i else 3) for i, nm in enumerate(names)}; cnt = [0]
        def prof(frame, event, arg):
            if event == 'call' and frame.f_code.co_name == 'dim' and frame.f_code.co_filename.endswith('compiler.py'): cnt[0] += 1
        sys.setprofile(prof)
        try: out = Runtime().run(p, vals)
        finally: sys.setprofile(None)
        self.assertEqual(out.shape, (3,)); return cnt[0]
    def test_runtime_dim_calls_linear(self):
        a, b = self._dim_calls(8), self._dim_calls(16)   # Phase 2: 89 -> 177; mutant: ~6,000 -> ~1.5M
        self.assertLess(b / a, 2.5, (a, b)); self.assertLess(b, 40 * 16, (a, b))

if __name__ == '__main__': unittest.main()
