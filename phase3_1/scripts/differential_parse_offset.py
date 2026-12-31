"""Differential of the text parser, Phase 3 vs Phase 3.1 (item 4).
Usage: python3 differential_parse_offset.py <old_dir> <new_dir> N seed  -> writes parse_offset_diff_seed<seed>.json in cwd.
Allowed difference (declared): message 'Unexpected character at N' where N_new = N_old + length of the whitespace run
starting at N_old. Everything else (trees, other messages, codes, offsets) must be identical. Also checks that re '\\s'
and str.isspace agree on every code point (the fix relies on it)."""
import sys, json, random, importlib.util, re
def load(d, tag):
    sys.path.insert(0, d)
    spec = importlib.util.spec_from_file_location(tag, d + '/axiom.py'); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    sys.path.pop(0); return m
old, new = load(sys.argv[1], 'ax_old'), load(sys.argv[2], 'ax_new'); N = int(sys.argv[3]); seed = int(sys.argv[4])
R = random.Random(seed)
WS = [' ', '\t', '\n', '\x0b', '\x0c', '\r', '\x1c', '\x1f', '\x85', '\xa0', '\u2000', '\u2028', '\u3000']
ATOMS = ['x', 'w', 'b', 'xy', '_a1', '+', '*', '@', '(', ')', '$', '#', '-', '\u00e9', '1', '\x00']
st = dict(cases=0, both_ok_same=0, both_err_same=0, declared_offset_shift=0, mismatch=0, ws_class_disagree=0)
ex = []
def run(m, s):
    try: return ('ok', m.parse(s))
    except m.AxiomError as e: return ('err', str(e), getattr(e, 'code', None), getattr(e, 'offset', None))
    except RecursionError: return ('recursion',)
for cp in range(0x110000):
    c = chr(cp)
    if bool(re.fullmatch(r'\s', c)) != c.isspace(): st['ws_class_disagree'] += 1
for _ in range(N):
    parts = [R.choice(ATOMS) for _ in range(R.randint(0, 10))]
    s = ''.join(''.join(R.choice(WS) for _ in range(R.choice([0, 0, 1, 2, 3]))) + p for p in parts) + ''.join(R.choice(WS) for _ in range(R.randint(0, 2)))
    a, b = run(old, s), run(new, s); st['cases'] += 1
    if a == b: st['both_ok_same' if a[0] == 'ok' else 'both_err_same'] += 1; continue
    if a[0] == b[0] == 'err' and a[1].startswith('Unexpected character at') and a[2] == b[2] == 'PARSE_ERROR':
        n = a[3]; k = n + len(s[n:]) - len(s[n:].lstrip())
        if k > n and b[3] == k and b[1] == f'Unexpected character at {k}: {s[k]!r}': st['declared_offset_shift'] += 1; continue
    st['mismatch'] += 1
    if len(ex) < 10: ex.append({'src': s, 'old': repr(a), 'new': repr(b)})
out = {'old': sys.argv[1], 'new': sys.argv[2], 'N': N, 'seed': seed, 'stats': st, 'examples': ex}
json.dump(out, open(f'parse_offset_diff_seed{seed}.json', 'w'), indent=1); print(json.dumps(st))
