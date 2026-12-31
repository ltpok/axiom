"""Typed tensor IR, shape constraints, and a NumPy reference runtime."""
from dataclasses import dataclass
import numpy as np
from axiom import Dim, TensorSpec, AxiomError, parse

@dataclass(frozen=True)
class Broadcast:
    left: object
    right: object
    # Same value as the dataclass-generated hash, computed once: children already cache theirs,
    # so hashing a deep term is O(1) instead of O(depth).
    def __post_init__(self): object.__setattr__(self,'_hash',hash((self.left,self.right)))
    def __hash__(self): return self._hash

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
        self._guard_seen = set()  # broadcast guards already recorded (audit 0001 finding)
        self._terms = {}   # hash-consing: (left,right) -> the one Broadcast object for that term
        self._memo = {}    # interned Broadcast term -> resolved form under the current equalities
        self._in_term = {} # root Dim -> True if some interned term has a leaf in its class
    def root(self, d):
        self.parent.setdefault(d,d)
        if self.parent[d]!=d: self.parent[d]=self.root(self.parent[d])
        return self.parent[d]
    def resolve(self,d):
        # Pure: substitutes learned equalities and folds nested broadcasts, never records guards.
        # Every Broadcast term was created by broadcast(), which recorded its guard exactly once.
        if isinstance(d,Broadcast):
            interned=self._terms.get((d.left,d.right)) is d
            if interned and d in self._memo: return self._memo[d]
            r=self._fold(self.resolve(d.left),self.resolve(d.right))
            if interned:
                self._memo[d]=r
                if isinstance(r,Broadcast): self._memo[r]=r  # resolve is idempotent
            return r
        if not isinstance(d,Dim): return d
        r=self.root(d); return self.constant.get(r,r)
    def _intern(self,a,b):
        key=(a,b); t=self._terms.get(key)
        if t is None:
            t=self._terms[key]=Broadcast(a,b)
            for leaf in key:
                if isinstance(leaf,Dim): self._in_term[self.root(leaf)]=True
        return t
    def _fold(self,a,b):
        # Broadcast rule on already-resolved operands; raises on static contradiction.
        if a==b: return a
        if a==1: return b
        if b==1: return a
        if isinstance(a,int) and isinstance(b,int): raise AxiomError(f'Incompatible broadcast: {a}, {b}')
        return self._intern(a,b)
    def _changed(self,r):
        # The resolution of dims in class r just changed; memoized terms are stale only if one has a leaf there.
        if self._in_term.get(r): self._memo.clear()
    def equal(self,a,b):
        a,b=self.resolve(a),self.resolve(b)
        if a==b: return
        if isinstance(a,Broadcast) or isinstance(b,Broadcast):
            self.guards.append(Guard('equal',a,b)); return
        if isinstance(a,int) and isinstance(b,int): raise AxiomError(f'Shape contradiction: {a} != {b}')
        if isinstance(b,Dim): a,b=b,a
        ra=self.root(a)
        if isinstance(b,int): self._changed(ra); self.constant[ra]=b
        else:
            rb=self.root(b)
            self._changed(rb)
            self.parent[rb]=ra
            if self._in_term.pop(rb,False): self._in_term[ra]=True
    def broadcast(self,a,b):
        a,b=self.resolve(a),self.resolve(b)
        result=self._fold(a,b)
        if result==Broadcast(a,b):
            g=Guard('broadcast',a,b)
            if g not in self._guard_seen:  # same unresolved pair seen before: its guard is already recorded
                self._guard_seen.add(g); self.guards.append(g)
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
        # Calls _compile_nodes directly (not compile_tree) so the Python stack depth per text nesting level, and hence
        # the nesting limit boundary, stays exactly as in Phase 2.
        return self._compile_nodes(*_flatten_tree(parse(source)))
    def compile_tree(self,tree):
        # Nested-tuple trees (text parser, structured.load_graph, direct callers). Phase 2.1: the tree is first flattened
        # iteratively by object identity into value-indexed nodes, then lowered by compile_nodes' path. The old tuple-keyed
        # cache hashed whole subtrees: exponential on shared DAG trees and a CPython segfault (C-stack overflow in
        # tuple hash) beyond ~10^5 depth. Lowering order and structural CSE are unchanged (_Lowering keys).
        names,nodes,output=_flatten_tree(tree)
        try: return self._compile_nodes(names,nodes,output)
        except RecursionError as e: raise AxiomError('Expression nesting limit exceeded') from e
    def compile_nodes(self,names,nodes,output):
        # Public entry: validates its arguments (Phase 2.1). The JSON/compact frontends validate first and call _compile_nodes.
        _check_nodes(names,nodes,output)
        try: return self._compile_nodes(names,nodes,output)
        except RecursionError as e: raise AxiomError('Expression nesting limit exceeded') from e
    def _compile_nodes(self,names,nodes,output):
        # Graph frontends (JSON/compact): value v < len(names) is input names[v]; value len(names)+k is nodes[k]=(op,a,b)
        # with a,b earlier values. Lowered by value index, so a shared node is visited once and no tuple tree is built.
        # Same depth-first left-then-right order as compile_tree, and the same structural CSE via _Lowering keys.
        low=_Lowering(self.inputs); n=len(names); memo={}
        def lower(v):
            if v in memo: return memo[v]
            if v<n: ins=low.input(names[v])
            else:
                op,a,b=nodes[v-n]; x=lower(a); y=lower(b); ins=low.op(op,x,y)
            memo[v]=ins; return ins
        return low.finish(lower(output))

