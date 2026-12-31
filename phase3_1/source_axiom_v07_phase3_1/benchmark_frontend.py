"""Frontend-only benchmark; no claim about native code generation."""
import json, platform, statistics, time
from axiom import TensorSpec
from compiler import Compiler
from structured import compile_graph
spec={n:TensorSpec((2,2)) for n in ('x','w','b')}
g=json.dumps({'inputs':list(spec),'nodes':[['matmul',0,1],['add',3,2]],'output':4},separators=(',',':'))
s='x @ w + b'
for label,fn in [('text',lambda:Compiler(spec).compile(s)),('json',lambda:compile_graph(g,spec))]:
    for _ in range(100): fn()
    times=[]
    for _ in range(1000):
        t=time.perf_counter_ns(); fn(); times.append((time.perf_counter_ns()-t)/1000)
    print(f'{label}: median={statistics.median(times):.2f} us, source_bytes={len(s if label=="text" else g)}')
print(platform.python_version(),platform.machine())
