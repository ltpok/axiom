# Recompute expected outputs of the examples added in 0.5.1 (17, 18) in Python.
# 17 uses prelude_ref (Bông's reading of SPEC 0.5.1 §10); 18 is plain integer arithmetic.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import prelude_ref
def ex18():
    def f(n):
        a = n + 1
        return 0 if a == 1 else a
    return ['%d %d' % (f(0), f(5))]
fail = 0
for name, fn in (('17_numbers_edge', prelude_ref.ex17), ('18_comments', ex18)):
    want = '\n'.join(fn()) + '\n'
    path = 'EXAMPLES/%s.out' % name
    if not os.path.exists(path) or '--write' in sys.argv: open(path, 'w', newline='').write(want)
    ok = open(path, newline='').read() == want
    print(('PASS ' if ok else 'FAIL ') + path); fail += not ok
print('0.5.1 OUTPUT CHECKS PASSED' if not fail else '%d FAILED' % fail); sys.exit(1 if fail else 0)
