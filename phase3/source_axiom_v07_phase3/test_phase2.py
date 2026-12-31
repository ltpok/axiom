"""Phase 2 regression tests for H2 (JSON/compact shared-node DAGs expanded into nested tuple trees).
Pre-registered expectations (written before running):
  - FrontendPath.* and Scale.* FAIL on Phase 1B.1 and PASS on Phase 2.
  - GraphSemantics.* PASS on both (they pin behaviour that must not change).
Scale tests run the compile in a child process with a 60 s harness budget only so that the exponential
Phase 1B.1 code fails instead of hanging the suite; the product code has no timeout or limit added."""
import json, os, unittest, multiprocessing as mp
import numpy as np
from axiom import Dim, TensorSpec, AxiomError
import compiler
from compiler import Compiler, Runtime
from structured import compile_graph, load_graph, StructuredError
from compact import compile_compact

S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}

def doubling_compact(n):  # value 3 = x+x, value k+1 = value k + value k  (n nodes, expands to 2^(n+1)-1 tree nodes)
    return 'A00 ' + ' '.join(f'A{{{i}}}{{{i}}}' if i >= 10 else f'A{i}{i}' for i in range(3, 3 + n - 1))
def doubling_json(n):
    return json.dumps({'inputs': list(S2), 'nodes': [['add', 0, 0]] + [['add', 2 + k, 2 + k] for k in range(1, n)], 'output': 2 + n})

def _child(kind, n, q):
    try:
        p = compile_compact(doubling_compact(n), S2) if kind == 'compact' else compile_graph(doubling_json(n), S2)
        x = np.arange(4.0).reshape(2, 2)
        out = Runtime().run(p, {'x': x})
        q.put(('ok', len(p.code), bool(np.array_equal(out, x * 2.0 ** n))))
    except Exception as e: q.put(('err', type(e).__name__, str(e)[:200]))

def run_budgeted(kind, n, budget=60):
    q = mp.Queue(); p = mp.Process(target=_child, args=(kind, n, q)); p.start(); p.join(budget)
    if p.is_alive(): p.terminate(); p.join(); return ('harness_budget_exceeded',)
    return q.get()

class FrontendPath(unittest.TestCase):
    def _no_tree(self, fn):
        orig = Compiler.compile_tree
        def boom(self, tree): raise AssertionError('graph frontend lowered through the nested-tuple tree path')
        Compiler.compile_tree = boom
        try: return fn()
        finally: Compiler.compile_tree = orig
    def test_json_does_not_use_tree_path(self):
        p = self._no_tree(lambda: compile_graph(doubling_json(5), S2)); self.assertEqual(len(p.code), 6)
    def test_compact_does_not_use_tree_path(self):
        p = self._no_tree(lambda: compile_compact(doubling_compact(5), S2)); self.assertEqual(len(p.code), 6)

@unittest.skipIf(os.environ.get('AXIOM_AUDIT_QUICK') == '1', 'AXIOM_AUDIT_QUICK=1: budgeted test skipped')  # Phase 2.1: quick audit mode
class Scale(unittest.TestCase):
    def test_compact_doubling_dag_512_nodes(self):
        self.assertEqual(run_budgeted('compact', 512), ('ok', 513, True))
    def test_json_doubling_dag_512_nodes(self):
        self.assertEqual(run_budgeted('json', 512), ('ok', 513, True))

