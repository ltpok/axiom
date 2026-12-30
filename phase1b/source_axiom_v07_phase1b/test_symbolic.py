import unittest
import numpy as np
from axiom import Graph, AxiomError, Dim, TensorSpec

class SymbolicTests(unittest.TestCase):
    def setUp(self):
        B=Dim('B'); I=Dim('I'); O=Dim('O')
        self.g=Graph({'x':TensorSpec((B,I)), 'w':TensorSpec((I,O)), 'b':TensorSpec((O,))})
    def values(self,b,i,o):
        r=np.random.default_rng(42)
        return dict(x=r.normal(size=(b,i)),w=r.normal(size=(i,o)),b=r.normal(size=(o,)))
    def test_symbolic_output(self):
        self.assertEqual(self.g.compile('x@w+b').shape,(Dim('B'),Dim('O')))
    def test_multiple_runtime_shapes(self):
        n=self.g.compile('x@w+b')
        for dims in [(1,2,3),(8,5,7),(0,3,2)]:
            v=self.values(*dims)
            np.testing.assert_allclose(self.g.run(n,v),v['x']@v['w']+v['b'])
    def test_inconsistent_binding(self):
        v=self.values(2,3,4); v['w']=np.ones((5,4))
        with self.assertRaises(AxiomError): self.g.run(self.g.compile('x@w'),v)
    def test_invalid_static_matmul(self):
        with self.assertRaises(AxiomError): self.g.compile('x@b')
    def test_ambiguous_broadcast_guarded(self):
        n=self.g.compile('x+b')
        v=self.values(2,3,4)
        with self.assertRaises(AxiomError): self.g.run(n,v)
        v['w']=np.ones((3,3)); v['b']=np.ones(3)
        np.testing.assert_allclose(self.g.run(n,v),v['x']+v['b'])
    def test_gradient_broadcast(self):
        v=self.values(4,3,2); n=self.g.compile('x@w+b')
        g=self.g.gradients(n,v,np.ones((4,2)))
        np.testing.assert_allclose(g['b'],[4,4]); np.testing.assert_allclose(g['w'],v['x'].T@np.ones((4,2)))
    def test_gradient_finite_difference_symbolic(self):
        v=self.values(2,3,2); n=self.g.compile('(x@w+b)*(x@w+b)'); seed=np.ones((2,2))
        g=self.g.gradients(n,v,seed); eps=1e-6
        for key in v:
            for idx in np.ndindex(v[key].shape):
                vp={k:a.copy() for k,a in v.items()}; vm={k:a.copy() for k,a in v.items()}
                vp[key][idx]+=eps; vm[key][idx]-=eps
                num=(self.g.run(n,vp).sum()-self.g.run(n,vm).sum())/(2*eps)
                np.testing.assert_allclose(g[key][idx],num,rtol=1e-6,atol=1e-7)
    def test_invalid_dimension(self):
        with self.assertRaises(AxiomError): TensorSpec((-1,))
    def test_dtype_mismatch(self):
        v=self.values(2,3,4); v['x']=v['x'].astype('float32')
        with self.assertRaises(AxiomError): self.g.run(self.g.compile('x@w'),v)
    def test_zero_batch_gradient(self):
        v=self.values(0,3,2); n=self.g.compile('x@w+b')
        g=self.g.gradients(n,v,np.ones((0,2)))
        np.testing.assert_array_equal(g['b'],np.zeros(2))

if __name__=='__main__': unittest.main(verbosity=2)
