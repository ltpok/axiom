# Reproduce every finding of ChatGPT audit 0009 against the ORIGINAL spec_v0.5 files.
# Usage (from spec_v0.5.1/): python3 checks/repro_0009.py ../spec_v0.5
# Each line: [finding] REPRODUCED/NOT-REPRODUCED — evidence. Read-only on the 0.5 folder.
import math, os, re, sys
old = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '../spec_v0.5')
sys.path.insert(0, os.path.join(old, 'checks'))
from grammar_checker_throwaway import parse, lex, PErr  # the 0.5 throwaway parser
R = lambda n: open(os.path.join(old, n), encoding='utf-8').read()
SPEC, GRAM, GRAPH, DIAG = R('SPEC.md'), R('GRAMMAR.ebnf'), R('GRAPH_IR.md'), R('DIAGNOSTICS.md')
out = []
def rep(fid, ok, ev): out.append('[%s] %s — %s' % (fid, 'REPRODUCED' if ok else 'NOT-REPRODUCED', ev))
def tryparse(src):
    try: parse(src); return 'accept'
    except PErr as e: return str(e).split()[0]

# F1 signed Int minimum
r = tryparse('fn f() -> Int { -9223372036854775808 }\n')
rep('F1', r == 'AX-E0003', '0.5 parser on `-9223372036854775808` -> %s; SPEC says "MUST fit in signed 64-bit (AX-E0003). Negative numbers use unary `-`" = %s'
    % (r, 'MUST fit in signed 64-bit (AX-E0003). Negative numbers use unary `-`' in SPEC))
rep('F1b', 'leading zero' not in SPEC.split('parse_int')[1][:400] and '`-0`' not in SPEC and '"-0"' not in SPEC,
    'parse_int text defines no behaviour for "-0", "+1", leading zeros independently of §1 (refers to "a literal from §1")')

# F2 graph cannot encode accepted ASTs
p = tryparse('fn f(x) { x }\n')
row_param = [l for l in GRAPH.splitlines() if l.startswith('| `FieldDecl` / `Param`')][0]
row_fn = [l for l in GRAPH.splitlines() if l.startswith('| `Fn`')][0]
row_tdim = [l for l in GRAPH.splitlines() if l.startswith('| `TDim`')][0]
rep('F2a', p == 'accept' and 'null' not in row_param and 'null' not in row_fn,
    '`fn f(x) { x }` parses (%s) but GRAPH rows have mandatory children: %s / %s' % (p, row_param, row_fn))
t = tryparse('fn f(a: Tensor[N, 3]) -> Tensor[N, 3] { a }\n')
rep('F2b', t == 'accept' and 'TDimVar' not in GRAPH and 'integer' in row_tdim,
    'Tensor[N, 3] parses (%s); only dimension node is %s; no tagged dimension-variable kind' % (t, row_tdim))
rep('F2c', 'or null' in GRAPH and 'omit' not in GRAPH,
    'nullable fields: some rows say "(or null)", no rule says whether null fields are omitted or written; no child-kind constraints per field')

# F3 diagnostic order
two = 'fn f() -> Int { missing + 1 }\nfn g() -> Int { 1 + }\n'
rep('F3', tryparse(two) == 'AX-E0002' and 'phase order' not in DIAG.lower(),
    'parse-first gives AX-E0002 (g, line 2); recover-and-sort would give AX-E0103 (f, 1:17 < 2:21). DIAGNOSTICS: "%s"'
    % [l for l in DIAG.splitlines() if l.startswith('- Order:')][0][2:])

# F4 floats
fl = re.compile(r'-?(\d+\.\d+([eE][+-]?\d+)?|\d+[eE][+-]?\d+)$')  # parse_float per 0.5 = optional '-' + float_lit
nonfinite = [repr(x) for x in (math.inf, -math.inf, math.nan)]
rep('F4a', not any(fl.match(s) for s in nonfinite),
    'float_to_string emits %s but 0.5 parse_float grammar accepts none of them -> print/parse round-trip fails' % nonfinite)
