"""Phase 1A root-cause instrumentation on UNMODIFIED v07 compiler (monkeypatch counters only, no logic change).
Usage: python3 rootcause_instrument.py <path-to-axiom-dir>
Measures, for a+b+...(n symbolic 1-D inputs):
  - guards appended during lowering vs during final guard resolution (list growth while iterating)
  - resolve() calls on Broadcast terms per single resolve of the output shape (nesting-depth doubling)."""
import sys; sys.path.insert(0, sys.argv[1])
import compiler as C
from axiom import TensorSpec, Dim
calls = {'resolve_bc': 0}
orig_resolve = C.Solver.resolve
def counting_resolve(self, d):
    if isinstance(d, C.Broadcast): calls['resolve_bc'] += 1
    return orig_resolve(self, d)
C.Solver.resolve = counting_resolve
orig_ct = C.Compiler.compile_tree
names = 'abcdefghijklmn'
for n in (4, 6, 8, 10):
    spec = {c: TensorSpec((Dim(c.upper()),)) for c in names[:n]}
    phase = {}
    class S(C.Solver): pass
    real_solver = C.Solver
    holder = {}
    def mk():
        s = real_solver(); holder['s'] = s; return s
    C.Solver = mk
    try:
        # replicate compile_tree split: count guards after lowering by wrapping Program
        orig_prog = C.Program
        def prog(inputs, code, out, guards):
            phase['final_guard_list'] = len(guards); return orig_prog(inputs, code, out, guards)
        C.Program = prog
        orig_list_after_lower = {}
        calls['resolve_bc'] = 0
        p = C.Compiler(spec).compile('+'.join(names[:n]))
    finally:
        C.Solver = real_solver; C.Program = orig_prog
    s = holder['s']
    # single resolve of output shape on a fresh copy of the finished solver state
    out_shape_term = None
    # rebuild lowering only to measure lowering-phase guard count
    s2 = real_solver(); shape = (Dim('A'),)
    dims = [Dim(c.upper()) for c in names[:n]]
    acc = dims[0]; 
    for d in dims[1:]: acc = s2.broadcast(acc, d)
    after_lower = len(s2.guards)
    calls['resolve_bc'] = 0; s2.resolve(acc); one_resolve = calls['resolve_bc']
    print(f'n={n} guards_after_lowering={after_lower} solver.guards_at_end={len(s.guards)} final_guards={phase["final_guard_list"]} '
          f'resolve_calls_on_Broadcast_for_ONE_resolve_of_output_shape={one_resolve} unique_final={len(set(p.guards))}', flush=True)
