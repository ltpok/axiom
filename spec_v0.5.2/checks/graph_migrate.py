# Graph 0.5.0 -> 0.5.1 migration (GRAPH_IR.md §9) and its checks. Author-written (Bông), not independent.
# Usage: python3 checks/graph_migrate.py      (from spec_v0.5.1/; needs ../spec_v0.5 for the 0.5.0 schema)
import copy, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SPEC = os.path.dirname(HERE)
SPEC050 = os.path.join(os.path.dirname(SPEC), 'spec_v0.5')
sys.path.insert(0, HERE)
import graph_check as G
from ref_parser import parse, PErr
S050 = G.load_schema(os.path.join(SPEC050, 'GRAPH_IR.md'))
S051 = G.load_schema(os.path.join(SPEC, 'GRAPH_IR.md'))
ANCHOR = G.ANCHOR_LEAD

def canon_float(v):
    return repr(float(v))

def migrate(doc):
    """GRAPH_IR §9 steps 1-8. Returns a 0.5.1 document or raises GErr."""
    if isinstance(doc, dict) and doc.get('axiom_graph') != '0.5.0':
        raise G.GErr('AX-E0503', 'migration input must be 0.5.0')
    G.validate(doc, S050, '0.5.0')                              # step 1
    d = copy.deepcopy(doc); d['axiom_graph'] = '0.5.1'          # step 2
    byid = {n['id']: n for n in d['nodes']}
    for n in d['nodes']:
        if n['kind'] == 'TDim' and isinstance(n['value'], int) and not isinstance(n['value'], bool):
            n['value'] = str(n['value'])                        # step 3
        if n['kind'] == 'TNamed' and n['name'] == 'Tensor':     # step 4
            for r in n['args']:
                c = byid[r]
                if c['kind'] == 'TNamed' and not c['args']:
                    c['kind'] = 'TDimVar'; del c['args']
        if n['kind'] == 'Int':
            n['value'] = str(int(n['value']))                   # step 5
        if n['kind'] == 'Float':
            n['value'] = canon_float(n['value'])                # step 6
    orig = {n['id']: n for n in doc['nodes']}
    # step 7: comments
    parent = {}
    def kids(n):
        out = []
        for fn, ty, arr, opt in S050['kinds'][orig[n['id']]['kind']]:
            if ty in ('PLAINANY',): continue
            v = orig[n['id']][fn]
            for r in (v if arr else [v]):
                if r is not None: out.append((fn, r))
        return out
    order = []
    def walk(i, ctx):
        order.append((i, ctx))
        for fn, r in kids(byid[i]):
            parent[r] = (i, fn); walk(r, fn if orig[i]['kind'] == 'Block' else '')
    walk(d['root'], '')
    def is_anchor(i, ctx): return byid[i]['kind'] in ANCHOR or ctx == 'result'
    ctxof = dict(order)
    moved = {}
    for i, ctx in order:
        n = byid[i]
        if 'comments' in n and not n['comments']: del n['comments']; continue
        if not n.get('comments') or is_anchor(i, ctx): continue
        cs = n.pop('comments')
        if n['kind'] == 'Program':
            if n['items']: moved.setdefault(n['items'][0], []).extend(cs)
            else: n.setdefault('trailing_comments', []).extend(cs)
            continue
        a = parent[i][0]
        while not is_anchor(a, ctxof[a]): a = parent[a][0]
        moved.setdefault(a, []).extend(cs)
    for a, cs in moved.items(): byid[a]['comments'] = byid[a].get('comments', []) + cs
    G.validate(d, S051, '0.5.1')                                # step 8 (AX-E0005 stays a later literal check, §6 step 5)
    return d

def downgrade(g):
    """0.5.1 graph -> the 0.5.0 spelling of the same AST (test helper; graphs without trailing_comments)."""
    d = copy.deepcopy(g); d['axiom_graph'] = '0.5.0'
    for n in d['nodes']:
        if n['kind'] == 'TDim': n['value'] = int(n['value'])
        if n['kind'] == 'TDimVar': n['kind'] = 'TNamed'; n['args'] = []
    return d

def hand(nodes): return {'axiom_graph': '0.5.0', 'root': 0, 'nodes': nodes}

