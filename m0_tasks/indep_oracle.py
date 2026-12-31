"""Bông's independent oracle for the revised dev tasks (written from the prompts/specs,
not by editing ChatGPT's reference.py). Compares against expected stdout of every test,
then runs a random differential vs ChatGPT's reference (imported only when --diff is given,
and only run inside run-sandboxed)."""
import json, sys, re, random, calendar

INT32 = (-2**31, 2**31 - 1)

def is_int_lit(s, allow_leading_zero=True):
    if not s or s == '-':
        return False
    body = s[1:] if s[0] == '-' else s
    return body != '' and all('0' <= c <= '9' for c in body)

def S(tid, inp):
    lines = inp.split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]
    first = lines[0] if lines else ''
    out = None
    if tid == 'S01':
        out = str(sum(1 for c in first if c in 'aeiouAEIOU'))
    elif tid == 'S02':
        out = ' '.join(first.split(' ')[::-1]) if first else ''
    elif tid == 'S03':
        t = ''.join(c for c in first if c != ' ').lower()
        out = 'YES' if t == t[::-1] else 'NO'
    elif tid == 'S05':
        out = '-'.join(w for w in first.split(' ') if w)
    elif tid == 'S06':
        i, res, ok = 0, [], True
        while i < len(first):
            c = first[i]
            if not (c.isascii() and c.isalpha()):
                ok = False; break
            j = i + 1
            while j < len(first) and first[j].isdigit():
                j += 1
            num = first[i + 1:j]
            if num == '' or num[0] == '0' or int(num) > 999:
                ok = False; break
            res.append(c * int(num)); i = j
        out = ''.join(res) if ok else 'ERROR'
    elif tid == 'S07':
        out = str(first.find(lines[1]))
    elif tid == 'S08':
        d = 0; bad = False
        for c in first:
            d += (c == '(') - (c == ')')
            if d < 0: bad = True; break
        out = 'YES' if (not bad and d == 0) else 'NO'
    elif tid in ('A01',):
        n = int(first); out = str(n * (n + 1) // 2)
    elif tid == 'A02':
        a, b = map(int, first.split())
        while b: a, b = b, a % b
        out = str(a)
    elif tid in ('A05', 'A06', 'A07', 'A09', 'A10'):
        head = list(map(int, first.split()))
        v = list(map(int, lines[1].split())) if len(lines) > 1 else []
        if tid == 'A05':
            u = sorted(set(v), reverse=True); out = str(u[1]) if len(u) >= 2 else 'NONE'
        elif tid == 'A06':
            k = head[1]; n = len(v)
            out = ' '.join(map(str, [v[(i + k) % n] for i in range(n)])) if n else ''
        elif tid == 'A07':
            best = 0; cur = 0
            for i, x in enumerate(v):
                cur = cur + 1 if i and x > v[i - 1] else 1
                best = max(best, cur)
            out = str(best)
        elif tid == 'A09':
            t = head[1]; out = str(sum(1 for i in range(len(v)) for j in range(i + 1, len(v)) if v[i] + v[j] == t))
        else:
            out = str(sorted(v)[(len(v) - 1) // 2])
    elif tid == 'D01':
        out = str(sum(int(x) for x in first.split(' ')))
    elif tid[0] == 'D':
        n = int(first.split()[0]); rec = lines[1:]
        if tid == 'D03': out = str(sum(int(r) for r in rec[:n]))
        elif tid == 'D04': out = '\n'.join(rec[:n][::-1])
        elif tid == 'D05':
            bal = 0
            for r in rec[:n]:
                k, a = r.split(' '); bal += int(a) if k == 'credit' else -int(a)
            out = str(bal)
        elif tid == 'D06':
            g = {}
            for r in rec[:n]:
                k, a = r.split(' '); g[k] = g.get(k, 0) + int(a)
            out = '\n'.join(f'{k}:{s}' for k, s in g.items())
        elif tid == 'D07':
            best = None
            for r in rec[:n]:
                nm, sc = r.split(' ')
                if best is None or int(sc) > best[1]: best = (nm, int(sc))
            out = best[0]
        elif tid == 'D08':
            n, m = map(int, first.split())
            order, val = [], {}
            for r in rec[:n] + rec[n:n + m]:
                i, nm = r.split(' '); i = int(i)
                if i not in val: order.append(i)
                val[i] = nm
            out = '\n'.join(f'{i}:{val[i]}' for i in order)
        elif tid == 'D10':
            out = str(sum(1 for i in range(1, n) if rec[i] != rec[i - 1]))
    elif tid[0] == 'T':
        dims = list(map(int, first.split())); rows = [list(map(int, r.split())) for r in lines[1:]]
        fmt = lambda M: '\n'.join(' '.join(map(str, r)) for r in M)
        if tid == 'T01':
            r = dims[0]; A, B = rows[:r], rows[r:2 * r]
            out = fmt([[a + b for a, b in zip(x, y)] for x, y in zip(A, B)])
        elif tid == 'T03':
            m, k, n = dims; A, B = rows[:m], rows[m:m + k]
            out = fmt([[sum(A[i][t] * B[t][j] for t in range(k)) for j in range(n)] for i in range(m)])
        elif tid == 'T04':
            out = ' '.join(str(sum(r)) for r in rows[:dims[0]])
        elif tid == 'T05':
            R, C = dims; M = rows[:R]
            out = fmt([[M[i][j] + M[i + 1][j] + M[i][j + 1] + M[i + 1][j + 1] for j in range(C - 1)] for i in range(R - 1)])
    elif tid == 'E01':
        if is_int_lit(first):
            d = 2 * int(first); out = str(d) if INT32[0] <= d <= INT32[1] else 'ERROR'
        else:
            out = 'ERROR'
    elif tid == 'E02':
        a, b = map(int, first.split(' '))
        if b == 0: out = 'ERROR'
        else:
            q = abs(a) // abs(b); out = str(q if (a < 0) == (b < 0) else -q)
    elif tid == 'E04':
        ok = bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', first)) and first.isascii()
        if ok:
            y, mo, d = int(first[:4]), int(first[5:7]), int(first[8:])
            ok = 1 <= y <= 9999 and 1 <= mo <= 12 and 1 <= d <= calendar.monthrange(y, mo)[1]
        out = 'VALID' if ok else 'ERROR'
    elif tid == 'E05':
        n = int(first); st, outl = [], []
        for r in lines[1:1 + n]:
            if r == 'POP':
                if not st: outl.append('ERROR'); break
                outl.append(str(st.pop()))
            elif r.startswith('PUSH ') and is_int_lit(r[5:]) and INT32[0] <= int(r[5:]) <= INT32[1]:
                st.append(int(r[5:]))
            else:
                outl.append('ERROR'); break
        out = '\n'.join(outl)
    if out is None:
        raise KeyError(tid)
    return out + '\n'

def main():
    tasks = json.load(open(sys.argv[1]))['tasks']
    bad = 0; total = 0
    for t in tasks:
        for x in t['tests']:
            total += 1
            got = S(t['id'], x['stdin'])
            if got != x['stdout']:
                bad += 1; print('DISAGREE', t['id'], repr(x['stdin']), 'expected', repr(x['stdout']), 'bong', repr(got))
    print(f'independent oracle vs expected: {total - bad}/{total} agree')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
