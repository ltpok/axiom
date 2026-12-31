# Throwaway reference parser for Axiom spec 0.5.1 (NOT the M1 parser; author-written, Bông).
# Mirrors GRAMMAR.ebnf 0.5.1 and builds the AST directly in GRAPH_IR.md 0.5.1 node shapes
# (nested dicts, no ids). Implements the syntax phase only: AX-E0001..E0005, plus comment
# attachment (GRAPH_IR §4). Raises PErr(code, msg) on the first syntax error.
import re
KW = set('fn type let if else match for in fold test true false with io'.split())
OPS = ['==', '!=', '<=', '>=', '&&', '||', '++', '->', '=>'] + list('-+*/%<>!=(){}[],.:;?|')
INT_MAX = 2**63 - 1
class PErr(Exception):
    def __init__(s, code, msg=''): Exception.__init__(s, code + ' ' + msg); s.code = code
RE_FLOAT = re.compile(r'\d+\.\d+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+')
RE_INT = re.compile(r'0|[1-9]\d*')
RE_ID = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
def lex(src):
    # A lexical error does not stop here: it becomes a 'lexerr' token, so an earlier parse error wins
    # (DIAGNOSTICS §Order phase 1: the first position where the source stops being a valid prefix).
    toks, comments = [], []
    try: _lex(src, toks, comments)
    except PErr as e:
        at = toks[-1][3] if toks else 0
        toks.append(('lexerr', e, at, at)); return toks, comments
    return toks, comments

def _lex(src, toks, comments):
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == '\r':
            if i + 1 < n and src[i + 1] == '\n': i += 1; continue
            raise PErr('AX-E0001', 'lone CR at %d' % i)
        if c in ' \t\n': i += 1; continue
        if src.startswith('//', i):
            j = i
            while j < n and src[j] not in '\r\n': j += 1
            comments.append((i, src[i + 2:j].rstrip(' \t'))); i = j; continue
        if c == '"':
            j, val = i + 1, []
            while True:
                if j >= n or src[j] in '\r\n': raise PErr('AX-E0001', 'unterminated string')
                ch = src[j]
                if ch == '"': j += 1; break
                if ch == '\\':
                    e = src[j + 1:j + 2]
                    if e in ('"', '\\'): val.append(e); j += 2
                    elif e in ('n', 't', 'r'): val.append({'n': '\n', 't': '\t', 'r': '\r'}[e]); j += 2
                    elif e == 'u':
                        m = re.compile(r'u\{([0-9a-fA-F]{1,6})\}').match(src, j + 1)
                        if not m: raise PErr('AX-E0004', 'bad \\u escape')
                        cp = int(m.group(1), 16)
                        if cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF: raise PErr('AX-E0004', 'bad code point')
                        val.append(chr(cp)); j = m.end()
                    elif e == '': raise PErr('AX-E0001', 'unterminated escape')
                    else: raise PErr('AX-E0004', 'invalid escape')
                else: val.append(ch); j += 1
            toks.append(('str', ''.join(val), i, j)); i = j; continue
        m = RE_FLOAT.match(src, i)
        if m: toks.append(('float', m.group(), i, m.end())); i = m.end(); continue
        if c.isdigit():
            m = re.compile(r'\d+').match(src, i)
            if not RE_INT.fullmatch(m.group()): raise PErr('AX-E0001', 'leading zero in Int literal')
            toks.append(('int', m.group(), i, m.end())); i = m.end(); continue
        m = RE_ID.match(src, i)  # maximal munch: `iffy` is one name, never `if` + `fy`
        if m:
            v = m.group()
            if v in KW: k = 'kw'
            elif v == '_': k = 'wild'
            elif v[0].isupper(): k = 'upper'
            else: k = 'lower'
            if k == 'upper' and '_' in v: raise PErr('AX-E0001', 'underscore in UpperName')
            toks.append((k, v, i, m.end())); i = m.end(); continue
        for op in OPS:
            if src.startswith(op, i): toks.append(('op', op, i, i + len(op))); i += len(op); break
        else: raise PErr('AX-E0001', 'unexpected character %r' % c)
    toks.append(('eof', '', n, n))

