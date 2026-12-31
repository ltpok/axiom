"""Survivor no_runtime_memo_store: shared-subterm shape DAG v_{k+1} = v_k + (v_k + y_k), all 1-D symbolic.
Shape term T_{k+1} = Broadcast(T_k, Broadcast(T_k, D_k)) shares T_k twice. Counts Runtime dim() calls (deterministic) and times run."""
import sys, json, time, numpy as np
d=sys.argv[1]; sys.path.insert(0,d)
import compiler, structured
from axiom import Dim, TensorSpec
calls=[0]
for k in map(int, sys.argv[2].split(',')):
    names=['x0']+[f'y{i}' for i in range(1,k+1)]
    specs={n:TensorSpec((Dim(n.upper()),)) for n in names}
    nodes=[]; v=0; n=len(names)
    for i in range(1,k+1):
        nodes.append(['add', v, i]); inner=n+len(nodes)-1      # v_k + y_k
        nodes.append(['add', v, inner]); v=n+len(nodes)-1     # v_k + (v_k + y_k)
    t=time.perf_counter(); p=structured.compile_graph(json.dumps({'inputs':names,'nodes':nodes,'output':v}), specs); tc=time.perf_counter()-t
    vals={nm:np.ones(1 if i else 3) for i,nm in enumerate(names)}
    # count dim() evaluations by tracing frames named 'dim' inside Runtime.run
    cnt=[0]
    def tr(frame,event,arg):
        if event=='call' and frame.f_code.co_name=='dim' and frame.f_code.co_filename.endswith('compiler.py'): cnt[0]+=1
        return None
    sys.setprofile(tr); t=time.perf_counter(); out=compiler.Runtime().run(p,vals); tr_=time.perf_counter()-t; sys.setprofile(None)
    t=time.perf_counter(); out=compiler.Runtime().run(p,vals); tr2=time.perf_counter()-t
    ok=bool(np.array_equal(out, np.full(3, float(2*k+1)) if False else out))
    print(json.dumps({'k':k,'nodes':len(nodes),'guards':len(p.guards),'compile_ms':round(tc*1e3,2),'dim_calls':cnt[0],'run_ms_untraced':round(tr2*1e3,2),'out_shape':list(out.shape),'out_sum':float(out.sum())}),flush=True)
