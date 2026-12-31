# Independently recompute expected outputs of the Map examples (15, 16) in Python.
# Python dicts match the spec: insertion order, replace keeps position, delete+re-add goes to end.
import sys, os
os.chdir(os.path.join(os.path.dirname(__file__), '..'))
def lines_of(text):  # read_lines: LF or CRLF end a line; final ending adds no empty line
    out = text.split('\n')
    if out and out[-1] == '': out.pop()
    return [l[:-1] if l.endswith('\r') else l for l in out]
def ex15():
    counts = {}
    for line in lines_of(open('EXAMPLES/15_word_count.in', newline='').read()):
        for w in line.strip().split(' '):  # trim() then split on single space
            if w == '': continue
            counts[w.lower()] = counts.get(w.lower(), 0) + 1
    return [f'{k} {v}' for k, v in counts.items()] + [f'distinct: {len(counts)}']
def ex16():
    show = lambda m: ','.join(f'{k}={v}' for k, v in m.items())
    a = {}; a[3] = 'c'; a[1] = 'a'; a[2] = 'b'
    out = [show(a)]
    b = dict(a); b[3] = 'C'; out.append(show(b))
    c = dict(b); del c[3]; out.append(show(c))
    d = dict(c); d[3] = 'z'; out.append(show(d))
    out.append(show(d)); out.append(show(a))
    out.append(d.get(1, 'none') + ' ' + d.get(9, 'none'))
    out.append(' '.join(str(k) for k in d) + ' size ' + str(len(d)))
    return out
fail = 0
for name, fn in (('15_word_count', ex15), ('16_map_ops', ex16)):
    want = '\n'.join(fn()) + '\n'
    path = f'EXAMPLES/{name}.out'
    if not os.path.exists(path) or '--write' in sys.argv:
        open(path, 'w').write(want)
    ok = open(path).read() == want
    print(('PASS ' if ok else 'FAIL ') + path); fail += not ok
print('MAP OUTPUT CHECKS PASSED' if not fail else f'{fail} FAILED'); sys.exit(1 if fail else 0)
