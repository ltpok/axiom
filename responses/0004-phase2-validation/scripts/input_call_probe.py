"""Survivor input_key_not_cached: count _Lowering.input calls per (lowering instance, name). Instance tagged with a
serial number (id() is reused after GC). Mutant is observable only if some count > 1."""
import sys, unittest, collections, itertools
sys.path.insert(0,'.')
import compiler
orig=compiler._Lowering.input; C=collections.Counter(); tot=[0]; serial=itertools.count()
def spy(self,name):
    if not hasattr(self,'_probe_serial'): self._probe_serial=next(serial)
    C[(self._probe_serial,name)]+=1; tot[0]+=1; return orig(self,name)
compiler._Lowering.input=spy
s=unittest.defaultTestLoader.discover('.', pattern='test_*.py')
r=unittest.TextTestRunner(stream=open('/dev/null','w')).run(s)
import json, structured, compact, random
from axiom import Dim, TensorSpec
R=random.Random(1)
for t in range(3000):
    k=R.randint(1,4); names=[f'i{j}' for j in range(k)]; specs={n:TensorSpec((R.choice([1,2,Dim('A'),Dim('B')]),)) for n in names}
    nodes=[]
    for m in range(R.randint(1,12)):
        top=k+len(nodes); nodes.append([R.choice(['add','mul']),R.randrange(top),R.randrange(top)])
    for f in (lambda: structured.compile_graph(json.dumps({'inputs':names,'nodes':nodes,'output':k+len(nodes)-1}),specs),
              lambda: compiler.Compiler(specs).compile('+'.join(R.choice(names) for _ in range(R.randint(1,8))))):
        try: f()
        except Exception: pass
print('suite', r.testsRun, 'ok' if r.wasSuccessful() else 'FAIL', '| input() calls', tot[0], 'distinct (lowering,name)', len(C), 'max calls per (lowering,name)', max(C.values()))
