"""Compact graph v0.1: ordered external inputs, postfix SSA-like operations."""
import re
from structured import StructuredError, compile_graph
from compiler import Compiler
from structured import OPS as GRAPH_OPS
import json
OPS={'M':'matmul','A':'add','P':'mul'}
# Single decimal digit or braced decimal for references >= 10.
REF=r'(?:[0-9]|\{(?:[1-9][0-9]+)\})'
TOKEN=re.compile(rf'([MAP])({REF})({REF})|O({REF})')
MAX_BYTES=1_000_000
MAX_NODES=512

def load_compact(source, inputs):
    try: size=len(source.encode('utf-8')) if isinstance(source,str) else None
    except UnicodeEncodeError: size=None  # lone surrogate: not encodable UTF-8 text (audit 0005)
    if size is None or size>MAX_BYTES:
        raise StructuredError('INVALID_SOURCE','Expected bounded UTF-8 text')
    count=len(inputs); nodes=[]; output=None; pos=0
    while pos<len(source):
        if source[pos].isspace(): pos+=1; continue
        m=TOKEN.match(source,pos)
        if not m: raise StructuredError('INVALID_COMPACT',f'Invalid token at offset {pos}')
        if output is not None: raise StructuredError('TRAILING_DATA','No tokens after output')
        def ref(s): return int(s[1:-1] if s.startswith('{') else s)
        if m.group(4) is not None:
            output=ref(m.group(4))
            if output>=count: raise StructuredError('INVALID_OUTPUT','Unknown output reference')
        else:
            a,b=ref(m.group(2)),ref(m.group(3))
            if a>=count or b>=count: raise StructuredError('INVALID_REFERENCE','Operands must reference existing values')
            if len(nodes)>=MAX_NODES: raise StructuredError('INVALID_NODES','Node limit exceeded')
            nodes.append([OPS[m.group(1)],a,b]); count+=1
        pos=m.end()
    if output is None:
        if not nodes: raise StructuredError('INVALID_OUTPUT','Empty program')
        output=count-1
    return {'inputs':list(inputs),'nodes':nodes,'output':output}

def compile_compact(source,inputs):
    g=load_compact(source,inputs)
    ops=[(GRAPH_OPS[op],a,b) for op,a,b in g['nodes']]
    try: return Compiler(inputs)._compile_nodes(g['inputs'],ops,g['output'])
    except RecursionError as e: raise StructuredError('NESTING_LIMIT','Graph exceeds compiler nesting limit') from e
