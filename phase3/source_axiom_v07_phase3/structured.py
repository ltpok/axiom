"""Axiom Structured IR v0.1: strict JSON graph frontend, no code execution."""
import json
from axiom import AxiomError
from compiler import Compiler

OPS = {'add': '+', 'mul': '*', 'matmul': '@'}
MAX_BYTES = 1_000_000
MAX_NODES = 512

class StructuredError(AxiomError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

def fail(code, message):
    raise StructuredError(code, message)

def _load(source, inputs):
    """Validate; return (input names, nodes as (op_symbol, left, right), output value index). No tree is built."""
    # L2: the limit counts UTF-8 bytes for str too (as compact does); str that is not encodable UTF-8 (lone surrogate)
    # is rejected like other invalid source. bytes input is counted as given.
    if isinstance(source, str):
        try: size = len(source.encode('utf-8'))
        except UnicodeEncodeError: size = None
    else: size = len(source) if isinstance(source, bytes) else None
    if size is None or size > MAX_BYTES:
        fail('INVALID_SOURCE', 'JSON source must be text under the size limit')
    def pairs(items):
        d = {}
        for k,v in items:
            if k in d: fail('DUPLICATE_KEY', f'Duplicate key: {k}')
            d[k] = v
        return d
    try:
        g = json.loads(source, object_pairs_hook=pairs)
    except (ValueError, RecursionError) as e:
        fail('INVALID_JSON', str(e))
    if type(g) is not dict or set(g) != {'inputs','nodes','output'}:
        fail('INVALID_SCHEMA', 'Expected inputs, nodes, output')
    if type(g['inputs']) is not list or any(type(n) is not str for n in g['inputs']):
        fail('INVALID_INPUTS', 'inputs must be an array of names')
    if len(set(g['inputs'])) != len(g['inputs']) or set(g['inputs']) != set(inputs):
        fail('INPUT_MISMATCH', 'Declared graph inputs must match compiler inputs exactly')
    nodes = g['nodes']
    if type(nodes) is not list or len(nodes)>MAX_NODES:
        fail('INVALID_NODES', 'nodes must be an array within the node limit')
    count = len(g['inputs']); ops = []
    for i,node in enumerate(nodes):
        if type(node) is not list or len(node)!=3 or type(node[0]) is not str or node[0] not in OPS:
            fail('INVALID_NODE', f'Node {i}: expected [add|mul|matmul, left, right]')
        if any(type(r) is not int or r<0 or r>=count for r in node[1:]):
            fail('INVALID_REFERENCE', f'Node {i}: operands must reference earlier values')
        ops.append((OPS[node[0]], node[1], node[2])); count += 1
    out = g['output']
    if type(out) is not int or out<0 or out>=count:
        fail('INVALID_OUTPUT', 'output must reference an existing value')
    return g['inputs'], ops, out

def load_graph(source, inputs):
    # Public API kept: returns the nested-tuple tree (shares tuple objects; cheap to build, costly only if hashed).
    names, ops, out = _load(source, inputs)
    trees = [('name', n) for n in names]
    for op, a, b in ops: trees.append((op, trees[a], trees[b]))
    return trees[out]

def compile_graph(source, inputs):
    names, ops, out = _load(source, inputs)
    try:
        return Compiler(inputs)._compile_nodes(names, ops, out)
    except RecursionError as e:
        raise StructuredError('NESTING_LIMIT', 'Graph exceeds compiler nesting limit') from e
