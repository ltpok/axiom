# Python reference for the 0.5.1 prelude rules touched by audit 0009 F1/F4 and task review (a)/(b).
# Author-written (Bông): it encodes Bông's reading of SPEC 0.5.1 §10, not an independent check.
import math, re
INT_MIN, INT_MAX = -2**63, 2**63 - 1
class AxRuntime(Exception): pass
def parse_int(s):
    if not re.fullmatch(r'-?[0-9]+', s): return ('Err', 'invalid Int')   # ASCII digits only
    v = int(s)
    return ('Ok', v) if INT_MIN <= v <= INT_MAX else ('Err', 'Int out of range')
def parse_float(s):
    if s in ('inf', '-inf', 'nan'): return ('Ok', float(s))
    if not re.fullmatch(r'-?[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?', s): return ('Err', 'invalid Float')
    x = float(s)  # correctly rounded, ties to even
    return ('Err', 'Float out of range') if math.isinf(x) else ('Ok', x)
def float_to_string(x): return 'nan' if x != x else repr(x)
def sqrt(x): return float('nan') if x < 0 else math.sqrt(x)   # IEEE: sqrt(-0.0) = -0.0
def ax_abs(n):
    if n == INT_MIN: raise AxRuntime('AX-R0001')
    return abs(n)
def split(s, sep):
    if sep == '': raise AxRuntime('AX-R0009')
    return s.split(sep)
def feq(a, b): return a == b   # Python float == is IEEE (nan != nan, 0.0 == -0.0)

TABLE = [  # (call, expected) — conformance vectors for M2 implementations
    ('parse_int("007")', ('Ok', 7)), ('parse_int("-0")', ('Ok', 0)), ('parse_int("+5")', ('Err', 'invalid Int')),
    ('parse_int(" 12")', ('Err', 'invalid Int')), ('parse_int("1_0")', ('Err', 'invalid Int')),
    ('parse_int("")', ('Err', 'invalid Int')), ('parse_int("-")', ('Err', 'invalid Int')),
    ('parse_int("9223372036854775807")', ('Ok', INT_MAX)), ('parse_int("9223372036854775808")', ('Err', 'Int out of range')),
    ('parse_int("-9223372036854775808")', ('Ok', INT_MIN)), ('parse_int("-9223372036854775809")', ('Err', 'Int out of range')),
    ('parse_int("\u0661")', ('Err', 'invalid Int')),
    ('parse_float("2")', ('Ok', 2.0)), ('parse_float("02.50")', ('Ok', 2.5)), ('parse_float("1e309")', ('Err', 'Float out of range')),
    ('parse_float("1e-9999")', ('Ok', 0.0)), ('parse_float(".5")', ('Err', 'invalid Float')), ('parse_float("1.")', ('Err', 'invalid Float')),
    ('float_to_string(parse_float("-0.0"))', '-0.0'), ('float_to_string(parse_float("nan"))', 'nan'),
    ('float_to_string(1e16)', '1e+16'), ('float_to_string(1e15)', '1000000000000000.0'), ('float_to_string(1e-05)', '1e-05'),
    ('float_to_string(0.0001)', '0.0001'), ('float_to_string(0.1 + 0.2)', '0.30000000000000004'),
    ('float_to_string(sqrt(-1.0))', 'nan'), ('float_to_string(sqrt(-0.0))', '-0.0'),
    ('split("", ",")', ['']), ('split("a,,b", ",")', ['a', '', 'b']), ('split(",", ",")', ['', '']),
    ('feq(sqrt(-1.0), sqrt(-1.0))', False), ('feq(0.0, -0.0)', True),
    ('ax_abs(-9223372036854775808)', 'AX-R0001'),
]
def run_table():
    fails = []
    for call, want in TABLE:
        try:
            got = eval(call)
            if isinstance(got, tuple) and got[0] == 'Ok' and isinstance(got[1], float): got = ('Ok', got[1]) if got[1] == got[1] else ('Ok', 'nan')
            if call.startswith('float_to_string(parse_float'):
                got = float_to_string(eval(call[len('float_to_string('):-1])[1])
        except AxRuntime as e: got = str(e)
        if got != want: fails.append((call, want, got))
    return fails
def ex17():
    out = [str(INT_MIN)]
    show_i = lambda r: str(r[1]) if r[0] == 'Ok' else 'Err ' + r[1]
    show_f = lambda r: float_to_string(r[1]) if r[0] == 'Ok' else 'Err ' + r[1]
    for s in ["007", "-0", "+5", " 12", "1_0", "9223372036854775808", "-9223372036854775808", ""]:
        out.append(s + ' -> ' + show_i(parse_int(s)))
    for s in ["2", "02.50", "1e-3", "inf", "-inf", "nan", "1e309", "1e-9999", "-0.0", ".5"]:
        out.append(s + ' -> ' + show_f(parse_float(s)))
    out.append(float_to_string(sqrt(-1.0)))
    out.append(float_to_string(-0.0))
    out.append(float_to_string(1.0e16) + ' ' + float_to_string(1.0e15))
    out.append(str(feq(sqrt(-1.0), sqrt(-1.0))).lower() + ' ' + str(feq(0.0, -0.0)).lower())
    out.append('%d %d' % (len(split('', ',')), len(split('a,,b', ','))))
    return out
if __name__ == '__main__':
    f = run_table(); print('prelude table:', len(TABLE) - len(f), '/', len(TABLE), f)
    print('\n'.join(ex17()))