class GraphSemantics(unittest.TestCase):
    def g(self, nodes, out, spec=S2): return compile_graph(json.dumps({'inputs': list(spec), 'nodes': nodes, 'output': out}), spec)
    def test_structurally_duplicate_nodes_share_one_instruction(self):
        p = self.g([['add', 0, 1], ['add', 0, 1], ['mul', 3, 4]], 5)
        self.assertEqual(p.dump(), Compiler(S2).compile('(x+w)*(x+w)').dump()); self.assertEqual(len(p.code), 4)
    def test_instruction_order_left_first(self):
        p = self.g([['matmul', 1, 2], ['add', 0, 1], ['mul', 4, 3]], 5)
        self.assertEqual(p.dump(), Compiler(S2).compile('(x+w)*(w@b)').dump())
    def test_unreachable_invalid_node_ignored(self):
        spec = {'v': TensorSpec((3,)), 'x': TensorSpec((2, 2))}
        p = self.g([['matmul', 0, 0], ['add', 1, 1]], 3, spec)   # node 2 (rank-1 matmul) is unreachable
        self.assertEqual(len(p.code), 2)
    def test_first_error_is_left_branch(self):
        spec = {'v': TensorSpec((3,)), 'u': TensorSpec((4,), 'float32')}
        with self.assertRaises(AxiomError) as c: self.g([['matmul', 0, 0], ['add', 0, 1], ['add', 2, 3]], 4, spec)
        self.assertEqual(str(c.exception), 'Matmul requires rank 2')
    def test_dtype_error_message(self):
        spec = {'v': TensorSpec((3,)), 'u': TensorSpec((3,), 'float32')}
        with self.assertRaises(AxiomError) as c: self.g([['add', 0, 1]], 2, spec)
        self.assertEqual(str(c.exception), 'Implicit dtype conversion is not supported')
    def test_shared_symbolic_node_contradiction(self):
        # Correction (recorded): first draft expected a compile-time error, but (N,)+(3,)+(4,) is only a runtime
        # contradiction (Broadcast(Broadcast(N,3),4) cannot fold). It failed identically on 1B.1 -> test bug, fixed here.
        spec = {'a': TensorSpec((Dim('N'),)), 'b': TensorSpec((3,)), 'c': TensorSpec((4,))}
        p = self.g([['add', 0, 1], ['add', 3, 3], ['add', 4, 2]], 5, spec)
        t = Compiler(spec).compile('((a+b)+(a+b))+c')
        self.assertEqual(p.dump(), t.dump()); self.assertEqual([repr(g) for g in p.guards], [repr(g) for g in t.guards])
        for n in (1, 3):
            with self.assertRaises(AxiomError) as c: Runtime().run(p, {'a': np.ones(n), 'b': np.ones(3), 'c': np.ones(4)})
            self.assertIn('Broadcast guard failed', str(c.exception))
    def test_compact_equals_json_equals_text_symbolic(self):
        spec = {'a': TensorSpec((Dim('N'), 1)), 'b': TensorSpec((1, Dim('M'))), 'c': TensorSpec((Dim('M'), Dim('K')))}
        j = self.g([['add', 0, 1], ['matmul', 3, 2], ['mul', 4, 4]], 5, spec); k = compile_compact('A01 M32 P44', spec)
        t = Compiler(spec).compile('((a+b)@c)*((a+b)@c)')
        self.assertEqual(j.dump(), t.dump()); self.assertEqual(k.dump(), t.dump())
        self.assertEqual([repr(g) for g in j.guards], [repr(g) for g in t.guards])
    def test_same_operands_different_ops_not_merged(self):
        p = self.g([['add', 0, 1], ['mul', 0, 1], ['add', 3, 4]], 5)
        self.assertEqual(p.dump(), Compiler(S2).compile('(x+w)+(x*w)').dump()); self.assertEqual(len(p.code), 5)
    def test_self_reference_rejected_with_code(self):
        for nodes in ([['add', 0, 3]], [['add', 0, 1], ['add', 4, 0]]):
            with self.assertRaises(StructuredError) as c: self.g(nodes, 3)
            self.assertEqual(c.exception.code, 'INVALID_REFERENCE')
    def test_load_graph_api_still_returns_tree(self):
        t = load_graph(json.dumps({'inputs': list(S2), 'nodes': [['add', 0, 1]], 'output': 3}), S2)
        self.assertEqual(t, ('+', ('name', 'x'), ('name', 'w')))

if __name__ == '__main__': unittest.main()