def main():
    res = []
    def check(cid, ok, det): res.append((cid, ok, det))
    # V1: the shipped 0.5.0 example migrates to the shipped 0.5.1 example
    h050 = json.load(open(os.path.join(SPEC050, 'EXAMPLES', '01_hello.axg')))
    h051 = json.load(open(os.path.join(SPEC, 'EXAMPLES', '01_hello.axg')))
    check('M-01_hello', migrate(h050) == h051, '0.5.0 01_hello.axg -> 0.5.1 01_hello.axg')
    # V2: every example AST without trailing comments: migrate(downgrade(g)) == g (identity on meaning and ids)
    n = bad = 0
    tensor_src = 'fn f(a: Tensor[N, 3]) -> Tensor[N, 3] {\n  a\n}\n'
    srcs = [open(f, newline='').read() for f in sorted(glob.glob(os.path.join(SPEC, 'EXAMPLES', '*.ax')) + glob.glob(os.path.join(SPEC, 'EXAMPLES', 'errors', '*.ax')))] + [tensor_src]
    for src in srcs:
        try: a = parse(src)
        except PErr: continue
        g = json.loads(json.dumps(G.to_graph(a, S051, '0.5.1')))
        if any(x.get('trailing_comments') for x in g['nodes']): continue
        try:
            dg = downgrade(g)
            if any(x['kind'] in ('Param',) and x['type'] is None for x in dg['nodes']) or any(x['kind'] == 'Fn' and x['ret'] is None for x in dg['nodes']):
                continue   # not expressible in 0.5.0 (was invalid there)
            n += 1; ok = migrate(dg) == g
        except G.GErr as e: ok = False
        bad += not ok
    check('M-examples-identity', bad == 0 and n > 0, '%d example graphs: migrate(downgrade(g)) == g, %d mismatches' % (n, bad))
    # V3: tensor dimension variable spelled as TNamed in 0.5.0 -> TDimVar; TDim int -> string
    g = json.loads(json.dumps(G.to_graph(parse(tensor_src), S051, '0.5.1')))
    m = migrate(downgrade(g))
    check('M-tdimvar', [x['kind'] for x in m['nodes']].count('TDimVar') == 2 and all(isinstance(x['value'], str) for x in m['nodes'] if x['kind'] == 'TDim'), 'TNamed N -> TDimVar, TDim 3 -> "3"')
    # V4: leading-zero Int and non-canonical Float
    base = [{'id': 0, 'kind': 'Program', 'items': [1]}, {'id': 1, 'kind': 'Fn', 'name': 'f', 'params': [], 'ret': 2, 'io': False, 'body': 3},
            {'id': 2, 'kind': 'TNamed', 'name': 'Int', 'args': []}, {'id': 3, 'kind': 'Block', 'stmts': [], 'result': 4}]
    m = migrate(hand(copy.deepcopy(base) + [{'id': 4, 'kind': 'Int', 'value': '007'}]))
    check('M-int-leading-zeros', m['nodes'][4]['value'] == '7', '"007" -> "7"')
    m = migrate(hand(copy.deepcopy(base) + [{'id': 4, 'kind': 'Float', 'value': '1.50'}]))
    check('M-float-canonical', m['nodes'][4]['value'] == '1.5', '"1.50" -> "1.5"')
    # V5: comments on non-anchors move to the nearest anchor; Program comments go to the first item
    nodes = copy.deepcopy(base) + [{'id': 4, 'kind': 'Int', 'value': '1'}]
    nodes[0]['comments'] = ['p']; nodes[1]['comments'] = ['fn']; nodes[2]['comments'] = ['ret']; nodes[3]['comments'] = ['blk']; nodes[4]['comments'] = ['res']
    m = migrate(hand(nodes))
    check('M-comments', m['nodes'][1].get('comments') == ['fn', 'p', 'ret', 'blk'] and m['nodes'][4].get('comments') == ['res']
          and 'comments' not in m['nodes'][0] and 'comments' not in m['nodes'][3], 'Fn gets [fn, p, ret, blk]; result keeps [res]')
    # V6: other versions are not migrated; invalid 0.5.0 keeps its code; a raw 0.5.0 doc is rejected by 0.5.1
    try: migrate(dict(h050, axiom_graph='0.4')); got = 'ok'
    except G.GErr as e: got = e.code
    check('M-version-0.4', got == 'AX-E0503', 'got %s' % got)
    broken = copy.deepcopy(h050); del broken['nodes'][1]['ret']
    try: migrate(broken); got = 'ok'
    except G.GErr as e: got = e.code
    check('M-invalid-050-same-code', got == 'AX-E0501', 'got %s' % got)
    try: G.validate(h050, S051, '0.5.1'); got = 'ok'
    except G.GErr as e: got = e.code
    check('M-raw-050-rejected', got == 'AX-E0503', 'got %s (never accepted silently)' % got)
    # V7: deterministic and does not mutate its input
    before = json.dumps(h050, sort_keys=True); a1 = migrate(h050); a2 = migrate(h050)
    check('M-deterministic', a1 == a2 and json.dumps(h050, sort_keys=True) == before, 'same output twice, input unchanged')
    # V8: the rule is written down
    t = open(os.path.join(SPEC, 'GRAPH_IR.md'), encoding='utf-8').read()
    check('M-doc', '## 9. Compatibility with 0.5.0 and migration (normative)' in t, 'GRAPH_IR §9 present')
    fails = [r for r in res if not r[1]]
    for cid, ok, det in res: print('%s %-26s %s' % ('PASS' if ok else 'FAIL', cid, det))
    print('GRAPH MIGRATION 0.5.0->0.5.1: %d/%d passed' % (len(res) - len(fails), len(res)))
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
