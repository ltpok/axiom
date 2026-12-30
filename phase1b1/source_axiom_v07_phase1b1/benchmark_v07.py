"""Three-way benchmark. Optional real tiktoken encoding and external AI responses."""
import argparse, json, platform, statistics, subprocess, tempfile, time, shutil
from pathlib import Path
from axiom import TensorSpec
from compiler import Compiler
from structured import compile_graph
from compact import compile_compact
from native import emit_executable

SPECS={n:TensorSpec((2,2)) for n in ('x','w','b')}
CASES={
 'linear':('x @ w + b', [['matmul',0,1],['add',3,2]],'M01 A32'),
 'mixed':('(x @ w + b) * x',[['matmul',0,1],['add',3,2],['mul',4,0]],'M01 A32 P40'),
 'branch':('(x @ w) + (x * b)',[['matmul',0,1],['mul',0,2],['add',3,4]],'M01 P02 A34')}

def sources(case):
 t,n,c=CASES[case]
 return {'text':t,'json':json.dumps({'inputs':list(SPECS),'nodes':n,'output':len(SPECS)+len(n)-1},separators=(',',':')),'compact':c}

def compile_source(kind,src):
 return {'text':lambda:Compiler(SPECS).compile(src),'json':lambda:compile_graph(src,SPECS),'compact':lambda:compile_compact(src,SPECS)}[kind]()

def timing(fn,n):
 samples=[]
 for _ in range(n):
  start=time.perf_counter_ns(); fn(); samples.append((time.perf_counter_ns()-start)/1000)
 return {'median_us':round(statistics.median(samples),2),'p25_us':round(statistics.quantiles(samples,n=4)[0],2),'p75_us':round(statistics.quantiles(samples,n=4)[2],2)}

def run(iterations,native_iterations,encoding):
 try:
  import tiktoken
  tok=tiktoken.get_encoding(encoding)
 except Exception as e:
  tok=None; token_error=f'{type(e).__name__}: {e}'
 cc=shutil.which('cc')
 result={'environment':{'python':platform.python_version(),'platform':platform.platform(),'cc':subprocess.check_output([cc,'--version'],text=True).splitlines()[0] if cc else None},'tokenizer':encoding,'cases':{}}
 if not tok: result['tokenizer_error']=token_error
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp)
  for case in CASES:
   srcs=sources(case); row={}; result['cases'][case]=row
   programs={k:compile_source(k,v) for k,v in srcs.items()}
   baseline=programs['text']
   for k,p in programs.items():
    assert p.dump()==baseline.dump() and p.output==baseline.output
    src=srcs[k]
    for _ in range(50): compile_source(k,src)
    r={'source_bytes':len(src.encode()),'tokens':len(tok.encode(src)) if tok else None,
       'frontend':timing(lambda:compile_source(k,src),iterations)}
    if cc:
     cfile=tmp/f'{case}_{k}.c'; exe=tmp/f'{case}_{k}'; cfile.write_text(emit_executable(p))
     def build(): subprocess.run([cc,'-O2',str(cfile),'-o',str(exe)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
     r['cc_O2_only']=timing(build,native_iterations)
     def full():
      q=compile_source(k,src); cfile.write_text(emit_executable(q)); build()
     r['frontend_to_executable_O2']=timing(full,native_iterations)
    row[k]=r
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('--iterations',type=int,default=1000); p.add_argument('--native-iterations',type=int,default=15); p.add_argument('--encoding',default='o200k_base'); p.add_argument('--output',default='benchmark_v07_results.json'); a=p.parse_args()
 r=run(a.iterations,a.native_iterations,a.encoding); Path(a.output).write_text(json.dumps(r,indent=2)+'\n'); print(json.dumps(r,indent=2))
