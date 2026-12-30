"""Typed tensor IR, shape constraints, and a NumPy reference runtime."""
from dataclasses import dataclass
import numpy as np
from axiom import Dim, TensorSpec, AxiomError, parse

@dataclass(frozen=True)
class Broadcast:
    left: object
    right: object

@dataclass(frozen=True)
class Guard:
    kind: str
    left: object
    right: object

@dataclass(frozen=True)
class Instruction:
    id: int
    op: str
    args: tuple
    shape: tuple
    dtype: str
    name: str = ''

class Solver:
    def __init__(self):
        self.parent = {}
        self.constant = {}
        self.guards = []
    def root(self, d):
        self.parent.setdefault(d,d)
        if self.parent[d]!=d: self.parent[d]=self.root(self.parent[d])
        return self.parent[d]
    def resolve(self,d):
        # Pure: substitutes learned equalities and folds nested broadcasts, never records guards.
        # Every Broadcast term was created by broadcast(), which recorded its guard exactly once.
        if isinstance(d,Broadcast): return self._fold(self.resolve(d.left),self.resolve(d.right))
        if not isinstance(d,Dim): return d
        r=self.root(d); return self.constant.get(r,r)
    @staticmethod
    def _fold(a,b):
        # Broadcast rule on already-resolved operands; raises on static contradiction.
        if a==b: return a
        if a==1: return b
        if b==1: return a
        if isinstance(a,int) and isinstance(b,int): raise AxiomError(f'Incompatible broadcast: {a}, {b}')
        return Broadcast(a,b)
    def equal(self,a,b):
        a,b=self.resolve(a),self.resolve(b)
        if a==b: return
        if isinstance(a,Broadcast) or isinstance(b,Broadcast):
            self.guards.append(Guard('equal',a,b)); return
        if isinstance(a,int) and isinstance(b,int): raise AxiomError(f'Shape contradiction: {a} != {b}')
        if isinstance(b,Dim): a,b=b,a
        ra=self.root(a)
        if isinstance(b,int): self.constant[ra]=b
        else:
            rb=self.root(b)
            self.parent[rb]=ra
    def broadcast(self,a,b):
        a,b=self.resolve(a),self.resolve(b)
        result=self._fold(a,b)
        if result==Broadcast(a,b): self.guards.append(Guard('broadcast',a,b))  # only a newly created term needs a guard
        return result

class Program:
    def __init__(self,inputs,code,output,guards):
        self.inputs=dict(inputs); self.input_order=tuple(inputs); self.code=tuple(code); self.output=output; self.guards=tuple(guards)
    def dump(self):
        return '\n'.join(f'%{i.id} = {i.op} {i.args} : {i.dtype}{i.shape}' for i in self.code)

class Compiler:
    def __init__(self,inputs): self.inputs=dict(inputs)
    def compile(self,source):
        try: return self._compile(source)
        except RecursionError as e: raise AxiomError('Expression nesting limit exceeded') from e
    def _compile(self,source):
        return self.compile_tree(parse(source))
    def compile_tree(self,tree):
        solver=Solver(); code=[]; cache={}
        def lower(t):
            if t in cache: return cache[t]
            if t[0]=='name':
                if t[1] not in self.inputs: raise AxiomError(f'Unknown input: {t[1]}')
                spec=self.inputs[t[1]]
                ins=Instruction(len(code),'input',(),spec.shape,str(np.dtype(spec.dtype)),t[1])
            else:
                a,b=lower(t[1]),lower(t[2]); op={'+':'add','*':'mul','@':'matmul'}[t[0]]
                if a.dtype!=b.dtype: raise AxiomError('Implicit dtype conversion is not supported')
                if op=='matmul':
                    if len(a.shape)!=2 or len(b.shape)!=2: raise AxiomError('Matmul requires rank 2')
                    solver.equal(a.shape[1],b.shape[0]); shape=(a.shape[0],b.shape[1])
                else:
                    n=max(len(a.shape),len(b.shape)); x=(1,)*(n-len(a.shape))+a.shape; y=(1,)*(n-len(b.shape))+b.shape
                    shape=tuple(solver.broadcast(u,v) for u,v in zip(x,y))
                ins=Instruction(len(code),op,(a.id,b.id),shape,a.dtype)
            code.append(ins); cache[t]=ins; return ins
        out=lower(tree)
        # Resolve equalities learned after earlier instructions were emitted.
        final=[Instruction(i.id,i.op,i.args,tuple(solver.resolve(d) for d in i.shape),i.dtype,i.name) for i in code]
        guards=[]; seen=set()
        for g in tuple(solver.guards):  # snapshot; resolve() is pure, the list is not modified here
            r=Guard(g.kind,solver.resolve(g.left),solver.resolve(g.right))
            if r not in seen: seen.add(r); guards.append(r)  # order-preserving dedup of identical checks
        return Program(self.inputs,final,out.id,guards)

class Runtime:
    def run(self,p,values):
        env={}; bindings={}
        for i in p.code:
            if i.op!='input': continue
            if i.name not in values: raise AxiomError(f'Missing input: {i.name}')
            v=values[i.name]
            if type(v) is not np.ndarray or str(v.dtype)!=i.dtype or v.ndim!=len(i.shape): raise AxiomError(f'Input mismatch: {i.name}')
            env[i.id]=v
            for d,n in zip(i.shape,v.shape):
                if isinstance(d,Dim):
                    if d in bindings and bindings[d]!=n: raise AxiomError(f'Dimension {d}: {bindings[d]} != {n}')
                    bindings[d]=n
                elif isinstance(d,int) and d!=n: raise AxiomError(f'Input shape mismatch: {i.name}')
        def dim(d):
            if isinstance(d,int): return d
            if isinstance(d,Dim): return bindings[d]
            a,b=dim(d.left),dim(d.right)
            if a!=b and a!=1 and b!=1: raise AxiomError(f'Broadcast guard failed: {a}, {b}')
            return b if a==1 else a
        for g in p.guards:
            a,b=dim(g.left),dim(g.right)
            if g.kind=='equal' and a!=b: raise AxiomError(f'Equality guard failed: {a}, {b}')
            if g.kind=='broadcast' and a!=b and a!=1 and b!=1: raise AxiomError(f'Broadcast guard failed: {a}, {b}')
        for i in p.code:
            if i.op!='input': env[i.id]={'add':np.add,'mul':np.multiply,'matmul':np.matmul}[i.op](*(env[j] for j in i.args))
            if env[i.id].shape!=tuple(dim(d) for d in i.shape): raise AxiomError(f'IR shape mismatch at %{i.id}')
        return env[p.output]
