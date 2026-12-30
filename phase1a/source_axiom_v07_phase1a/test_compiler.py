import unittest, subprocess, tempfile, shutil, pathlib, ctypes
import numpy as np
from axiom import Dim, TensorSpec, AxiomError
from compiler import Compiler, Runtime
from native import emit_c

class CompilerTests(unittest.TestCase):
    def setUp(self): self.A=Dim('A'); self.B=Dim('B'); self.C=Dim('C')
    def test_matmul_unification(self):
        p=Compiler({'x':TensorSpec((self.A,self.B)),'w':TensorSpec((self.C,3))}).compile('x @ w')
        x=np.ones((2,4)); w=np.ones((4,3)); np.testing.assert_array_equal(Runtime().run(p,{'x':x,'w':w}),x@w)
        with self.assertRaises(AxiomError): Runtime().run(p,{'x':x,'w':np.ones((5,3))})
    def test_symbolic_broadcast(self):
        p=Compiler({'x':TensorSpec((self.A,)),'y':TensorSpec((self.B,))}).compile('x+y')
        for a,b in [(3,1),(1,3),(3,3),(0,1),(1,0),(0,0)]:
            x=np.ones(a); y=np.ones(b); np.testing.assert_array_equal(Runtime().run(p,{'x':x,'y':y}),x+y)
        with self.assertRaises(AxiomError): Runtime().run(p,{'x':np.ones(2),'y':np.ones(3)})
    def test_static_conflict(self):
        with self.assertRaises(AxiomError): Compiler({'x':TensorSpec((2,)),'y':TensorSpec((3,))}).compile('x+y')
    def test_cse(self):
        p=Compiler({'x':TensorSpec((2,2))}).compile('(x+x)*(x+x)'); self.assertEqual(len(p.code),3)
    def test_missing_and_dtype(self):
        p=Compiler({'x':TensorSpec((2,))}).compile('x+x')
        for v in ({},{'x':np.ones(2,dtype=np.float32)}):
            with self.assertRaises(AxiomError): Runtime().run(p,v)
    def test_unused_input(self):
        p=Compiler({'x':TensorSpec((2,)),'unused':TensorSpec((5,))}).compile('x+x')
        Runtime().run(p,{'x':np.ones(2)})
    def test_ir_dump(self):
        p=Compiler({'x':TensorSpec((2,))}).compile('x*x'); self.assertIn('mul',p.dump())
    def test_symbolic_constant(self):
        p=Compiler({'x':TensorSpec((2,self.A)),'w':TensorSpec((4,3))}).compile('x @ w')
        self.assertEqual(p.code[0].shape,(2,4))
    def test_rank_error(self):
        with self.assertRaises(AxiomError): Compiler({'x':TensorSpec((2,))}).compile('x @ x')
    def test_native_reject_dynamic(self):
        p=Compiler({'x':TensorSpec((self.A,2))}).compile('x+x')
        with self.assertRaises(AxiomError): emit_c(p)
    @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
    def test_native_matmul(self):
        specs={'x':TensorSpec((2,3)),'w':TensorSpec((3,2))}; p=Compiler(specs).compile('(x @ w)*(x @ w)')
        x=np.arange(6,dtype=np.float64).reshape(2,3); w=np.arange(6,dtype=np.float64).reshape(3,2)
        with tempfile.TemporaryDirectory() as td:
            src=pathlib.Path(td)/'kernel.c'; lib=pathlib.Path(td)/'kernel.so'; src.write_text(emit_c(p))
            subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC',str(src),'-o',str(lib)],check=True,capture_output=True)
            f=ctypes.CDLL(str(lib)).axiom_run; ptr=ctypes.POINTER(ctypes.c_double); arr=ptr*len(p.code)
            inputs=arr(*[np.ascontiguousarray(v).ctypes.data_as(ptr) for v in (x,w)])
            buffers=[np.empty(i.shape,dtype=np.float64) for i in p.code]; outputs=arr(*[v.ctypes.data_as(ptr) for v in buffers]); f(inputs,outputs)
            np.testing.assert_allclose(buffers[p.output],(x@w)*(x@w))

if __name__=='__main__': unittest.main()
