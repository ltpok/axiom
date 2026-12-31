"""Reproduce audit 0005/0004 items on a source dir: python3 repro_before.py <dir>. Prints exception class per probe."""
import sys, json; sys.path.insert(0, sys.argv[1])
from compiler import Compiler, Runtime
from axiom import TensorSpec, Dim, AxiomError
import compact, structured
def probe(name, f):
    try: r = f(); print(f'{name}: OK {type(r).__name__}' + (f' output={r.output}' if hasattr(r,'output') else ''))
    except Exception as e: print(f'{name}: {type(e).__module__}.{type(e).__name__} code={getattr(e,"code",None)} msg={str(e)[:70]!r}')
X={'x':TensorSpec((2,2))}
probe('P1 load_compact lone high surrogate', lambda: compact.load_compact('\ud800', X))
probe('P1 load_compact lone low surrogate', lambda: compact.load_compact('\udc00', X))
probe('P1 compile_compact surrogate', lambda: compact.compile_compact('A00\ud800', X))
probe('P1 compile_graph surrogate str', lambda: structured.compile_graph('{"inputs":["x"],"nodes":[],"output":0}\ud800', X))
def chain(d):
    t=('name','x')
    for _ in range(d): t=('+',t,('name','x'))
    return t
for d in (256,512,1500,20000):
    probe(f'P2 compile_tree chain {d}', lambda d=d: Compiler(X).compile_tree(chain(d)))
probe('P2 compile_tree malformed op', lambda: Compiler(X).compile_tree(('-',('name','x'),('name','x'))))
probe('P2 compile_tree list node', lambda: Compiler(X).compile_tree(['name','x']))
probe('P3 compile_nodes output=-1', lambda: Compiler(X).compile_nodes(['x'],[('+',0,0)],-1))
probe('P3 compile_nodes output=5', lambda: Compiler(X).compile_nodes(['x'],[('+',0,0)],5))
probe('P3 compile_nodes forward ref', lambda: Compiler(X).compile_nodes(['x'],[('+',0,1)],1))
probe('P3 compile_nodes bad op', lambda: Compiler(X).compile_nodes(['x'],[('add',0,0)],1))
probe('P3 compile_nodes short node', lambda: Compiler(X).compile_nodes(['x'],[('+',0)],1))
probe('P3 compile_nodes bool ref', lambda: Compiler(X).compile_nodes(['x'],[('+',True,0)],1))
probe('P3 compile_nodes name not str', lambda: Compiler(X).compile_nodes([1],[('+',0,0)],1))
probe('P3 compile_nodes chain 512 direct', lambda: Compiler(X).compile_nodes(['x'],[('+',i,0) for i in range(512)],512))
probe('P3 compile_nodes chain 5000 direct', lambda: Compiler(X).compile_nodes(['x'],[('+',i,0) for i in range(5000)],5000))
S={'x':TensorSpec((Dim('A'),))}
probe('P5 compile_graph JSON chain 512 symbolic', lambda: structured.compile_graph(json.dumps({'inputs':['x'],'nodes':[['add',i,0] for i in range(512)],'output':512}), S))
probe('P5 compile_compact chain 512', lambda: compact.compile_compact(' '.join('A%s0'%(i if i<10 else '{%d}'%i) for i in range(512)), S))
probe('P5 compact explicit input-only output', lambda: compact.compile_compact('A00 O0', X))
probe('P5 JSON explicit input-only output', lambda: structured.compile_graph(json.dumps({'inputs':['x'],'nodes':[['add',0,0]],'output':0}), X))
