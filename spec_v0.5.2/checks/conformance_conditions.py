# Conformance cases for Phillip's 2026-12-31 conditions on spec 0.5.1. Author-written (Bông), not independent.
# Usage: python3 checks/conformance_conditions.py      (from spec_v0.5.1/)
#
# Part A (SYNTAX_MULTI): programs with several syntax-phase errors; the throwaway parser must report the one
#   DIAGNOSTICS §Order phase 1 selects (code and, for AX-E0002, offset).
# Part B (MULTI_ERROR): programs with errors in later phases. No 0.5.1 checker exists yet (M2), so the full
#   violation list of each program is HAND-DERIVED here; the check is that (1) the source parses, (2) the
#   anchor paths exist, and (3) the selection rule of §Order, applied to that list with real canonical ids,
#   gives the expected diagnostic. An M2 implementation must reproduce `expect` (code + canonical node id).
# Part C: Python baseline doc coverage checklist is complete (every SPEC section mapped).
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SPEC = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import graph_check as G
from ref_parser import parse, PErr
S051 = G.load_schema(os.path.join(SPEC, 'GRAPH_IR.md'))

SYNTAX_MULTI = [  # (id, source, expected code, expected offset of the reported token or None)
    ('A1-two-parse-errors', 'fn f() -> Int { 1 + }\nfn g() -> Int { 2 * }\n', 'AX-E0002', 20),
    ('A2-parse-before-later-lex', 'fn f() -> Int { 1 + }\nfn g() -> String { "\\q" }\n', 'AX-E0002', 20),
    ('A3-lex-before-later-parse', 'fn f() -> String { "\\q" }\nfn g() -> Int { 1 + }\n', 'AX-E0004', None),
    ('A4-parse-before-later-leading-zero', 'fn f() -> Int { 1 + }\nfn g() -> Int { 007 }\n', 'AX-E0002', 20),
    ('A5-literal-checks-only-if-parsed', 'fn f() -> Int { 9223372036854775808 }\nfn g() -> Int { 1 + }\n', 'AX-E0002', 58),
    ('A6-two-literal-errors-float-first', 'fn f() -> Float { 1e999 }\nfn g() -> Int { 9223372036854775808 }\n', 'AX-E0005', None),
    ('A7-two-literal-errors-int-first', 'fn g() -> Int { 9223372036854775808 }\nfn f() -> Float { 1e999 }\n', 'AX-E0003', None),
    ('A8-syntax-beats-names-and-types', 'fn f() -> Int { missing + "s" }\nfn g() -> Int { 1 + }\n', 'AX-E0002', None),
]

PHASE = {'names': (2, 0), 'types-a': (3, 0), 'types-b': (3, 1), 'effects': (4, 0), 'match': (5, 0), 'shapes': (6, 0)}
MULTI_ERROR = [  # (id, source, [(phase, code, anchor path)], expected (code, anchor path), what it pins)
    ('B1-same-phase-names-preorder', 'fn f() -> Int {\n  a + b\n}\n',
     [('names', 'AX-E0103', 'items.0.body.result.left'), ('names', 'AX-E0103', 'items.0.body.result.right')],
     ('AX-E0103', 'items.0.body.result.left'), 'same phase, same code: smaller canonical id (left operand)'),
    ('B2-same-phase-position-beats-code', 'fn f() -> Int {\n  zz\n}\n\nfn f() -> Int {\n  1\n}\n',
     [('names', 'AX-E0103', 'items.0.body.result'), ('names', 'AX-E0101', 'items.1')],
     ('AX-E0103', 'items.0.body.result'), 'same phase: position decides, not code order (E0101 < E0103 but later)'),
    ('B3-cross-phase-names-beat-earlier-type', 'fn f() -> Int {\n  "s"\n}\n\nfn g() -> Int {\n  missing\n}\n',
     [('types-b', 'AX-E0201', 'items.0.body.result'), ('names', 'AX-E0103', 'items.1.body.result')],
     ('AX-E0103', 'items.1.body.result'), 'earlier phase wins even when later in the file'),
    ('B4-types-a-beats-types-b', 'fn g() -> Int {\n  let a: Int = "s";\n  a\n}\n\nfn h(x) -> Int {\n  1\n}\n',
     [('types-b', 'AX-E0201', 'items.0.body.stmts.0.value'), ('types-a', 'AX-E0203', 'items.1.params.0')],
     ('AX-E0203', 'items.1.params.0'), 'declared types (3a) before bodies (3b)'),
    ('B5-same-body-two-type-errors', 'fn f() -> Int {\n  let a: Int = "x";\n  let b: String = 1;\n  a\n}\n',
     [('types-b', 'AX-E0201', 'items.0.body.stmts.0.value'), ('types-b', 'AX-E0201', 'items.0.body.stmts.1.value')],
     ('AX-E0201', 'items.0.body.stmts.0.value'), 'first failing constraint in evaluation order'),
    ('B6-types-beat-effects', 'fn f() -> Int {\n  print("x");\n  "s"\n}\n',
     [('effects', 'AX-E0301', 'items.0.body.stmts.0.expr'), ('types-b', 'AX-E0201', 'items.0.body.result')],
     ('AX-E0201', 'items.0.body.result'), 'phase 3 before phase 4, although the effect error comes first in text'),
    ('B7-effects-beat-match', 'fn f(o: Option[Int]) -> Int {\n  match o {\n    Some(n) => n,\n  }\n}\n\nfn g() -> Unit {\n  print("x")\n}\n',
     [('match', 'AX-E0401', 'items.0.body.result'), ('effects', 'AX-E0301', 'items.1.body.result')],
     ('AX-E0301', 'items.1.body.result'), 'phase 4 before phase 5'),
    ('B8-two-effect-errors', 'fn f() -> Unit {\n  print("a");\n  print("b")\n}\n',
     [('effects', 'AX-E0301', 'items.0.body.stmts.0.expr'), ('effects', 'AX-E0301', 'items.0.body.result')],
     ('AX-E0301', 'items.0.body.stmts.0.expr'), 'same phase: first in pre-order'),
    ('B9-two-match-errors-enclosing-first', 'fn f(o: Option[Int]) -> Int {\n  match o {\n    Some(n) => match o {\n      None => 0,\n    },\n  }\n}\n',
     [('match', 'AX-E0401', 'items.0.body.result'), ('match', 'AX-E0401', 'items.0.body.result.arms.0.body')],
     ('AX-E0401', 'items.0.body.result'), 'enclosing node beats a node inside it'),
    ('B10-single-error-control', 'fn f(o: Option[Int]) -> Int {\n  match o {\n    _ => 0,\n    None => 1,\n  }\n}\n',
     [('match', 'AX-E0402', 'items.0.body.result.arms.1')],
     ('AX-E0402', 'items.0.body.result.arms.1'), 'single error control case (unreachable arm)'),
]

