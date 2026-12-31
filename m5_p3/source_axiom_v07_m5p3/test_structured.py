import json, unittest
import numpy as np
from axiom import TensorSpec, AxiomError
from compiler import Compiler, Runtime
from native import emit_c
from structured import compile_graph, StructuredError

class StructuredTests(unittest.TestCase):
    def setUp(self):
        self.spec={'x':TensorSpec((2,2)), 'w':TensorSpec((2,2)), 'b':TensorSpec((2,2))}
        self.graph={'inputs':['x','w','b'],'nodes':[['matmul',0,1],['add',3,2]],'output':4}
    def compile(self,g): return compile_graph(json.dumps(g),self.spec)
    def test_parity(self):
        a=self.compile(self.graph); b=Compiler(self.spec).compile('x @ w + b')
        self.assertEqual(a.dump(),b.dump())
        self.assertEqual(emit_c(a),emit_c(b))
        x=np.array([[1.,2.],[3.,4.]]); w=np.eye(2); bias=np.ones((2,2))
        np.testing.assert_array_equal(Runtime().run(a,{'x':x,'w':w,'b':bias}),x@w+bias)
    def test_shared_node(self):
        g={'inputs':['x','w','b'],'nodes':[['add',0,1],['mul',3,3]],'output':4}
        p=self.compile(g); self.assertEqual(len(p.code),4); self.assertEqual(p.code[-1].args,(2,2))
    def test_invalid(self):
        for key,value,code in [('output',True,'INVALID_OUTPUT'),('output',99,'INVALID_OUTPUT'),('inputs',['x','x','b'],'INPUT_MISMATCH'),('nodes',[['add',0,4]],'INVALID_REFERENCE'),('nodes',[['relu',0,1]],'INVALID_NODE')]:
            g=dict(self.graph); g[key]=value
            with self.subTest(key=key,value=value):
                with self.assertRaises(StructuredError) as e: self.compile(g)
                self.assertEqual(e.exception.code,code)
    def test_duplicate_json_key(self):
        with self.assertRaises(StructuredError): compile_graph('{"inputs":[],"inputs":[],"nodes":[],"output":0}',{})
    def test_shape_error(self):
        specs=dict(self.spec); specs['w']=TensorSpec((3,2))
        with self.assertRaises(AxiomError): compile_graph(json.dumps(self.graph),specs)
    def test_output_input(self):
        g=dict(self.graph); g['output']=0
        p=self.compile(g); self.assertEqual(len(p.code),1)