_SYMS=('+','*','@')

def _is_index(v): return type(v) is int  # bool is rejected (True would alias value 1)

def _check_nodes(names,nodes,output):
    """Argument contract of Compiler.compile_nodes; raises AxiomError instead of raw IndexError/KeyError/cycles."""
    if type(names) not in (list,tuple) or any(type(x) is not str for x in names):
        raise AxiomError('compile_nodes: names must be a list of input names')
    if len(set(names))!=len(names): raise AxiomError('compile_nodes: duplicate input name')
    if type(nodes) not in (list,tuple): raise AxiomError('compile_nodes: nodes must be a list')
    count=len(names)
    for k,node in enumerate(nodes):
        if type(node) not in (list,tuple) or len(node)!=3 or node[0] not in _SYMS:
            raise AxiomError(f'compile_nodes: node {k}: expected (+|*|@, left, right)')
        if not all(_is_index(r) and 0<=r<count for r in node[1:]):
            raise AxiomError(f'compile_nodes: node {k}: operands must reference earlier values')
        count+=1
    if not _is_index(output) or not 0<=output<count:
        raise AxiomError('compile_nodes: output must reference an existing value')

def _flatten_tree(tree):
    """Iterative post-order walk (no recursion, no tuple hashing). Shared tuple objects are visited once (id memo).
    Returns (names, nodes, output) for _compile_nodes; malformed nodes raise AxiomError."""
    names=[]; name_ix={}; nodes=[]; vid={}; keep=[]
    def leaf(t):
        if type(t) is not tuple or not t: raise AxiomError('Invalid expression tree node')
        if t[0]=='name':
            if len(t)!=2 or type(t[1]) is not str: raise AxiomError('Invalid expression tree node')
            return True
        if t[0] in _SYMS and len(t)==3: return False
        raise AxiomError('Invalid expression tree node')
    stack=[(tree,False)]
    while stack:
        t,expanded=stack.pop()
        if id(t) in vid: continue
        if leaf(t):
            if t[1] not in name_ix: name_ix[t[1]]=len(names); names.append(t[1])
            vid[id(t)]=('n',name_ix[t[1]]); keep.append(t); continue
        if expanded:
            nodes.append((t[0],vid[id(t[1])],vid[id(t[2])])); vid[id(t)]=('o',len(nodes)-1); keep.append(t)
        else:
            stack.append((t,True)); stack.append((t[2],False)); stack.append((t[1],False))
    n=len(names)
    fix=lambda r: r[1] if r[0]=='n' else n+r[1]
    nodes=[(op,fix(a),fix(b)) for op,a,b in nodes]
    return names,nodes,fix(vid[id(tree)])

