# Reproduce the M0 grammar checks: python3 checks/run_checks.py (from spec_v0.5/)
import glob, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from grammar_checker_throwaway import parse, PErr
fail = 0
for f in sorted(glob.glob('EXAMPLES/*.ax')) + sorted(glob.glob('EXAMPLES/errors/*.ax')):
    code = open(f[:-3] + '.code').read().strip() if f.startswith('EXAMPLES/errors') else None
    want_reject = code in ('AX-E0001', 'AX-E0002', 'AX-E0003', 'AX-E0004')
    try: parse(open(f).read()); ok = not want_reject
    except PErr as e: ok = want_reject
    print(('PASS ' if ok else 'FAIL ') + f + ('' if code is None else '  (expects ' + code + ')'))
    fail += not ok
bad = {
 'if without else': 'fn f(c: Bool) -> Int {\n  if c {\n    1\n  }\n}\n',
 'missing semicolon': 'fn f() -> Int {\n  let a = 1\n  a\n}\n',
 'record braces': 'fn f() -> Point {\n  Point { x: 1.0 }\n}\n',
 'arm without comma': 'fn f(n: Int) -> Int {\n  match n {\n    _ => 0\n  }\n}\n',
 'block without result': 'fn f() -> Unit {\n  let a = 1;\n}\n',
 'leading bar in union': 'type T = | A | B\n',
 'index syntax': 'fn f(xs: Array[Int]) -> Int {\n  xs[0]\n}\n',
 'io as a name': 'fn f(io: Int) -> Int {\n  io\n}\n',
}
good = {
 'else if chain': 'fn f(n: Int) -> Int {\n  if n < 0 {\n    -1\n  } else if n == 0 {\n    0\n  } else {\n    1\n  }\n}\n',
 'minus on next line is binary': 'fn f(a: Int, b: Int) -> Int {\n  a\n  - b\n}\n',
 'nested constructor pattern': 'fn f(o: Option[Result[Int, String]]) -> Int {\n  match o {\n    Some(Ok(n)) => n,\n    Some(Err(_)) => 0,\n    None => -1,\n  }\n}\n',
 'function type returning function': 'fn f() -> (Int) -> (Int) -> Int {\n  fn(a) { fn(b) { a + b } }\n}\n',
}
for n, s in bad.items():
    try: parse(s); print('FAIL accepted:', n); fail += 1
    except PErr: print('PASS rejected:', n)
for n, s in good.items():
    try: parse(s); print('PASS accepted:', n)
    except PErr as e: print('FAIL rejected:', n, e); fail += 1
print('ALL GRAMMAR CHECKS PASSED' if fail == 0 else '%d FAILED' % fail)
import subprocess
fail += subprocess.call([sys.executable, os.path.join(os.path.dirname(__file__), 'map_outputs_check.py')]) != 0
print('ALL CHECKS PASSED' if fail == 0 else 'CHECKS FAILED'); sys.exit(1 if fail else 0)
