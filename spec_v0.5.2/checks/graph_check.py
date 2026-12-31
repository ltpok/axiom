# Graph JSON checker driven by the node table in GRAPH_IR.md (author-written, Bông).
# load_schema(path) reads the table of a spec folder, so the SAME converter can be validated
# against the 0.5 table (loose format) or the 0.5.1 table (typed format).
import json, re
KW = set('fn type let if else match for in fold test true false with io'.split())
PLAIN = {
    'lower': lambda v: isinstance(v, str) and re.fullmatch(r'[a-z_][A-Za-z0-9_]*', v) and v not in KW and v != '_',
    'Upper': lambda v: isinstance(v, str) and re.fullmatch(r'[A-Z][A-Za-z0-9]*', v),
    'binder': lambda v: v == '_' or PLAIN['lower'](v),
    'str': lambda v: isinstance(v, str),
    'digits': lambda v: isinstance(v, str) and re.fullmatch(r'0|[1-9][0-9]*', v),
    'float': lambda v: isinstance(v, str) and v not in ('inf', '-inf', 'nan') and repr(float(v)) == v,
    'bool': lambda v: isinstance(v, bool),
    'unop': lambda v: v in ('-', '!'),
    'binop': lambda v: v in '|| && == != < <= > >= + - ++ * / %'.split(),
}
class GErr(Exception):
    def __init__(s, code, msg): Exception.__init__(s, code + ' ' + msg); s.code = code
def load_schema(path):
    text = open(path, encoding='utf-8').read()
    cats, kinds, typed = {}, {}, 'fields (canonical order)' in text
    for line in text.splitlines():
        m = re.match(r'\| (\w+) \| (.*) \|$', line)
        if m and typed and m.group(1) not in ('Name', 'kind'):
            cats[m.group(1)] = re.findall(r'`(\w+)`|\b(Expr)\b', m.group(2))
        m = re.match(r'\| `(\w+)`(?: / `(\w+)`)? \| (.*) \|$', line)
        if not m: continue
        names, body = [m.group(1)] + ([m.group(2)] if m.group(2) else []), m.group(3)
        bodies = body.split(' / ') if m.group(2) and ' / ' in body else [body] * len(names)
        for n, body in zip(names, bodies): kinds[n] = parse_fields(body, typed)
    for c, v in cats.items(): cats[c] = [a or b for a, b in v]
    return {'kinds': kinds, 'cats': cats, 'typed': typed}

def parse_fields(body, typed):
        fields = []
        if typed:
            for f in re.findall(r'`([^`]+)`', body):
                fn, ty = [x.strip() for x in f.split(':')]
                arr, opt = ty.startswith('['), ty.endswith('?')
                ty = ty.strip('[]?')
                fields.append((fn, ty, arr, opt))
        else:  # 0.5 format: "`name`, → `type` (or null)"; children marked →, no kinds
            for part in body.split(', '):
                fm = re.search(r'`(\w+)`', part)
                if not fm: continue
                child = '→' in part
                fields.append((fm.group(1), 'ANY' if child else 'PLAINANY', child and fm.group(1) in
                               ('items', 'fields', 'variants', 'params', 'args', 'stmts', 'elems', 'arms'), 'or null' in part))
        return fields

def allowed(schema, ty):
    out = set()
    for t in ty.split('/'):
        if t in schema['cats']:
            for k in schema['cats'][t]: out |= allowed(schema, k) if k in schema['cats'] else {k}
        else: out.add(t)
    return out

def to_graph(ast, schema, version):
    nodes = []
    def walk(n):
        i = len(nodes); rec = {'id': i, 'kind': n['kind']}; nodes.append(rec)
        if n['kind'] not in schema['kinds']: raise GErr('AX-E0501', 'kind %s not in schema' % n['kind'])
        for fn, ty, arr, opt in schema['kinds'][n['kind']]:
            if fn not in n: raise GErr('AX-E0501', '%s.%s not in AST' % (n['kind'], fn))
            v = n[fn]
            if isinstance(v, list) and v and isinstance(v[0], dict): rec[fn] = [walk(x) for x in v]
            elif isinstance(v, list) and not v and ty not in PLAIN: rec[fn] = []
            elif isinstance(v, dict): rec[fn] = walk(v)
            else: rec[fn] = v
        extra = set(n) - {'kind'} - {f[0] for f in schema['kinds'][n['kind']]} - {'comments', 'trailing_comments'}
        if extra: raise GErr('AX-E0501', '%s has AST fields %s the schema lacks' % (n['kind'], sorted(extra)))
        for c in ('comments', 'trailing_comments'):
            if n.get(c): rec[c] = list(n[c])
        return i
    walk(ast)
    return {'axiom_graph': version, 'root': 0, 'nodes': nodes}

