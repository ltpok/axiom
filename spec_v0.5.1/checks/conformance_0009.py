# Conformance cases for audit 0009 (+ task review). Author-written (Bông), not independent.
# Usage: python3 checks/conformance_0009.py [TARGET_SPEC_DIR]   (default: this spec folder)
# Against spec_v0.5.1 every case must PASS. Against ../spec_v0.5 the cases show which gaps exist there.
# Source cases are plain data (SYNTAX, COMMENTS, GRAPH_SOURCES) so an independent parser can reuse them.
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SPEC_DIR = os.path.dirname(HERE)
TARGET = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else SPEC_DIR
sys.path.insert(0, HERE)
import graph_check as G, prelude_ref
IS_051 = os.path.exists(os.path.join(TARGET, 'checks', 'ref_parser.py'))
if IS_051:
    import ref_parser
    def syntax(src):
        try: ref_parser.parse(src); return 'accept'
        except ref_parser.PErr as e: return e.code
    VERSION = '0.5.1'
else:  # the 0.5 throwaway parser, loaded from the target folder
    import importlib.util
    sp = importlib.util.spec_from_file_location('gc05', os.path.join(TARGET, 'checks', 'grammar_checker_throwaway.py'))
    gc05 = importlib.util.module_from_spec(sp); sp.loader.exec_module(gc05)
    def syntax(src):
        try: gc05.parse(src); return 'accept'
        except gc05.PErr as e: return str(e).split()[0]
    VERSION = '0.5.0'
from ref_parser import parse as parse051, PErr as PErr051   # AST builder for graph cases (0.5.1 shapes)
def doc(name): return open(os.path.join(TARGET, name), encoding='utf-8').read()

W = lambda body, ret='Int', params='': 'fn f(%s) -> %s {\n  %s\n}\n' % (params, ret, body)
SYNTAX = [  # (id, finding, source, expected: 'accept' or syntax-phase code)
    ('F1-min-literal', 'F1', W('-9223372036854775808'), 'accept'),
    ('F1-min-paren', 'F1', W('-(9223372036854775808)'), 'accept'),
    ('F1-min-double-neg', 'F1', W('--9223372036854775808'), 'accept'),
    ('F1-min-pattern', 'F1', W('match n {\n    -9223372036854775808 => 0,\n    _ => 1,\n  }', params='n: Int'), 'accept'),
    ('F1-max-plus-one', 'F1', W('9223372036854775808'), 'AX-E0003'),
    ('F1-binary-minus', 'F1', W('a - 9223372036854775808', params='a: Int'), 'AX-E0003'),
    ('F1-min-minus-one', 'F1', W('-9223372036854775809'), 'AX-E0003'),
    ('F3-parse-before-names', 'F3', 'fn f() -> Int { missing + 1 }\nfn g() -> Int { 1 + }\n', 'AX-E0002'),
    ('F4-float-overflow', 'F4', W('1e309', 'Float'), 'AX-E0005'),
    ('F4-float-underflow-ok', 'F4', W('1e-9999', 'Float'), 'accept'),
    ('F5-lone-cr', 'F5', 'fn f() -> Int {\r  1 // tail\r}\r', 'AX-E0001'),
    ('F5-crlf-ok', 'F5', 'fn f() -> Int {\r\n  1 // tail\r\n}\r\n', 'accept'),
    ('F5-cr-in-comment', 'F5', '// a\rb\nfn f() -> Int { 1 }\n', 'AX-E0001'),
    ('F6-entry-ctor-parses', 'F6', W('Entry(key: "x", value: 1)', 'Entry[String, Int]'), 'accept'),
    ('F6-type-args-parse', 'F6', W('0', params='a: Array[Int, String], b: Int[1], c: Array[3]'), 'accept'),
    ('C1-maximal-munch', 'C1', 'fn iffy(fnx: Int) -> Int {\n  fnx\n}\n', 'accept'),
    ('C1-leading-zero', 'C1', W('007'), 'AX-E0001'),
    ('C1-upper-underscore', 'C1', 'type Foo_bar = { x: Int }\n', 'AX-E0001'),
    ('N1-float-pattern', 'N1', W('match x {\n    1.5 => 1,\n    _ => 0,\n  }', params='x: Float'), 'AX-E0002'),
    ('F4-bad-escape', 'F4', W('"\\q"', 'String'), 'AX-E0004'),
    ('F4-surrogate', 'F4', W('"\\u{D800}"', 'String'), 'AX-E0004'),
]
COMMENTS = [  # (id, source, expected {path: [texts]}) — GRAPH_IR 0.5.1 §5
    ('F5-tail-after-result', 'fn f() -> Int {\n  1 // tail\n}\n', {'items.0.body.trailing_comments': [' tail']}),
    ('F5-eof', 'fn f() -> Int {\n  1\n}\n// end\n', {'trailing_comments': [' end']}),
    ('F5-before-item', '// doc\nfn f() -> Int {\n  1\n}\n', {'items.0.comments': [' doc']}),
    ('F5-inside-signature', 'fn f(a: Int, // a\n  b: Int) -> Int {\n  a\n}\n', {'items.0.comments': [' a']}),
    ('F5-between-match-and-brace', 'fn f(n: Int) -> Int {\n  let x = match n // m\n  {\n    _ => 1,\n  };\n  x\n}\n',
     {'items.0.body.stmts.0.comments': [' m']}),
    ('F5-else-gap', 'fn f(c: Bool) -> Int {\n  if c {\n    1\n  } // e\n  else {\n    2\n  }\n}\n', {'items.0.body.result.comments': [' e']}),
    ('F5-example-18', open(os.path.join(SPEC_DIR, 'EXAMPLES', '18_comments.ax')).read(), {
        'items.0.comments': [' Leading comment of the item.'], 'items.0.body.stmts.0.comments': [' before the let'],
        'items.0.body.result.comments': [' after the let, same line'], 'items.0.body.result.arms.0.comments': [' first arm'],
        'items.0.body.result.trailing_comments': [' tail of arm', ' after the last arm'],
        'items.0.body.trailing_comments': [' after the result'], 'trailing_comments': [' end of file']}),
    ('F5-trailing-space-trimmed', 'fn f() -> Int {\n  1 //x  \t\n}\n', {'items.0.body.trailing_comments': ['x']}),
]
GRAPH_SOURCES = [  # must round-trip exactly through the target's GRAPH_IR table
    ('F2-missing-annotations', 'fn f(x) { x }\n'),
    ('F2-dim-variable', 'fn f(a: Tensor[N, 3]) -> Tensor[N, 3] { a }\n'),
    ('F2-dim-named-like-type', 'fn f(a: Tensor[Int]) -> Int { 0 }\n'),
    ('F2-int-arg-outside-tensor', 'fn f(a: Array[3]) -> Int { 0 }\n'),
    ('F2-lambda-untyped', 'fn f() -> Int { let g = fn(x) { x }; g(1) }\n'),
    ('F5-comments-in-graph', open(os.path.join(SPEC_DIR, 'EXAMPLES', '18_comments.ax')).read()),
]

