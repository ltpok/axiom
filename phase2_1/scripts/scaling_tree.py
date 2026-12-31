"""Descriptive timing: compile_tree(load_graph(doubling n)) and text chain, median of 5. python3 scaling_tree.py <dir>"""
import sys, json, time, statistics; sys.path.insert(0, sys.argv[1])
from compiler import Compiler; from structured import load_graph; from axiom import TensorSpec
S2={n:TensorSpec((2,2)) for n in 'xwb'}
def med(f): ts=[]; [ (t:=time.perf_counter(), f(), ts.append(time.perf_counter()-t)) for _ in range(5)]; return round(statistics.median(ts)*1e3,3)
for n in [int(a) for a in sys.argv[2].split(',')]:
    src=json.dumps({'inputs':list(S2),'nodes':[['add',0,0]]+[['add',2+k,2+k] for k in range(1,n)],'output':2+n})
    print(json.dumps({'case':'compile_tree_doubling','n':n,'ms':med(lambda: Compiler(S2).compile_tree(load_graph(src,S2)))}))
for n in (100,400,900):
    src='+'.join(['x']*n); print(json.dumps({'case':'text_chain','n':n,'ms':med(lambda: Compiler(S2).compile(src))}))
