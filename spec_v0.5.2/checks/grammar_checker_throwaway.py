# Throwaway grammar checker for Axiom 0.5.0 spec examples (NOT the M1 parser).
# Mirrors GRAMMAR.ebnf rule by rule; returns a nested-tuple AST and a canonical printer.
import re, sys
KW = set('fn type let if else match for in fold test true false with io'.split())
TOK = re.compile(r'''(?P<ws>\s+|//[^\n]*)|(?P<float>\d+\.\d+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)|(?P<int>0|[1-9]\d*)
|(?P<str>"(?:[^"\\\r\n]|\\["\\ntr]|\\u\{[0-9a-fA-F]{1,6}\})*")|(?P<upper>[A-Z][A-Za-z0-9]*)|(?P<lower>[a-z_][A-Za-z0-9_]*)
|(?P<op>==|!=|<=|>=|&&|\|\||\+\+|->|=>|[-+*/%<>!=(){}\[\],.:;?|])''', re.X)
class PErr(Exception): pass
def lex(s):
    i, out = 0, []
    while i < len(s):
        m = TOK.match(s, i)
        if not m: raise PErr('AX-E0001 at %d' % i)
        i = m.end(); k = m.lastgroup; v = m.group()
        if k == 'ws': continue
        if k == 'int' and int(v) > 2**63 - 1: raise PErr('AX-E0003')
        if k == 'lower':
            if v in KW: k = 'kw'
            elif v == '_': k = 'wild'
        out.append((k, v))
    out.append(('eof', ''))
    return out