def hello_graph():  # a hand-written graph for negative schema tests
    return json.loads(open(os.path.join(SPEC_DIR, 'EXAMPLES', '01_hello.axg')).read())
def mut(fn):
    d = hello_graph(); d['axiom_graph'] = VERSION; fn(d); return d
def ver(d): d['axiom_graph'] = '0.5.0' if VERSION == '0.5.1' else '0.4'
GRAPH_NEG = [  # (id, finding, document, expected code) — 0.5.1 GRAPH_IR §6
    ('F2-null-must-be-explicit', 'F2', mut(lambda d: d['nodes'][1].pop('ret')), 'AX-E0501'),
    ('F2-wrong-child-kind', 'F2', mut(lambda d: d['nodes'][1].update(body=4)), 'AX-E0501'),
    ('F2-shared-node', 'F2', mut(lambda d: d['nodes'][4].update(args=[5])), 'AX-E0502'),
    ('F2-version', 'F2', mut(ver), 'AX-E0503'),
    ('F2-comments-on-non-anchor', 'F2', mut(lambda d: d['nodes'][5].update(comments=['x'])), 'AX-E0501'),
    ('F2-dimvar-outside-tensor', 'F2', mut(lambda d: (d['nodes'][2].update(args=[7]), d['nodes'].append({'id': 7, 'kind': 'TDimVar', 'name': 'N'}))), 'AX-E0501'),
    ('F2-tensor-dim-as-tnamed', 'F2', mut(lambda d: (d['nodes'][2].update(name='Tensor', args=[7]), d['nodes'].append({'id': 7, 'kind': 'TNamed', 'name': 'N', 'args': []}))), 'AX-E0501'),
]
DOCS = [  # (id, finding, file, required text) — weak presence checks: the rule is written down
    ('F1-doc-min-exception', 'F1', 'SPEC.md', 'directly under unary `-`'),
    ('F1-doc-parse_int', 'F1', 'SPEC.md', '`"-0"` gives 0'),
    ('F2-doc-dimvar', 'F2', 'GRAPH_IR.md', '`TDimVar`'),
    ('F2-doc-null-explicit', 'F2', 'GRAPH_IR.md', 'it is never omitted'),
    ('F3-doc-exactly-one', 'F3', 'DIAGNOSTICS.md', 'reports **exactly one** diagnostic'),
    ('F3-doc-phase-order', 'F3', 'DIAGNOSTICS.md', '**Phase 6 — tensor shapes:**'),
    ('F3-doc-first-failing-constraint', 'F3', 'DIAGNOSTICS.md', '**first constraint that fails**'),
    ('F4-doc-sqrt', 'F4', 'SPEC.md', '`sqrt(-1.0)` is NaN'),
    ('F4-doc-nonfinite-parse', 'F4', 'SPEC.md', 'or exactly `inf`, `-inf`, `nan`'),
    ('F4-doc-abs-min', 'F4', 'SPEC.md', '`abs` of the minimum `Int` is AX-R0001'),
    ('F4-doc-literal-rounding', 'F4', 'SPEC.md', 'a literal that rounds to infinity is AX-E0005'),
    ('F5-doc-cr', 'F5', 'GRAMMAR.ebnf', 'A CR not followed by LF is AX-E0001'),
    ('F5-doc-attach', 'F5', 'GRAPH_IR.md', 'Attachment algorithm'),
    ('F6-doc-entry', 'F6', 'SPEC.md', 'Users cannot construct it'),
    ('F6-doc-type-arg-code', 'F6', 'DIAGNOSTICS.md', 'AX-E0213'),
    ('F7-doc-try-not-tail', 'F7', 'SPEC.md', 'is not in tail position'),
    ('F7-doc-with-order', 'F7', 'SPEC.md', 'In `e with (f: a, g: b)`, `e` first'),
    ('F7-doc-map-key-eq', 'F7', 'SPEC.md', 'by exact code points with no normalization'),
    ('C1-doc-left-factored', 'C1', 'GRAMMAR.ebnf', 'block_rest'),
    ('C7-doc-inference-order', 'C7', 'SPEC.md', 'may be fixed by a later use'),
    ('N1-doc-float-pattern', 'N1', 'SPEC.md', 'Float literals are not patterns (syntax error, AX-E0002)'),
    ('TR-a-doc-leading-zeros', 'TR-a', 'SPEC.md', 'leading zeros are allowed'),
    ('TR-b-doc-split-empty', 'TR-b', 'SPEC.md', '`split("", ",")` is `[""]`'),
]
def get_path(ast, path):
    cur = ast
    for p in path.split('.'):
        cur = cur[int(p)] if p.isdigit() else cur.get(p)
        if cur is None: return None
    return cur

