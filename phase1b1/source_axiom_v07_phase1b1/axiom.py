"""Axiom 0.4: typed tensor IR, symbolic guards, NumPy reference backend."""
import re
from dataclasses import dataclass
from types import MappingProxyType
import numpy as np

class AxiomError(Exception): pass

@dataclass(frozen=True)
class Dim:
    name: str
    def __post_init__(self):
        if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', self.name):
            raise AxiomError(f'Invalid dimension name: {self.name!r}')
    def __repr__(self): return self.name

@dataclass(frozen=True)
class BroadcastDim:
    left: object
    right: object
    def __repr__(self): return f'broadcast({self.left},{self.right})'

@dataclass(frozen=True)
class TensorSpec:
    shape: tuple
    dtype: str = 'float64'
    def __post_init__(self):
        object.__setattr__(self,'shape',tuple(self.shape))
        if any(not isinstance(d,Dim) and (type(d) is not int or d<0) for d in self.shape):
            raise AxiomError(f'Invalid shape: {self.shape}')
        try: object.__setattr__(self,'dtype',str(np.dtype(self.dtype)))
        except (TypeError,ValueError) as e: raise AxiomError(f'Invalid dtype: {self.dtype}') from e

@dataclass(frozen=True,eq=False)
class Node:
    op: str
    args: tuple
    shape: tuple
    dtype: str
    name: str = ''

@dataclass(frozen=True)
class Constraint:
    kind: str
    left: object
    right: object

class Solver:
    """Union-find for equality; broadcast disjunctions remain runtime guards."""
    def __init__(self): self.parent={}; self.value={}; self.constraints=[]
    def find(self,x):
        if isinstance(x,int): return x
        if x not in self.parent: self.parent[x]=x
        if self.parent[x]!=x: self.parent[x]=self.find(self.parent[x])
        return self.parent[x]
    def equal(self,a,b):
        if a==b: return
        if not isinstance(a,int) or not isinstance(b,int): self.constraints.append(Constraint('eq',a,b))
        if isinstance(a,int) and isinstance(b,int): raise AxiomError(f'Incompatible dimensions: {a} != {b}')
        if isinstance(a,BroadcastDim) or isinstance(b,BroadcastDim):
            return
        if isinstance(a,int): a,b=b,a
        a=self.find(a)
        if isinstance(b,int):
            if a in self.value and self.value[a]!=b: raise AxiomError(f'Incompatible dimensions: {self.value[a]} != {b}')
            self.value[a]=b; return
        b=self.find(b)
        if a==b:return
        if a in self.value and b in self.value and self.value[a]!=self.value[b]: raise AxiomError('Incompatible symbolic dimensions')
        self.parent[b]=a
        if b in self.value:self.value[a]=self.value[b]
    def resolve(self,d):
        if isinstance(d,int):return d
        if isinstance(d,BroadcastDim):return self.broadcast(self.resolve(d.left),self.resolve(d.right))
        root=self.find(d); return self.value.get(root,root)
    def broadcast(self,a,b):
        if a==b:return a
        if a==1:return b
        if b==1:return a
        if isinstance(a,int) and isinstance(b,int):raise AxiomError(f'Incompatible broadcast: {a}, {b}')
        c=Constraint('broadcast',a,b)
        if c not in self.constraints:self.constraints.append(c)
        return BroadcastDim(a,b)

def eval_dim(d,bindings):
    if isinstance(d,int):return d
    if isinstance(d,Dim):return bindings[d.name]
    a,b=eval_dim(d.left,bindings),eval_dim(d.right,bindings)
    if a==b:return a
    if a==1:return b
    if b==1:return a
    raise AxiomError(f'Runtime broadcast mismatch: {a}, {b}')

TOKEN=re.compile(r'\s*([A-Za-z_][A-Za-z_0-9]*|[@+*()])')
def parse(source):
    tokens=[]; pos=0
    while pos<len(source):
        if source[pos:].isspace():break
        m=TOKEN.match(source,pos)
        if not m:raise AxiomError(f'Unexpected character at {pos}: {source[pos]!r}')
        tokens.append(m.group(1));pos=m.end()
    i=0
    def expr(minprec=0):
        nonlocal i
        if i>=len(tokens):raise AxiomError('Expected operand')
        t=tokens[i];i+=1
        if t=='(':
            left=expr()
            if i>=len(tokens) or tokens[i]!=')':raise AxiomError('Expected closing parenthesis')
            i+=1
        elif re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',t):left=('name',t)
        else:raise AxiomError(f'Expected operand, got {t}')
        prec={'+':10,'@':20,'*':20}
        while i<len(tokens) and tokens[i] in prec and prec[tokens[i]]>=minprec:
            op=tokens[i];i+=1;left=(op,left,expr(prec[op]+1))
        return left
    try:tree=expr()
    except RecursionError as e:raise AxiomError('Expression nesting limit exceeded') from e
    if i!=len(tokens):raise AxiomError(f'Unexpected token: {tokens[i]}')
    return tree

@dataclass(frozen=True)
class Plan:
    output: Node
    inputs: object
    constraints: tuple
    nodes: tuple

