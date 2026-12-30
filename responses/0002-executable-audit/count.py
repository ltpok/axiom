import sys
sys.path.insert(0,sys.argv[1]); import compiler as C
from axiom import Dim,TensorSpec
orig=C.Solver.resolve; count=0
def wrap(self,d):
 global count
 count+=1; return orig(self,d)
C.Solver.resolve=wrap
for n in (32,64,128,256):
 names=[f'x{i}' for i in range(n)]; specs={x:TensorSpec((Dim(x),)) for x in names}; count=0; C.Compiler(specs).compile('+'.join(names)); print(n,count)