def main():
    res = []  # (id, finding, ok, detail)
    for cid, fid, src, want in SYNTAX:
        got = syntax(src); res.append((cid, fid, got == want, 'want %s got %s' % (want, got)))
    sc = G.load_schema(os.path.join(TARGET, 'GRAPH_IR.md'))
    exs = sorted(glob.glob(os.path.join(SPEC_DIR, 'EXAMPLES', '*.ax'))) + sorted(glob.glob(os.path.join(SPEC_DIR, 'EXAMPLES', 'errors', '*.ax')))
    srcs = GRAPH_SOURCES + [('F2-example-' + os.path.basename(f)[:-3], open(f, newline='').read()) for f in exs]
    for cid, src in srcs:
        try: a = parse051(src)
        except PErr051 as e: continue   # syntax-error examples have no AST
        r = G.roundtrip(a, sc, VERSION); res.append((cid, 'F2', r is None, r or 'exact round-trip'))
    h = parse051(open(os.path.join(SPEC_DIR, 'EXAMPLES', '01_hello.ax')).read())
    hg = hello_graph(); hg['axiom_graph'] = VERSION
    try: same = G.to_graph(h, sc, VERSION) == hg; det = 'canonical ids match 01_hello.axg'
    except G.GErr as e: same, det = False, str(e)
    res.append(('F2-canonical-ids-01_hello', 'F2', same, det))
    for cid, fid, d, want in GRAPH_NEG:
        try: G.validate(d, sc, VERSION); got = 'valid'
        except G.GErr as e: got = e.code
        res.append((cid, fid, got == want, 'want %s got %s' % (want, got)))
    for cid, src, want in COMMENTS:
        if not IS_051: res.append((cid, 'F5', False, 'no attachment algorithm in target GRAPH_IR')); continue
        a = parse051(src); bad = {p: get_path(a, p) for p, t in want.items() if get_path(a, p) != t}
        res.append((cid, 'F5', not bad, 'mismatch %s' % bad if bad else 'attached as specified'))
    if IS_051:
        f = prelude_ref.run_table(); res.append(('F4-TR-prelude-table', 'F4/TR', not f, '%d vectors, fails %s' % (len(prelude_ref.TABLE), f)))
    else: res.append(('F4-TR-prelude-table', 'F4/TR', False, 'no prelude rule set to test against in target'))
    for cid, fid, name, text in DOCS:
        res.append((cid, fid, text in doc(name), 'found' if text in doc(name) else 'missing: ' + text))
    fails = [r for r in res if not r[2]]
    for cid, fid, ok, det in res: print('%s %-34s [%s] %s' % ('PASS' if ok else 'FAIL', cid, fid, det))
    print('CONFORMANCE 0009 target=%s: %d/%d passed, %d failed' % (os.path.basename(TARGET), len(res) - len(fails), len(res), len(fails)))
    return 1 if fails else 0
if __name__ == '__main__': sys.exit(main())