CMP = ['==', '!=', '<=', '>=', '<', '>']
LV = [['||'], ['&&'], None, ['+', '-', '++'], ['*', '/', '%']]
class P:
    def __init__(s, src):
        s.t, s.comments = lex(src); s.i = 0; s.containers = []
    def pk(s, o=0): return s.t[s.i + o]
    def at(s, v, o=0): return s.t[s.i + o][1] == v and s.t[s.i + o][0] in ('op', 'kw')
    def kind(s, k, o=0): return s.t[s.i + o][0] == k
    def err(s, what):
        if s.pk()[0] == 'lexerr': raise s.pk()[1]
        raise PErr('AX-E0002', 'expected %s got %r at offset %d' % (what, s.pk()[1], s.pk()[2]))
    def eat(s, v):
        if not s.at(v): s.err(repr(v))
        s.i += 1
    def take(s, k):
        if not s.kind(k): s.err(k)
        s.i += 1; return s.t[s.i - 1][1]
    def sep(s, f, close):
        xs = []
        if not s.at(close):
            xs.append(f())
            while s.at(','): s.eat(','); xs.append(f())
        s.eat(close); return xs
    def span(s, start): return (s.t[start][2], s.t[s.i - 1][3])   # source offsets of a parsed element
    # ---- items ----
    def program(s):
        node, elems = {'kind': 'Program', 'items': []}, []
        while not s.kind('eof'):
            st = s.i
            if s.at('type'): it = s.type_decl()
            elif s.at('fn'): it = s.fn_decl()
            elif s.at('test'): s.eat('test'); it = {'kind': 'Test', 'name': s.take('str'), 'body': s.block()}
            else: s.err('item')
            node['items'].append(it); elems.append((s.span(st), it))
        s.containers.append(((-1, s.t[-1][3] + 1), elems, node))
        attach(s.comments, s.containers)
        check_literals(node)
        return node
    def field(s, kind='FieldDecl'):
        n = s.take('lower')
        t = None
        if kind == 'FieldDecl' or s.at(':'): s.eat(':'); t = s.type()
        return {'kind': kind, 'name': n, 'type': t}
    def type_decl(s):
        s.eat('type'); n = s.take('upper'); s.eat('=')
        if s.at('{'): s.eat('{'); return {'kind': 'TypeRecord', 'name': n, 'fields': s.sep(s.field, '}')}
        vs = [s.variant()]
        while s.at('|'): s.eat('|'); vs.append(s.variant())
        return {'kind': 'TypeUnion', 'name': n, 'variants': vs}
    def variant(s):
        n = s.take('upper'); fs = []
        if s.at('('): s.eat('('); fs = s.sep(s.field, ')')
        return {'kind': 'Variant', 'name': n, 'fields': fs}
    def fn_decl(s):
        s.eat('fn'); n = s.take('lower'); s.eat('(')
        ps = s.sep(lambda: s.field('Param'), ')'); r = None; io = False
        if s.at('->'): s.eat('->'); r = s.type()
        if s.at('!'): s.eat('!'); s.eat('io'); io = True
        return {'kind': 'Fn', 'name': n, 'params': ps, 'ret': r, 'io': io, 'body': s.block()}
    # ---- types: arguments of Tensor[...] become dimensions (TDim / TDimVar) ----
    def type(s):
        if s.at('('):
            s.eat('('); ps = s.sep(s.type, ')'); s.eat('->')
            return {'kind': 'TFn', 'params': ps, 'ret': s.type()}
        n = s.take('upper'); a = []
        if s.at('['): s.eat('['); a = s.sep(lambda: s.type_arg(n == 'Tensor'), ']')
        return {'kind': 'TNamed', 'name': n, 'args': a}
    def type_arg(s, in_tensor):
        if s.kind('int'): return {'kind': 'TDim', 'value': s.take('int')}
        if in_tensor and s.kind('upper') and not s.at('[', 1) and s.pk(1)[1] != '[':
            return {'kind': 'TDimVar', 'name': s.take('upper')}
        return s.type()
    # ---- blocks (left-factored: parse expr, then ";" = statement, "}" = result) ----
    def block(s):
        open_off = s.pk()[2]; s.eat('{'); node = {'kind': 'Block', 'stmts': [], 'result': None}; elems = []
        while True:
            st = s.i
            if s.at('let'):
                s.eat('let'); n = s.take('wild') if s.kind('wild') else s.take('lower'); t = None
                if s.at(':'): s.eat(':'); t = s.type()
                s.eat('='); e = s.expr(); s.eat(';')
                x = {'kind': 'Let', 'name': n, 'type': t, 'value': e}
                node['stmts'].append(x); elems.append((s.span(st), x)); continue
            e = s.expr()
            if s.at(';'):
                s.eat(';'); x = {'kind': 'ExprStmt', 'expr': e}
                node['stmts'].append(x); elems.append((s.span(st), x)); continue
            elems.append((s.span(st), e)); node['result'] = e
            close_off = s.pk()[2]; s.eat('}')
            s.containers.append(((open_off, close_off), elems, node)); return node
    # ---- expressions ----
    def expr(s): return s.binl(0)
    def binl(s, lvl):
        if lvl == 5: return s.unary()
        if lvl == 2:
            l = s.binl(3)
            for op in CMP:
                if s.at(op):
                    s.eat(op); r = s.binl(3)
                    if any(s.at(o) for o in CMP): raise PErr('AX-E0002', 'chained comparison')
                    return {'kind': 'Binary', 'op': op, 'left': l, 'right': r}
            return l
        l = s.binl(lvl + 1)
        while any(s.at(o) for o in LV[lvl]):
            op = s.pk()[1]; s.i += 1; l = {'kind': 'Binary', 'op': op, 'left': l, 'right': s.binl(lvl + 1)}
        return l
    def unary(s):
        if s.at('-') or s.at('!'):
            op = s.pk()[1]; s.i += 1; return {'kind': 'Unary', 'op': op, 'operand': s.unary()}
        return s.postfix()
    def named(s):
        n = s.take('lower'); s.eat(':'); return {'kind': 'NamedArg', 'name': n, 'value': s.expr()}
    def arg(s):
        if s.kind('lower') and s.at(':', 1): return s.named()
        return s.expr()
    def postfix(s):
        e = s.primary()
        while True:
            if s.at('('): s.eat('('); e = {'kind': 'Call', 'callee': e, 'args': s.sep(s.arg, ')')}
            elif s.at('.'): s.eat('.'); e = {'kind': 'Field', 'target': e, 'name': s.take('lower')}
            elif s.at('?'): s.eat('?'); e = {'kind': 'Try', 'operand': e}
            elif s.at('with'): s.eat('with'); s.eat('('); e = {'kind': 'With', 'target': e, 'args': s.sep(s.named, ')')}
            else: return e
    def primary(s):
        k, v = s.pk()[:2]
        if k == 'int': s.i += 1; return {'kind': 'Int', 'value': v}
        if k == 'float': s.i += 1; return {'kind': 'Float', 'value': v}
        if k == 'str': s.i += 1; return {'kind': 'String', 'value': v}
        if s.at('true') or s.at('false'): s.i += 1; return {'kind': 'Bool', 'value': v == 'true'}
        if s.at('('):
            if s.at(')', 1): s.i += 2; return {'kind': 'Unit'}
            s.eat('('); e = s.expr(); s.eat(')'); return e          # parentheses are not nodes
        if s.at('['): s.eat('['); return {'kind': 'Array', 'elems': s.sep(s.expr, ']')}
        if k == 'lower': s.i += 1; return {'kind': 'Var', 'name': v}
        if k == 'upper': s.i += 1; return {'kind': 'Ctor', 'name': v}
        if s.at('if'): return s.if_expr()
        if s.at('match'):
            s.eat('match'); e = s.expr(); open_off = s.pk()[2]; s.eat('{')
            node = {'kind': 'Match', 'scrutinee': e, 'arms': []}; elems = []
            while True:
                st = s.i; p = s.pattern(); s.eat('=>')
                b = s.block() if s.at('{') else s.expr(); s.eat(',')
                a = {'kind': 'Arm', 'pattern': p, 'body': b}; node['arms'].append(a); elems.append((s.span(st), a))
                if s.at('}'):
                    s.containers.append(((open_off, s.pk()[2]), elems, node)); s.eat('}'); return node
        if s.at('for'):
            s.eat('for'); x = s.take('lower'); s.eat('in'); it = s.expr(); s.eat('fold'); a = s.take('lower'); t = None
            if s.at(':'): s.eat(':'); t = s.type()
            s.eat('='); init = s.expr()
            return {'kind': 'For', 'var': x, 'iter': it, 'acc': a, 'acc_type': t, 'init': init, 'body': s.block()}
        if s.at('fn'):
            s.eat('fn'); s.eat('('); ps = s.sep(lambda: s.field('LParam'), ')'); r = None
            if s.at('->'): s.eat('->'); r = s.type()
            return {'kind': 'Lambda', 'params': ps, 'ret': r, 'body': s.block()}
        s.err('expression')
    def if_expr(s):
        s.eat('if'); c = s.expr(); t = s.block(); s.eat('else')
        return {'kind': 'If', 'cond': c, 'then': t, 'else': s.if_expr() if s.at('if') else s.block()}
    def pattern(s):
        k, v = s.pk()[:2]
        if k == 'wild': s.i += 1; return {'kind': 'PWild'}
        if k == 'lower': s.i += 1; return {'kind': 'PVar', 'name': v}
        if s.at('-'): s.eat('-'); return {'kind': 'PLit', 'lit': {'kind': 'Unary', 'op': '-', 'operand': {'kind': 'Int', 'value': s.take('int')}}}
        if k == 'int': s.i += 1; return {'kind': 'PLit', 'lit': {'kind': 'Int', 'value': v}}
        if k == 'str': s.i += 1; return {'kind': 'PLit', 'lit': {'kind': 'String', 'value': v}}
        if s.at('true') or s.at('false'): s.i += 1; return {'kind': 'PLit', 'lit': {'kind': 'Bool', 'value': v == 'true'}}
        if s.at('(') and s.at(')', 1): s.i += 2; return {'kind': 'PLit', 'lit': {'kind': 'Unit'}}
        n = s.take('upper'); a = []
        if s.at('('): s.eat('('); a = s.sep(s.pattern, ')')
        return {'kind': 'PCtor', 'name': n, 'args': a}