class NumpyBackend:
    def evaluate(self,plan,values):
        bindings={}; cache={}
        # Preserve v0.3 API contract: validate all declared inputs.
        for name,n in plan.inputs.items():
            if name not in values:raise AxiomError(f'Missing input: {name}')
            v=values[name]
            if type(v) is not np.ndarray or v.ndim!=len(n.shape) or str(v.dtype)!=n.dtype:raise AxiomError(f'Input mismatch: {name}')
            for d,actual in zip(n.shape,v.shape):
                if isinstance(d,int):
                    if d!=actual:raise AxiomError(f'Input mismatch: {name}')
                elif d.name in bindings and bindings[d.name]!=actual:raise AxiomError(f'Dimension {d.name}: {bindings[d.name]} != {actual}')
                else:bindings[d.name]=actual
        for c in plan.constraints:
            if c.kind=='eq' and eval_dim(c.left,bindings)!=eval_dim(c.right,bindings):raise AxiomError(f'Runtime equality mismatch: {c.left} != {c.right}')
            if c.kind=='broadcast':eval_dim(BroadcastDim(c.left,c.right),bindings)
        for n in plan.nodes:
            if n.op=='input':v=values[n.name]
            else:
                a,b=(cache[x] for x in n.args)
                v={'matmul':np.matmul,'add':np.add,'mul':np.multiply}[n.op](a,b)
            expected=tuple(eval_dim(d,bindings) for d in n.shape)
            if v.shape!=expected:raise AxiomError(f'IR shape mismatch: {v.shape} != {expected}')
            cache[n]=v
        return cache[plan.output],cache

class Graph:
    def __init__(self,inputs,backend=None):
        self.inputs={k:Node('input',(),tuple(v.shape),str(v.dtype),k) for k,v in inputs.items()}
        self.backend=backend or NumpyBackend(); self.plans={}
    def compile(self,source):
        try: return self._compile(source)
        except RecursionError as e: raise AxiomError('Expression nesting limit exceeded') from e
    def _compile(self,source):
        solver=Solver(); cache={}
        def lower(t):
            if t[0]=='name':
                if t[1] not in self.inputs:raise AxiomError(f'Unknown input: {t[1]}')
                return self.inputs[t[1]]
            op={'+':'add','*':'mul','@':'matmul'}[t[0]];a,b=lower(t[1]),lower(t[2]);key=(op,a,b)
            if key in cache:return cache[key]
            if a.dtype!=b.dtype:raise AxiomError('Implicit dtype conversion is not supported')
            if op=='matmul':
                if len(a.shape)!=2 or len(b.shape)!=2:raise AxiomError('Matmul requires rank 2')
                solver.equal(a.shape[1],b.shape[0]);shape=(a.shape[0],b.shape[1])
            else:
                rank=max(len(a.shape),len(b.shape));aa=(1,)*(rank-len(a.shape))+a.shape;bb=(1,)*(rank-len(b.shape))+b.shape
                shape=tuple(solver.broadcast(x,y) for x,y in zip(aa,bb))
            n=Node(op,(a,b),shape,a.dtype);cache[key]=n;return n
        try:output=lower(parse(source))
        except RecursionError as e:raise AxiomError('Expression nesting limit exceeded') from e
        # Resolve static equalities for all reachable IR shapes.
        memo={}
        def normalize(n):
            if n in memo:return memo[n]
            args=tuple(normalize(a) for a in n.args)
            new=n if n.op=='input' else Node(n.op,args,tuple(solver.resolve(d) for d in n.shape),n.dtype,n.name)
            memo[n]=new;return new
        output=normalize(output); order=[];seen=set()
        def walk(n):
            if n in seen:return
            seen.add(n)
            for a in n.args:walk(a)
            order.append(n)
        walk(output)
        # Retain input identity for gradients and unused input validation.
        inputs={k:memo.get(n,n) for k,n in self.inputs.items()}
        constraints=tuple(Constraint(c.kind,solver.resolve(c.left),solver.resolve(c.right)) if c.kind=='broadcast' else c for c in solver.constraints)
        self.plans[output]=Plan(output,MappingProxyType(inputs),constraints,tuple(order));return output
    def forward(self,node,values):
        if node not in self.plans:raise AxiomError('Node was not compiled by this graph')
        return self.backend.evaluate(self.plans[node],values)
    def run(self,node,values):return self.forward(node,values)[0]
    def gradients(self,node,values,seed=None):
        out,vals=self.forward(node,values)
        if np.dtype(node.dtype).kind!='f':raise AxiomError('Gradients require floating point tensors')
        if seed is None:
            if out.size!=1:raise AxiomError('Non-scalar output requires explicit seed')
            seed=np.ones_like(out)
        if type(seed) is not np.ndarray: raise AxiomError('Seed must be a NumPy ndarray')
        if seed.shape!=out.shape or seed.dtype!=out.dtype:raise AxiomError('Seed shape/dtype mismatch')
        grads={node:seed}
        def unbroadcast(g,shape):
            while g.ndim>len(shape):g=g.sum(axis=0)
            for i,d in enumerate(shape):
                if d==1 and g.shape[i]!=1:g=g.sum(axis=i,keepdims=True)
            return g
        def accum(n,g):grads[n]=grads[n]+g if n in grads else g
        for n in reversed(self.plans[node].nodes):
            if n.op=='input':continue
            a,b=n.args;g=grads[n]
            if n.op=='add':ga,gb=g,g
            elif n.op=='mul':ga,gb=g*vals[b],g*vals[a]
            else:ga,gb=g@vals[b].T,vals[a].T@g
            accum(a,unbroadcast(ga,vals[a].shape));accum(b,unbroadcast(gb,vals[b].shape))
        return {name:grads[n] for name,n in self.plans[node].inputs.items() if n in grads}