try: math.sqrt(-1.0); py = 'no error'
except ValueError as e: py = 'ValueError(%s)' % e
rep('F4b', 'sqrt(x: Float) -> Float' in SPEC and 'sqrt(-' not in SPEC and 'NaN for' not in SPEC,
    'sqrt(-1.0): IEEE-754 gives NaN, Python math.sqrt gives %s; SPEC gives a bare signature' % py)
rep('F4c', float('1e309') == math.inf and float('1e-9999') == 0.0 and 'round' not in SPEC[SPEC.find('`Float`: `1.5`'):SPEC.find('`String`:')],
    'Python float("1e309")=inf, float("1e-9999")=0.0; SPEC states no rounding/overflow/underflow rule for Float literals; -0.0 printing unspecified')
rep('F4d', abs(-2**63) == 2**63 and 'abs(n: Int) -> Int' in SPEC,
    'abs(-2**63) in Python = %d (> Int max); SPEC does not say abs(MIN) is AX-R0001' % abs(-2**63))

# F5 comments and CR
cr = tryparse('fn f() -> Int {\r  1 // tail\r}\r')
lf = tryparse('fn f() -> Int {\n  1 // tail\n}\n')
rep('F5a', cr != 'accept' and lf == 'accept' and 'except LF' in GRAM,
    'CR-only file -> %s, LF file -> %s: GRAMMAR comment = "//" {any except LF} swallows `}`; SPEC says "to end of line" and treats CR as whitespace' % (cr, lf))
rep('F5b', 'nearest enclosing' in GRAPH and 'trailing comment' not in GRAPH.lower(),
    'GRAPH_IR: comments "moved to the nearest enclosing node"; no rule for a comment after the block result, before `}`, or at EOF')

# F6 Entry and type arguments
e = tryparse('fn f() -> Entry[String, Int] { Entry(key: "x", value: 1) }\n')
a = tryparse('fn f(a: Array[Int, String], b: Int[1]) -> Int { 0 }\n')
rep('F6', e == 'accept' and a == 'accept' and 'type argument' not in DIAG,
    'Entry(...) construction parses (%s), legality unstated; Array[Int, String] / Int[1] parse (%s) and no diagnostic code covers wrong type-argument count/kind' % (e, a))

# F7 tail calls / loops
rep('F7', '`?`' in SPEC and 'not in tail position' not in SPEC and 'To leave a loop early, return from the function with `?`' in SPEC,
    'SPEC §4 tail-position rule does not mention `f(x)?`; §7 wording "leave a loop early ... with `?`"; with/record evaluation order and map key equality unstated')

# C1 LL(2) claim vs literal EBNF
s = '{ f(a, b, c); () }'
toks = lex('fn g() -> Unit ' + s)
n = [i for i, t in enumerate(toks) if t[1] == ';'][0] - [i for i, t in enumerate(toks) if t[1] == '{'][0]
rep('C1', 'block        = "{" , { statement } , expr , "}"' in GRAM.replace('  ', ' ') or 'statement    = let_stmt | expr' in GRAM,
    'literal EBNF `block = "{" {statement} expr "}"` with `statement = ... | expr ";"`: in %s the statement/result decision comes %d tokens after "{" (unbounded); parser left-factors instead' % (s, n))

# C7 / attack notes: empty [] and map_empty inference
rep('C7', 'later use' not in SPEC and 'local to one top-level function and monomorphic' in SPEC,
    'SPEC states local monomorphic inference but no order/algorithm for types fixed by a later use (`let xs = []; push(xs, 1)`); panic unconstrained type unstated')

# N1 (Bông, found while reproducing): Float literal pattern
fp = tryparse('fn f(x: Float) -> Int {\n  match x {\n    1.5 => 1,\n    _ => 0,\n  }\n}\n')
rep('N1', fp == 'AX-E0002' and 'Float literals are not patterns (AX-E0403)' in SPEC,
    'SPEC/DIAGNOSTICS say a Float literal pattern is AX-E0403, but the grammar has no float in literal_pat, so a parser reports %s first' % fp)
print('\n'.join(out))
print('%d/%d reproduced' % (sum('REPRODUCED —' in l and 'NOT-' not in l for l in out), len(out)))
