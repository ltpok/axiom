# Reproduce the 0.5.1 self-checks: python3 checks/run_checks.py            (from spec_v0.5.1/)
# Run only the new 0009 conformance cases against another spec folder:
#   python3 checks/run_checks.py --target ../spec_v0.5     (expected to FAIL there; see CHECKS.md)
import glob, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(os.path.dirname(HERE)); sys.path.insert(0, HERE)
if '--target' in sys.argv:
    t = sys.argv[sys.argv.index('--target') + 1]
    sys.exit(subprocess.call([sys.executable, os.path.join(HERE, 'conformance_0009.py'), t]))
from ref_parser import parse, PErr
SYNTAX_CODES = ('AX-E0001', 'AX-E0002', 'AX-E0003', 'AX-E0004', 'AX-E0005')
fail = 0
for f in sorted(glob.glob('EXAMPLES/*.ax')) + sorted(glob.glob('EXAMPLES/errors/*.ax')):
    code = open(f[:-3] + '.code').read().strip() if f.startswith('EXAMPLES/errors') else None
    want = code if code in SYNTAX_CODES else 'accept'
    try: parse(open(f, newline='').read()); got = 'accept'
    except PErr as e: got = e.code
    ok = got == want
    print(('PASS ' if ok else 'FAIL ') + f + ('' if code is None else '  (expects ' + code + ', parser: ' + got + ')'))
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
for script in ('map_outputs_check.py', 'outputs_0051_check.py', 'conformance_0009.py', 'conformance_conditions.py', 'graph_migrate.py', 'conformance_0012.py'):
    fail += subprocess.call([sys.executable, os.path.join(HERE, script)]) != 0
print('ALL CHECKS PASSED' if fail == 0 else 'CHECKS FAILED'); sys.exit(1 if fail else 0)
