import sys; sys.path.insert(0,sys.argv[1])
from compiler import Compiler; from axiom import TensorSpec, AxiomError
X={'x':TensorSpec((2,2))}
def ok(src):
    try: Compiler(X).compile(src); return True
    except AxiomError: return False
for kind,mk in [('chain',lambda d:'+'.join(['x']*(d+1))),('rparen',lambda d:'x+('*d+'x'+')'*d),('lparen',lambda d:'('*d+'x'+'+x)'*d)]:
    lo,hi=1,20000
    while lo<hi:
        m=(lo+hi+1)//2
        if ok(mk(m)): lo=m
        else: hi=m-1
    print(kind,'max depth compiling =',lo)
