import unittest,json
from axiom import TensorSpec
from compiler import Compiler
from native import emit_c
from structured import compile_graph,StructuredError
from compact import compile_compact,load_compact

class CompactTests(unittest.TestCase):
 def setUp(self): self.spec={n:TensorSpec((2,2)) for n in ('x','w','b')}
 def test_three_way(self):
  t=Compiler(self.spec).compile('x @ w + b')
  j=compile_graph(json.dumps({'inputs':list(self.spec),'nodes':[['matmul',0,1],['add',3,2]],'output':4}),self.spec)
  c=compile_compact('M01 A32',self.spec)
  for p in (j,c):
   self.assertEqual(p.dump(),t.dump()); self.assertEqual(p.output,t.output); self.assertEqual(emit_c(p),emit_c(t))
 def test_mul(self): self.assertEqual(compile_compact('P01',self.spec).dump(),Compiler(self.spec).compile('x*w').dump())
 def test_explicit_output(self): self.assertEqual(compile_compact('M01 A32 O3',self.spec).output,2)
 def test_multidigit(self):
  s={str(i):TensorSpec((2,2)) for i in range(11)}
  self.assertEqual(load_compact('A0{10} A{11}1',s)['output'],12)
 def test_invalid(self):
  for src in ('','M09','M01 A99','M01 O9','M01 O3 A32','Z01','M{01}2','M01 O3 O3'):
   with self.subTest(src=src),self.assertRaises(StructuredError): compile_compact(src,self.spec)
 def test_whitespace(self): self.assertEqual(compile_compact(' M01\n A32 ',self.spec).output,4)
 def test_limit(self):
  with self.assertRaises(StructuredError): load_compact('A00 '*513,self.spec)
if __name__=='__main__': unittest.main()
