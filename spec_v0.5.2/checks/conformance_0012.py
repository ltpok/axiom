# Spec 0.5.2 checks for the audit-0012 findings (author-run, Bông, 2026-12-31). AUTHOR-VERIFIED ONLY.
# Usage: python3 checks/conformance_0012.py [TARGET_SPEC_DIR]    (default: this folder)
# Pre-registered: on ../spec_v0.5.1 the K1 / F7 / C1 normative-text checks FAIL (reproduces the findings);
# on spec_v0.5.2 everything PASSES. The experiment parts (R*, M*) run on this folder's own parser/graph tools.
import glob, json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SPEC_DIR = os.path.dirname(HERE)
TARGET = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else SPEC_DIR
sys.path.insert(0, HERE)
from ref_parser import parse, PErr
import graph_check as G
from conformance_conditions import canonical_ids, select

def doc(name): return open(os.path.join(TARGET, name), encoding='utf-8').read()

def main():
    res = []
    # ---- K1 / F3 / F2: normative text (reproduction on 0.5.1, fix on 0.5.2) ----
    gi, dg = doc('GRAPH_IR.md'), doc('DIAGNOSTICS.md')
    res.append(('K1-no-submitted-id-diagnostics', 'diagnostics report the submitted ids' not in gi and 'uses the ids of the submitted graph' not in dg,
                'GRAPH_IR/DIAGNOSTICS no longer tell graph diagnostics to use submitted ids'))
    res.append(('K1-canonicalize-before-semantics', 'renumbered to canonical ids' in gi, 'GRAPH_IR §6 renumbers after the tree check'))
    res.append(('K1-schema-errors-null', 'node_id` is `null` for every graph error of steps 1–4' in gi, 'pre-canonical schema errors carry no node id'))
    # ---- F7 / C7: lambda argument whose expected parameter type is still unknown ----
    res.append(('F7-unknown-expected-param', 'shares that unknown' in dg, 'DIAGNOSTICS 3b says what the lambda parameter gets'))
    res.append(('F7-example-code-location', '`map(xs, fn(e) { e.key })`' in dg and 'AX-E0204 at the field access `e.key`' in dg,
                'ChatGPT example has an exact code + node'))
    # ---- C1: LL(2) no longer a normative claim ----
    gr = doc('GRAMMAR.ebnf')
    res.append(('C1-ll2-informative', 'informative' in gr.split('*)')[0] and 'not normative' in gr.split('*)')[0], 'GRAMMAR header marks the LL(2) note informative'))
    # ---- F5: exhaustive comment-position experiment on this folder's parser (author tool) ----
    sc = G.load_schema(os.path.join(SPEC_DIR, 'GRAPH_IR.md'))
    exs = [f for f in sorted(glob.glob(os.path.join(SPEC_DIR, 'EXAMPLES', '*.ax')))]
    tried = kept = lost = changed = rt_bad = 0; bad = []
    def count(a):
        if isinstance(a, dict): return len(a.get('comments', [])) + len(a.get('trailing_comments', [])) + sum(count(v) for v in a.values())
        if isinstance(a, list): return sum(count(x) for x in a)
        return 0
    for f in exs:
        src = open(f, newline='').read()
        try: base = parse(src)
        except PErr: continue
        n0 = count(base); lines = src.split('\n')
        for i in range(len(lines) + 1):
            for variant in ('own', 'eol'):
                if variant == 'own': new = lines[:i] + ['// probe'] + lines[i:]
                else:
                    if i >= len(lines) or not lines[i].strip() or '//' in lines[i] or '"' in lines[i]: continue
                    new = lines[:i] + [lines[i] + ' // probe'] + lines[i + 1:]
                s2 = '\n'.join(new); tried += 1
                try: a = parse(s2)
                except PErr as e: lost += 1; bad.append((os.path.basename(f), i, variant, 'reject ' + e.code)); continue
                if count(a) != n0 + 1: lost += 1; bad.append((os.path.basename(f), i, variant, 'comment count')); continue
                strip = json.loads(json.dumps(a), object_hook=lambda d: {k: v for k, v in d.items() if k not in ('comments', 'trailing_comments')})
                bstrip = json.loads(json.dumps(base), object_hook=lambda d: {k: v for k, v in d.items() if k not in ('comments', 'trailing_comments')})
                if strip != bstrip: changed += 1; bad.append((os.path.basename(f), i, variant, 'meaning changed')); continue
                if G.roundtrip(a, sc, '0.5.1') is not None: rt_bad += 1; bad.append((os.path.basename(f), i, variant, 'graph round-trip')); continue
                kept += 1
    res.append(('F5-comment-every-line-position', tried > 0 and kept == tried,
                '%d insertions (own-line before every line + end-of-line), kept %d, lost %d, meaning changed %d, round-trip bad %d %s'
                % (tried, kept, lost, changed, rt_bad, bad[:3])))
    # ---- K1 experiment: same tree, arbitrary submitted ids -> same AST, same canonical ids, same selected diagnostic ----
    rng = random.Random(20261231); n_ok = n_all = 0; why = []
    for f in sorted(glob.glob(os.path.join(SPEC_DIR, 'EXAMPLES', '*.ax'))) + sorted(glob.glob(os.path.join(SPEC_DIR, 'EXAMPLES', 'errors', '*.ax'))):
        try: a = parse(open(f, newline='').read())
        except PErr: continue
        g = json.loads(json.dumps(G.to_graph(a, sc, '0.5.1')))
        for _ in range(5):
            n_all += 1
            h = json.loads(json.dumps(g)); old = [n['id'] for n in h['nodes']]
            new = rng.sample(range(2, 100 * len(old)), len(old)); m = dict(zip(old, new))
            refs = lambda v: m[v] if isinstance(v, int) and not isinstance(v, bool) else v
            for n in h['nodes']:
                kind = n['kind']; n['id'] = m[n['id']]
                for fn, ty, arr, opt in sc['kinds'][kind]:
                    if ty in G.PLAIN or ty == 'PLAINANY': continue
                    n[fn] = [m[x] for x in n[fn]] if arr else (None if n[fn] is None else m[n[fn]])
            h['root'] = m[h['root']]; rng.shuffle(h['nodes'])
            try: G.validate(h, sc, '0.5.1'); back = G.from_graph(h, sc)
            except G.GErr as e: why.append((os.path.basename(f), str(e))); continue
            if back != a or canonical_ids(back) != canonical_ids(a): why.append((os.path.basename(f), 'differs')); continue
            n_ok += 1
    res.append(('K1-renumbered-graphs-same-ast-and-ids', n_all > 0 and n_ok == n_all, '%d/%d renumbered+shuffled graphs give the same AST and canonical ids %s' % (n_ok, n_all, why[:2])))
    # 0012's literal counterexample: same tree, the erroneous node submitted as id 2 in one graph and 99 in another
    a = parse('fn f() -> Int {\n  y\n}\n'); ids = canonical_ids(a); path = 'items.0.body.result'
    g = json.loads(json.dumps(G.to_graph(a, sc, '0.5.1'))); cid = ids[path]; got = []
    for sub in (2, 99):
        h = json.loads(json.dumps(g)); free = iter(x for x in range(1000, 2000))
        m = {n['id']: (sub if n['id'] == cid else next(free)) for n in h['nodes']}
        for n in h['nodes']:
            n['id'] = m[n['id']]
            for fn, ty, arr, opt in sc['kinds'][n['kind']]:
                if ty in G.PLAIN or ty == 'PLAINANY': continue
                n[fn] = [m[x] for x in n[fn]] if arr else (None if n[fn] is None else m[n[fn]])
        h['root'] = m[h['root']]
        G.validate(h, sc, '0.5.1'); b2 = G.from_graph(h, sc); ph, code, pth = select([('names', 'AX-E0103', path)], canonical_ids(b2))
        got.append((code, canonical_ids(b2)[pth]))
    res.append(('K1-0012-counterexample', got[0] == got[1] == ('AX-E0103', cid), 'submitted id 2 -> %s, submitted id 99 -> %s (canonical)' % (got[0], got[1])))
    fails = [r for r in res if not r[1]]
    for cid, ok, det in res: print('%s %-40s %s' % ('PASS' if ok else 'FAIL', cid, det))
    print('CONFORMANCE 0012 target=%s: %d/%d passed, %d failed' % (os.path.basename(TARGET), len(res) - len(fails), len(res), len(fails)))
    return 1 if fails else 0

if __name__ == '__main__': sys.exit(main())