class _Lowering:
    """Emits IR for one compilation. Structural CSE key: ('name',input) or (op, left_instr_id, right_instr_id).
    Two subtrees are structurally equal iff they lower to the same instruction (induction), so this key gives the same
    sharing as hashing the whole subtree, in O(1) per node."""
    def __init__(self,inputs):
        self.inputs=inputs; self.solver=Solver(); self.code=[]; self.cache={}
    def input(self,name):
        key=('name',name)
        if key in self.cache: return self.cache[key]
        if name not in self.inputs: raise AxiomError(f'Unknown input: {name}')
        spec=self.inputs[name]
        return self._add(key,Instruction(len(self.code),'input',(),spec.shape,str(np.dtype(spec.dtype)),name))
    def op(self,sym,a,b):
        key=(sym,a.id,b.id)
        if key in self.cache: return self.cache[key]
        solver=self.solver; op={'+':'add','*':'mul','@':'matmul'}[sym]
        if a.dtype!=b.dtype: raise AxiomError('Implicit dtype conversion is not supported')
        if op=='matmul':
            if len(a.shape)!=2 or len(b.shape)!=2: raise AxiomError('Matmul requires rank 2')
            solver.equal(a.shape[1],b.shape[0]); shape=(a.shape[0],b.shape[1])
        else:
            n=max(len(a.shape),len(b.shape)); x=(1,)*(n-len(a.shape))+a.shape; y=(1,)*(n-len(b.shape))+b.shape
            shape=tuple(solver.broadcast(u,v) for u,v in zip(x,y))
        return self._add(key,Instruction(len(self.code),op,(a.id,b.id),shape,a.dtype))
    def _add(self,key,ins):
        self.code.append(ins); self.cache[key]=ins; return ins
    def finish(self,out):
        solver=self.solver; code=self.code
        # Resolve equalities learned after earlier instructions were emitted.
        final=[Instruction(i.id,i.op,i.args,tuple(solver.resolve(d) for d in i.shape),i.dtype,i.name) for i in code]
        guards=[]; seen=set()
        for g in tuple(solver.guards):  # snapshot; resolve() is pure, the list is not modified here
            r=Guard(g.kind,solver.resolve(g.left),solver.resolve(g.right))
            if r not in seen: seen.add(r); guards.append(r)  # order-preserving dedup of identical checks
        return Program(self.inputs,final,out.id,guards)

class Runtime:
    def run(self,p,values):
        env={}; bindings={}; memo={}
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
            if d in memo: return memo[d]  # per-run memo: shared subterms evaluated once
            a,b=dim(d.left),dim(d.right)
            if a!=b and a!=1 and b!=1: raise AxiomError(f'Broadcast guard failed: {a}, {b}')
            memo[d]=b if a==1 else a; return memo[d]
        for g in p.guards:
            a,b=dim(g.left),dim(g.right)
            if g.kind=='equal' and a!=b: raise AxiomError(f'Equality guard failed: {a}, {b}')
            if g.kind=='broadcast' and a!=b and a!=1 and b!=1: raise AxiomError(f'Broadcast guard failed: {a}, {b}')
        for i in p.code:
            if i.op!='input': env[i.id]={'add':np.add,'mul':np.multiply,'matmul':np.matmul}[i.op](*(env[j] for j in i.args))
            if env[i.id].shape!=tuple(dim(d) for d in i.shape): raise AxiomError(f'IR shape mismatch at %{i.id}')
        return env[p.output]
