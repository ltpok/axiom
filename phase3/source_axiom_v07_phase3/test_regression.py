import unittest, ctypes, tempfile, pathlib, subprocess, shutil
import numpy as np
from axiom import Graph, Dim, TensorSpec, AxiomError
from compiler import Compiler, Runtime
from native import emit_c

class Regression(unittest.TestCase):
    def test_f1(self):
        A,B=Dim('A'),Dim('B')
        specs={'x':TensorSpec((1,A)),'y':TensorSpec((1,B)),'s':TensorSpec((3,1)),'t':TensorSpec((4,1))}
        for api in (Graph,Compiler):
            with self.assertRaises(AxiomError): api(specs).compile('(x+y)+(x@s)*(y@t)')
    def test_f1b(self):
        A,B=Dim('A'),Dim('B')
        specs={'x':TensorSpec((4,A)),'y':TensorSpec((4,B)),'s':TensorSpec((4,4)),'t':TensorSpec((4,4))}
        p=Compiler(specs).compile('(x+y)+(x@s)*(y@t)')
        self.assertEqual(p.code[2].shape,(4,4))
        self.assertTrue(emit_c(p))
    @unittest.skipUnless(shutil.which('cc'),'C compiler unavailable')
    def test_f2_native_abi(self):
        specs={'x':TensorSpec((2,2)),'w':TensorSpec((2,2))}
        p=Compiler(specs).compile('w@x'); self.assertEqual(p.input_order,('x','w'))
        x=np.array([[1.,2.],[3.,5.]]);w=np.array([[7.,11.],[13.,17.]])
        with tempfile.TemporaryDirectory() as td:
            src=pathlib.Path(td)/'k.c';lib=pathlib.Path(td)/'k.so';src.write_text(emit_c(p))
            subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC',str(src),'-o',str(lib)],check=True,capture_output=True)
            ptr=ctypes.POINTER(ctypes.c_double);arr=ptr*len(p.code)
            f=ctypes.CDLL(str(lib)).axiom_run;f.argtypes=[ctypes.POINTER(ptr),ctypes.POINTER(ptr)];f.restype=None
            inp=arr(*[v.ctypes.data_as(ptr) for v in (x,w)])
            bufs=[np.empty(i.shape) for i in p.code];out=arr(*[v.ctypes.data_as(ptr) for v in bufs]);f(inp,out)
            np.testing.assert_array_equal(bufs[p.output],w@x)
    def test_f3(self):
        specs={'x':TensorSpec((1,))}
        for n in (500,1000,1500):
            for api in (Graph,Compiler):
                try: api(specs).compile('+'.join(['x']*n))
                except AxiomError: pass
                except RecursionError: self.fail('raw RecursionError')
    def test_f4(self):
        g=Graph({'x':TensorSpec((2,))});n=g.compile('x*x')
        with self.assertRaises(AxiomError):g.gradients(n,{'x':np.ones(2)},[1.,1.])
        with self.assertRaises(AxiomError):g.run(n,{'x':np.matrix([[1.,2.]])})
        p=Compiler({'x':TensorSpec((1,2))}).compile('x+x')
        with self.assertRaises(AxiomError):Runtime().run(p,{'x':np.matrix([[1.,2.]])})
    def test_f1_valid_dynamic(self):
        A,B=Dim('A'),Dim('B');specs={'x':TensorSpec((A,)),'y':TensorSpec((B,))}
        for a,b in ((1,4),(4,1),(4,4),(0,1)):
            v={'x':np.ones(a),'y':np.ones(b)}
            for api in (Graph,Compiler):
                obj=api(specs);p=obj.compile('x+y');out=obj.run(p,v) if api is Graph else Runtime().run(p,v)
                np.testing.assert_array_equal(out,v['x']+v['y'])
if __name__=='__main__':unittest.main()
