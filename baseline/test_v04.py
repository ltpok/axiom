import unittest
import numpy as np
from axiom import Graph,Dim,TensorSpec,AxiomError,BroadcastDim

class MilestoneTests(unittest.TestCase):
    def test_symbolic_equality_guard(self):
        A,B=Dim('A'),Dim('B'); g=Graph({'x':TensorSpec((2,A)),'y':TensorSpec((B,3))});n=g.compile('x@y')
        np.testing.assert_array_equal(g.run(n,{'x':np.ones((2,4)),'y':np.ones((4,3))}),np.full((2,3),4))
        with self.assertRaises(AxiomError):g.run(n,{'x':np.ones((2,4)),'y':np.ones((5,3))})
    def test_static_binding_guard(self):
        A=Dim('A');g=Graph({'x':TensorSpec((2,A)),'y':TensorSpec((4,3))});n=g.compile('x@y')
        with self.assertRaises(AxiomError):g.run(n,{'x':np.ones((2,5)),'y':np.ones((4,3))})
    def test_broadcast_symbolic(self):
        A,B=Dim('A'),Dim('B');g=Graph({'x':TensorSpec((A,)),'y':TensorSpec((B,))});n=g.compile('x+y')
        self.assertIsInstance(n.shape[0],BroadcastDim)
        for a,b in [(1,4),(4,1),(4,4),(0,1)]:
            v={'x':np.ones(a),'y':np.ones(b)};np.testing.assert_array_equal(g.run(n,v),v['x']+v['y'])
        with self.assertRaises(AxiomError):g.run(n,{'x':np.ones(3),'y':np.ones(4)})
    def test_chained_broadcast(self):
        A,B,C=map(Dim,'ABC');g=Graph({k:TensorSpec((d,)) for k,d in zip('xyz',(A,B,C))});n=g.compile('(x+y)*z')
        v={'x':np.ones(1),'y':np.ones(4),'z':np.ones(4)};np.testing.assert_array_equal(g.run(n,v),(v['x']+v['y'])*v['z'])
        with self.assertRaises(AxiomError):g.run(n,dict(v,z=np.ones(2)))
    def test_plan_topology(self):
        g=Graph({'x':TensorSpec((2,2))});n=g.compile('(x*x)+(x*x)');p=g.plans[n]
        self.assertIs(n.args[0],n.args[1]);self.assertEqual(len(p.nodes),3)
        for node in p.nodes:
            for arg in node.args:self.assertLess(p.nodes.index(arg),p.nodes.index(node))
    def test_foreign_node(self):
        a=Graph({'x':TensorSpec((1,))});b=Graph({'x':TensorSpec((1,))});n=a.compile('x')
        with self.assertRaises(AxiomError):b.run(n,{'x':np.ones(1)})
    def test_random_broadcast_differential(self):
        rng=np.random.default_rng(5);A,B=Dim('A'),Dim('B');g=Graph({'x':TensorSpec((A,)),'y':TensorSpec((B,))});n=g.compile('x*y')
        for a,b in [(1,i) for i in range(8)]+[(i,1) for i in range(8)]+[(i,i) for i in range(8)]:
            v={'x':rng.normal(size=a),'y':rng.normal(size=b)};np.testing.assert_allclose(g.run(n,v),v['x']*v['y'])
    def test_gradient_broadcast_dynamic(self):
        A,B=Dim('A'),Dim('B');g=Graph({'x':TensorSpec((A,)),'y':TensorSpec((B,))});n=g.compile('x*y')
        v={'x':np.array([2.]),'y':np.array([1.,3.,5.])};grad=g.gradients(n,v,np.ones(3))
        np.testing.assert_array_equal(grad['x'],[9.]);np.testing.assert_array_equal(grad['y'],[2.,2.,2.])
