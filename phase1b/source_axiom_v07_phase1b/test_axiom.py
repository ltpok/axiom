import unittest
import numpy as np
from axiom import Graph,AxiomError,parse

class Tests(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(42)
        self.v={'x':rng.normal(size=(4,8)).astype('float64'),'w':rng.normal(size=(8,3)).astype('float64'),'b':rng.normal(size=(3,)).astype('float64')}
        self.g=Graph(self.v)
    def test_linear(self):
        n=self.g.compile('x @ w + b'); np.testing.assert_allclose(self.g.run(n,self.v),self.v['x']@self.v['w']+self.v['b'])
    def test_precedence(self): self.assertEqual(parse('a+b*c')[0],'+')
    def test_parentheses(self): self.assertEqual(parse('(a+b)*c')[0],'*')
    def test_associativity(self): self.assertEqual(parse('a@b@c')[1][0],'@')
    def test_bad_shapes(self):
        for s in ['x @ b','x + w','x * w']:
            with self.subTest(s=s),self.assertRaises(AxiomError): self.g.compile(s)
    def test_bad_syntax(self):
        for s in ['','x +','x / w','(x','x)','x w','x ** w','x.__class__']:
            with self.subTest(s=s),self.assertRaises(AxiomError): parse(s)
    def test_unknown(self):
        with self.assertRaises(AxiomError): self.g.compile('x + z')
    def test_dtype(self):
        v=dict(self.v,b=self.v['b'].astype('float32'))
        with self.assertRaises(AxiomError): Graph(v).compile('x@w+b')
    def test_runtime_shape(self):
        n=self.g.compile('x@w')
        with self.assertRaises(AxiomError): self.g.run(n,dict(self.v,x=np.ones((2,2))))
    def test_cse(self):
        n=self.g.compile('(x@w)*(x@w)'); self.assertIs(n.args[0],n.args[1]); _,cache=self.g.forward(n,self.v); self.assertEqual(len(cache),4)
    def test_gradients_finite_difference(self):
        n=self.g.compile('(x@w+b)*(x@w+b)'); seed=np.ones((4,3)); grads=self.g.gradients(n,self.v,seed)
        eps=1e-6
        for name in self.v:
            numeric=np.zeros_like(self.v[name])
            for idx in np.ndindex(numeric.shape):
                vp={k:v.copy() for k,v in self.v.items()}; vm={k:v.copy() for k,v in self.v.items()}; vp[name][idx]+=eps; vm[name][idx]-=eps
                numeric[idx]=(self.g.run(n,vp).sum()-self.g.run(n,vm).sum())/(2*eps)
            np.testing.assert_allclose(grads[name],numeric,rtol=1e-6,atol=1e-7)
    def test_seed_required(self):
        n=self.g.compile('x@w')
        with self.assertRaises(AxiomError): self.g.gradients(n,self.v)
    def test_seed_shape(self):
        n=self.g.compile('x@w')
        with self.assertRaises(AxiomError): self.g.gradients(n,self.v,np.ones((2,)))
    def test_random_differential(self):
        rng=np.random.default_rng(99)
        for m,k,n in [(1,1,1),(2,7,3),(9,2,8),(16,16,16)]:
            v={'a':rng.normal(size=(m,k)),'b':rng.normal(size=(k,n)),'c':rng.normal(size=(n,))}; g=Graph(v)
            np.testing.assert_allclose(g.run(g.compile('a@b+c'),v),v['a']@v['b']+v['c'])
    def test_repeated_input_gradient(self):
        v={'a':np.array([[2.]],dtype='float64')}; g=Graph(v); n=g.compile('a*a+a'); np.testing.assert_allclose(g.gradients(n,v)['a'],[[5.]])
    def test_scalar(self):
        v={'a':np.array(2.),'b':np.array(3.)}; g=Graph(v); n=g.compile('a*b'); self.assertEqual(g.gradients(n,v)['a'],3)

if __name__=='__main__': unittest.main(verbosity=2)
