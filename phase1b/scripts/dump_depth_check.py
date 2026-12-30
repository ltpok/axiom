"""Where does Program.dump() (dataclass repr of nested Broadcast) hit the recursion limit, in 1A and 1B?"""
import sys, time
sys.path.insert(0, sys.argv[1]); from axiom import TensorSpec, Dim; from compiler import Compiler, Runtime
import numpy as np
for n in (256, 300, 330, 400, 512):
    names = [f'i{k}' for k in range(n)]; sp = {c: TensorSpec((Dim(c.upper()),)) for c in names}
    t = time.perf_counter(); p = Compiler(sp).compile('+'.join(names)); ct = time.perf_counter() - t
    try: p.dump(); d = 'dump ok'
    except RecursionError: d = 'dump RAW RecursionError'
    try: Runtime().run(p, {c: np.ones(2) for c in names}); r = 'run ok'
    except RecursionError: r = 'run RAW RecursionError'
    print(sys.argv[2], n, f'compile {ct:.3f}s', d, r, flush=True)