def canonical_ids(ast):
    """path -> canonical id, walking exactly as GRAPH_IR §2 / graph_check.to_graph do."""
    ids = {}
    def walk(n, path):
        ids[path] = len(ids)
        for fn, ty, arr, opt in S051['kinds'][n['kind']]:
            v = n[fn]
            if isinstance(v, list) and v and isinstance(v[0], dict):
                for k, x in enumerate(v): walk(x, '%s.%s.%d' % (path, fn, k) if path else '%s.%d' % (fn, k))
            elif isinstance(v, dict): walk(v, '%s.%s' % (path, fn) if path else fn)
    walk(ast, '')
    return ids

def select(violations, ids):
    """DIAGNOSTICS §Order for phases 2-6: (phase, sub-step, canonical id, code) minimum."""
    return min(violations, key=lambda v: (PHASE[v[0]], ids[v[2]], v[1]))

def main():
    res = []
    for cid, src, code, off in SYNTAX_MULTI:
        try: parse(src); got, goff = 'accept', None
        except PErr as e:
            got = e.code; m = re.search(r'at offset (\d+)', str(e)); goff = int(m.group(1)) if m else None
        ok = got == code and (off is None or goff == off)
        res.append((cid, ok, 'want %s@%s got %s@%s' % (code, off, got, goff)))
    for cid, src, viol, (ecode, epath), what in MULTI_ERROR:
        try: ast = parse(src)
        except PErr as e: res.append((cid, False, 'does not parse: %s' % e)); continue
        ids = canonical_ids(ast)
        missing = [v[2] for v in viol if v[2] not in ids] + ([epath] if epath not in ids else [])
        if missing: res.append((cid, False, 'anchor paths missing %s' % missing)); continue
        ph, code, path = select(viol, ids)
        ok = (code, path) == (ecode, epath)
        res.append((cid, ok, 'selected %s at node %d (%s)' % (code, ids[path], what)))
    # Part C: the Python baseline doc maps every SPEC section
    spec = open(os.path.join(SPEC, 'SPEC.md'), encoding='utf-8').read()
    doc = open(os.path.join(SPEC, 'PYTHON_BASELINE_DOC.md'), encoding='utf-8').read()
    secs = re.findall(r'^## (\d+)\. ', spec, re.M)
    table = open(os.path.join(SPEC, 'BASELINE_PARITY_CHECKLIST.md'), encoding='utf-8').read()
    unmapped = [s for s in secs if not re.search(r'^\| SPEC §%s\b' % s, table, re.M)]
    res.append(('C1-checklist-covers-spec', not unmapped, 'unmapped SPEC sections: %s' % unmapped if unmapped else 'all %d SPEC sections mapped' % len(secs)))
    pysecs = re.findall(r'\(P§(\d+)\)', table)
    have = set(re.findall(r'^## P(\d+)\. ', doc, re.M))
    dangling = sorted(set(pysecs) - have)
    res.append(('C2-checklist-targets-exist', not dangling and pysecs, 'missing Python doc sections %s' % dangling if dangling else 'every referenced P§ exists'))
    for need in ('Python 3', 'standard library only', 'no third-party', 'Exit codes', 'Edge cases'):
        res.append(('C3-doc-has-' + need.replace(' ', '-'), need.lower() in doc.lower(), need))
    # Part D: the conditions are written down
    d = open(os.path.join(SPEC, 'DIAGNOSTICS.md'), encoding='utf-8').read()
    for cid, text in (('D1-many-errors-allowed', 'A program **may contain many errors**'),
                      ('D2-function-of-program', 'MUST report the one this procedure selects'),
                      ('D3-traversal-rule', '**Traversal rule.**')):
        res.append((cid, text in d, 'found' if text in d else 'missing: ' + text))
    fails = [r for r in res if not r[1]]
    for cid, ok, det in res: print('%s %-40s %s' % ('PASS' if ok else 'FAIL', cid, det))
    print('CONFORMANCE CONDITIONS: %d/%d passed, %d failed' % (len(res) - len(fails), len(res), len(fails)))
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
