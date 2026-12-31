"""Replay measured AI outputs: one JSONL row per model response, no fabricated timing."""
import argparse,json,subprocess,tempfile,time,statistics,shutil
from pathlib import Path
import numpy as np
from benchmark_v07 import compile_source,CASES
from native import emit_executable

VALUES={'x':np.array([[1.,2.],[3.,4.]]),'w':np.array([[5.,6.],[7.,8.]]),'b':np.array([[1.,0.],[0.,1.]])}
EXPECTED={'linear':VALUES['x']@VALUES['w']+VALUES['b'],'mixed':(VALUES['x']@VALUES['w']+VALUES['b'])*VALUES['x'],'branch':(VALUES['x']@VALUES['w'])+(VALUES['x']*VALUES['b'])}

def prompt(case,kind):
 fmt={'text':'Return only a text expression using x, w, b and operators @ + *.','json':'Return only JSON with inputs ["x","w","b"], nodes as [op,left,right], and output. Ops: matmul, add, mul. References start with inputs.','compact':'Return only compact graph. Inputs x,w,b are references 0,1,2. M=matmul, A=add, P=elementwise multiply. Each operation creates the next reference. Single digits or {10} for larger references. Last operation is output unless O<ref> is supplied.'}[kind]
 task={'linear':'Compute x @ w + b.','mixed':'Compute (x @ w + b) * x.','branch':'Compute (x @ w) + (x * b).'}[case]
 return task+' '+fmt

def verify(case,kind,source,cc):
 p=compile_source(kind,source)
 with tempfile.TemporaryDirectory() as td:
  c=Path(td)/'p.c'; exe=Path(td)/'p'; c.write_text(emit_executable(p))
  subprocess.run([cc,'-O2',str(c),'-o',str(exe)],check=True,capture_output=True)
  data=b''.join(VALUES[n].astype(np.float64).tobytes() for n in p.input_order)
  r=subprocess.run([str(exe)],input=data,capture_output=True,check=True)
  actual=np.frombuffer(r.stdout,dtype=np.float64).reshape(2,2)
  return bool(np.allclose(actual,EXPECTED[case],rtol=1e-12,atol=1e-12))

def main():
 a=argparse.ArgumentParser(); a.add_argument('responses',nargs='?'); a.add_argument('--prompts',action='store_true'); args=a.parse_args()
 if args.prompts:
  print(json.dumps([{'case':c,'format':k,'prompt':prompt(c,k)} for c in CASES for k in ('text','json','compact')],indent=2)); return
 if not args.responses: a.error('provide JSONL responses or --prompts')
 cc=shutil.which('cc'); rows=[]
 for line in Path(args.responses).read_text().splitlines():
  r=json.loads(line); assert r['case'] in CASES and r['format'] in ('text','json','compact')
  assert r['generation_ms']>=0 and r['attempt']>=1
  start=time.perf_counter()
  try: ok=verify(r['case'],r['format'],r['source'],cc)
  except Exception: ok=False
  rows.append({**r,'correct':ok,'verification_ms':(time.perf_counter()-start)*1000})
 groups={}
 for r in rows: groups.setdefault((r['case'],r['format'],r['trial']),[]).append(r)
 for key,group in sorted(groups.items()):
  group.sort(key=lambda r:r['attempt']); success=next((i for i,r in enumerate(group) if r['correct']),None)
  if success is None: continue
  total=sum(r['generation_ms']+r['verification_ms'] for r in group[:success+1])
  print(json.dumps({'case':key[0],'format':key[1],'trial':key[2],'attempts_to_success':success+1,'verified_ms':total,'model':group[0]['model']}))
if __name__=='__main__': main()