ANCHOR_LEAD = {'TypeRecord', 'TypeUnion', 'Fn', 'Test', 'Let', 'ExprStmt', 'Arm'}
ANCHOR_TRAIL = {'Program', 'Block', 'Match'}
def validate(doc, schema, version):
    """GRAPH_IR 0.5.1 §6 steps 1-4. Returns nothing or raises GErr."""
    if not isinstance(doc, dict) or set(doc) != {'axiom_graph', 'root', 'nodes'}: raise GErr('AX-E0501', 'document keys')
    if doc['axiom_graph'] != version: raise GErr('AX-E0503', str(doc['axiom_graph']))
    ids, byid = set(), {}
    for n in doc['nodes']:
        if not isinstance(n, dict) or not isinstance(n.get('id'), int) or isinstance(n.get('id'), bool) or not isinstance(n.get('kind'), str):
            raise GErr('AX-E0501', 'id/kind')
        if n['kind'] not in schema['kinds']: raise GErr('AX-E0501', 'unknown kind %s' % n['kind'])
        fields = schema['kinds'][n['kind']]
        keys = set(n) - {'id', 'kind', 'comments', 'trailing_comments'}
        if keys != {f[0] for f in fields}: raise GErr('AX-E0501', '%s fields %s' % (n['kind'], sorted(keys)))
        if not schema['typed'] and 'trailing_comments' in n: raise GErr('AX-E0501', 'trailing_comments not in this schema')
        if n['id'] in ids: raise GErr('AX-E0502', 'duplicate id')
        ids.add(n['id']); byid[n['id']] = n
    for n in doc['nodes']:
        for fn, ty, arr, opt in schema['kinds'][n['kind']]:
            v = n[fn]
            if ty in PLAIN or ty == 'PLAINANY':
                if ty in PLAIN and not PLAIN[ty](v): raise GErr('AX-E0501', '%s.%s plain %r' % (n['kind'], fn, v))
                continue
            refs = v if arr else [v]
            if arr and not isinstance(v, list): raise GErr('AX-E0501', '%s.%s not array' % (n['kind'], fn))
            for r in refs:
                if r is None and opt and not arr: continue
                if not isinstance(r, int) or isinstance(r, bool): raise GErr('AX-E0501', '%s.%s=%r' % (n['kind'], fn, r))
                if r not in byid: raise GErr('AX-E0502', 'missing id %d' % r)
                if ty != 'ANY' and byid[r]['kind'] not in allowed(schema, ty):
                    raise GErr('AX-E0501', '%s.%s child kind %s' % (n['kind'], fn, byid[r]['kind']))
        if schema['typed']:
            if n['kind'] == 'TNamed':
                for r in n['args']:
                    k = byid[r]['kind']
                    if n['name'] == 'Tensor' and k == 'TNamed' and not byid[r]['args']: raise GErr('AX-E0501', 'Tensor dim spelled as TNamed')
                    if n['name'] != 'Tensor' and k == 'TDimVar': raise GErr('AX-E0501', 'TDimVar outside Tensor')
            if n['kind'] == 'PLit' and byid[n['lit']]['kind'] == 'Unary':
                u = byid[n['lit']]
                if u['op'] != '-' or byid[u['operand']]['kind'] != 'Int': raise GErr('AX-E0501', 'PLit Unary')
            for c, ok in (('comments', None), ('trailing_comments', ANCHOR_TRAIL)):
                if c in n and not (isinstance(n[c], list) and all(isinstance(x, str) and '\n' not in x and '\r' not in x for x in n[c])):
                    raise GErr('AX-E0501', 'comment strings')
                if c == 'trailing_comments' and n.get(c) and n['kind'] not in ok: raise GErr('AX-E0501', 'trailing_comments on %s' % n['kind'])
    # tree check
    root = byid.get(doc['root'])
    if root is None or root['kind'] != 'Program': raise GErr('AX-E0502', 'root')
    seen = set()
    def walk(i, ctx):
        if i in seen: raise GErr('AX-E0502', 'node %d referenced twice' % i)
        seen.add(i); n = byid[i]
        if schema['typed'] and n.get('comments') and n['kind'] not in ANCHOR_LEAD and ctx != 'result':
            raise GErr('AX-E0501', 'comments on %s' % n['kind'])
        for fn, ty, arr, opt in schema['kinds'][n['kind']]:
            if ty in PLAIN or ty == 'PLAINANY': continue
            for r in (n[fn] if arr else [n[fn]]):
                if r is not None: walk(r, fn if n['kind'] == 'Block' else '')
    walk(doc['root'], '')
    if seen != ids: raise GErr('AX-E0502', 'unreachable nodes')

def from_graph(doc, schema):
    byid = {n['id']: n for n in doc['nodes']}
    def build(i):
        n = byid[i]; out = {'kind': n['kind']}
        for fn, ty, arr, opt in schema['kinds'][n['kind']]:
            v = n[fn]
            if ty in PLAIN or ty == 'PLAINANY': out[fn] = v
            elif arr: out[fn] = [build(r) for r in v]
            else: out[fn] = None if v is None else build(v)
        for c in ('comments', 'trailing_comments'):
            if n.get(c): out[c] = list(n[c])
        return out
    return build(doc['root'])

def roundtrip(ast, schema, version):
    """to_graph -> JSON text -> validate -> from_graph; returns None if exact, else a reason."""
    try:
        doc = json.loads(json.dumps(to_graph(ast, schema, version)))
        validate(doc, schema, version)
        back = from_graph(doc, schema)
    except GErr as e: return str(e)
    return None if back == ast else 'from_graph(to_graph(a)) != a'