def attach(comments, containers):
    """GRAPH_IR 0.5.1 §4: innermost container; enclosing element -> its leading comments;
    else first later element -> leading; else the container's trailing_comments."""
    for off, text in comments:
        cands = [c for c in containers if c[0][0] < off < c[0][1]]
        (o, cl), elems, node = min(cands, key=lambda c: c[0][1] - c[0][0])
        target = None
        for (a, b), el in elems:
            if a <= off < b or a > off: target = el; break
        if target is None: node.setdefault('trailing_comments', []).append(text)
        else: target.setdefault('comments', []).append(text)

def check_literals(node, parent=None):
    """Syntax-phase literal checks shared by text and graph input (SPEC §1)."""
    if isinstance(node, list):
        for x in node: check_literals(x, parent)
        return
    if not isinstance(node, dict): return
    k = node['kind']
    if k == 'Int':
        v = int(node['value'])
        neg = parent is not None and parent['kind'] == 'Unary' and parent['op'] == '-'
        if v > INT_MAX and not (neg and v == INT_MAX + 1): raise PErr('AX-E0003', node['value'])
    if k == 'Float':
        x = float(node['value'])  # correctly rounded, ties-to-even (Python float() is)
        if x == float('inf'): raise PErr('AX-E0005', node['value'])
        node['value'] = repr(x)   # graph stores the canonical spelling (GRAPH_IR §6)
    for f, x in node.items():
        if f != 'kind': check_literals(x, node)

def parse(src):
    return P(src).program()

if __name__ == '__main__':
    import sys, json
    for f in sys.argv[1:]:
        try: print(json.dumps(parse(open(f, newline='').read()))[:200])
        except PErr as e: print('PARSE ERR', f, e)