class P:
    def __init__(s, src): s.t = lex(src); s.i = 0
    def pk(s, o=0): return s.t[s.i + o]
    def at(s, v, o=0): return s.t[s.i + o][1] == v and s.t[s.i + o][0] in ('op', 'kw')
    def kind(s, k, o=0): return s.t[s.i + o][0] == k
    def eat(s, v):
        if not s.at(v): raise PErr('AX-E0002 expected %r got %r at tok %d' % (v, s.pk()[1], s.i))
        s.i += 1
    def take(s, k):
        if not s.kind(k): raise PErr('AX-E0002 expected %s got %r at tok %d' % (k, s.pk()[1], s.i))
        s.i += 1; return s.t[s.i - 1][1]
    def sep(s, f, close):
        xs = []
        if not s.at(close):
            xs.append(f())
            while s.at(','): s.eat(','); xs.append(f())
        s.eat(close); return xs
    def program(s):
        items = []
        while not s.kind('eof'):
            if s.at('type'): items.append(s.type_decl())
            elif s.at('fn'): items.append(s.fn_decl())
            elif s.at('test'): s.eat('test'); items.append(('Test', s.take('str'), s.block()))
            else: raise PErr('AX-E0002 item')
        return ('Program', items)
    def field(s): n = s.take('lower'); s.eat(':'); return (n, s.type())
    def type_decl(s):
        s.eat('type'); n = s.take('upper'); s.eat('=')
        if s.at('{'): s.eat('{'); return ('TypeRecord', n, s.sep(s.field, '}'))
        vs = [s.variant()]
        while s.at('|'): s.eat('|'); vs.append(s.variant())
        return ('TypeUnion', n, vs)
    def variant(s):
        n = s.take('upper'); fs = []
        if s.at('('): s.eat('('); fs = s.sep(s.field, ')')
        return (n, fs)
    def param(s):
        n = s.take('lower'); t = None
        if s.at(':'): s.eat(':'); t = s.type()
        return (n, t)
    def fn_decl(s):
        s.eat('fn'); n = s.take('lower'); s.eat('('); ps = s.sep(s.param, ')'); r = None; io = False
        if s.at('->'): s.eat('->'); r = s.type()
        if s.at('!'): s.eat('!'); s.eat('io'); io = True
        return ('Fn', n, ps, r, io, s.block())
    def type(s):
        if s.at('('):
            s.eat('('); ps = s.sep(s.type, ')'); s.eat('->'); return ('TFn', ps, s.type())
        n = s.take('upper'); a = []
        if s.at('['): s.eat('['); a = s.sep(lambda: ('TDim', s.take('int')) if s.kind('int') else s.type(), ']')
        return ('T', n, a)
    def block(s):
        s.eat('{'); st = []
        while True:
            if s.at('let'):
                s.eat('let'); n = s.take('wild') if s.kind('wild') else s.take('lower'); t = None
                if s.at(':'): s.eat(':'); t = s.type()
                s.eat('='); e = s.expr(); s.eat(';'); st.append(('Let', n, t, e)); continue
            e = s.expr()
            if s.at(';'): s.eat(';'); st.append(('ExprStmt', e)); continue
            s.eat('}'); return ('Block', st, e)
    def expr(s): return s.binl(0)
    LV = [['||'], ['&&'], None, ['+', '-', '++'], ['*', '/', '%']]
    def binl(s, lvl):
        if lvl == 5: return s.unary()
        if lvl == 2:
            l = s.binl(3)
            for op in ['==', '!=', '<=', '>=', '<', '>']:
                if s.at(op):
                    s.eat(op); r = s.binl(3)
                    if any(s.at(o) for o in ['==', '!=', '<=', '>=', '<', '>']): raise PErr('AX-E0002 chained comparison')
                    return ('Bin', op, l, r)
            return l
        l = s.binl(lvl + 1)
        while any(s.at(o) for o in s.LV[lvl]):
            op = s.pk()[1]; s.i += 1; l = ('Bin', op, l, s.binl(lvl + 1))
        return l
    def unary(s):
        if s.at('-') or s.at('!'): op = s.pk()[1]; s.i += 1; return ('Un', op, s.unary())
        return s.postfix()
    def arg(s):
        if s.kind('lower') and s.at(':', 1): n = s.take('lower'); s.eat(':'); return ('Named', n, s.expr())
        return s.expr()
    def postfix(s):
        e = s.primary()
        while True:
            if s.at('('): s.eat('('); e = ('Call', e, s.sep(s.arg, ')'))
            elif s.at('.'): s.eat('.'); e = ('Field', e, s.take('lower'))
            elif s.at('?'): s.eat('?'); e = ('Try', e)
            elif s.at('with'):
                s.eat('with'); s.eat('(')
                def na(): n = s.take('lower'); s.eat(':'); return ('Named', n, s.expr())
                e = ('With', e, s.sep(na, ')'))
            else: return e
    def primary(s):
        k, v = s.pk()
        if k in ('int', 'float', 'str'): s.i += 1; return (k, v)
        if s.at('true') or s.at('false'): s.i += 1; return ('bool', v)
        if s.at('('):
            if s.at(')', 1): s.i += 2; return ('unit',)
            s.eat('('); e = s.expr(); s.eat(')'); return ('Paren', e)
        if s.at('['): s.eat('['); return ('Arr', s.sep(s.expr, ']'))
        if k == 'lower': s.i += 1; return ('Var', v)
        if k == 'upper': s.i += 1; return ('Ctor', v)
        if s.at('if'): return s.if_expr()
        if s.at('match'):
            s.eat('match'); e = s.expr(); s.eat('{'); arms = []
            while True:
                p = s.pattern(); s.eat('=>'); b = s.block() if s.at('{') else s.expr(); s.eat(','); arms.append((p, b))
                if s.at('}'): s.eat('}'); return ('Match', e, arms)
        if s.at('for'):
            s.eat('for'); x = s.take('lower'); s.eat('in'); it = s.expr(); s.eat('fold'); a = s.take('lower'); t = None
            if s.at(':'): s.eat(':'); t = s.type()
            s.eat('='); init = s.expr(); return ('For', x, it, a, t, init, s.block())
        if s.at('fn'):
            s.eat('fn'); s.eat('('); ps = s.sep(s.param, ')'); r = None
            if s.at('->'): s.eat('->'); r = s.type()
            return ('Lambda', ps, r, s.block())
        raise PErr('AX-E0002 unexpected %r at tok %d' % (v, s.i))
    def if_expr(s):
        s.eat('if'); c = s.expr(); t = s.block(); s.eat('else')
        return ('If', c, t, s.if_expr() if s.at('if') else s.block())
    def pattern(s):
        k, v = s.pk()
        if k == 'wild': s.i += 1; return ('PWild',)
        if k == 'lower': s.i += 1; return ('PVar', v)
        if s.at('-'): s.eat('-'); return ('PLit', ('neg', s.take('int')))
        if k in ('int', 'str'): s.i += 1; return ('PLit', (k, v))
        if s.at('true') or s.at('false'): s.i += 1; return ('PLit', ('bool', v))
        if s.at('(') and s.at(')', 1): s.i += 2; return ('PLit', ('unit',))
        n = s.take('upper'); a = []
        if s.at('('): s.eat('('); a = s.sep(s.pattern, ')')
        return ('PCtor', n, a)
def parse(src):
    p = P(src); return p.program()
if __name__ == '__main__':
    for f in sys.argv[1:]:
        try: parse(open(f).read()); print('PARSE OK', f)
        except PErr as e: print('PARSE ERR', f, e)
