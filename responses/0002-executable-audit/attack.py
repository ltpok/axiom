import sys
print(sys.path[0],sys.argv)
sys.path.insert(0,sys.argv[1])
from compiler import *
from axiom import Dim, TensorSpec, AxiomError
s=Solver(); a,b=Dim('A'),Dim('B'); t=s.broadcast(a,b); before=list(s.guards); assert s.resolve(t)==t and s.guards==before
s.broadcast(a,b); assert len(s.guards)==1
s.equal(a,1); assert s.resolve(t)==b
# non-interned and nested external terms
u=Broadcast(a,Broadcast(b,1)); assert s.resolve(u)==b
s=Solver(); a,b,c=map(Dim,'ABC'); t=s.broadcast(a,b); assert s.resolve(t)==t; s.equal(b,c); assert s.resolve(t)==Broadcast(a,c); s.equal(c,1); assert s.resolve(t)==a
# order and duplicate reverse pair semantics
s=Solver(); s.broadcast(a,b); s.broadcast(b,a); assert len(s.guards)==2
print('targeted purity, duplicate, external, invalidation, reversed operands OK')
