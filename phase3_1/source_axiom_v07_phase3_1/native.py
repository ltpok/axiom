"""Experimental static rank-2 float64 C source emitter; no dynamic loading."""
from compiler import Broadcast
from axiom import Dim, AxiomError

def emit_c(p):
    for i in p.code:
        if i.dtype!='float64' or len(i.shape)!=2 or any(type(d)!=int for d in i.shape):
            raise AxiomError('Native subset requires static rank-2 float64', code='NATIVE_UNSUPPORTED')
    for g in p.guards:
        if type(g.left) is not int or type(g.right) is not int:
            raise AxiomError('Native subset requires statically proven guards', code='NATIVE_UNSUPPORTED')
        a,b=g.left,g.right
        if (g.kind=='equal' and a!=b) or (g.kind=='broadcast' and a!=b and a!=1 and b!=1):
            raise AxiomError('Native subset has contradictory guard', code='NATIVE_CONTRADICTORY_GUARD')
    lines=['#include <stddef.h>', '#include <stdint.h>', 'void axiom_run(const double **in, double **v) {']
    input_index={name:index for index,name in enumerate(p.input_order)}
    if any(i.shape[0]*i.shape[1]==0 for i in p.code): lines.append('  (void)in; (void)v;')  # L1: all-empty programs use neither
    for i in p.code:
        n,m=i.shape
        if n*m==0:  # L1: empty tensor, nothing to compute; validation above still ran
            if i.op not in ('input','add','mul','matmul'): raise AxiomError('Unsupported native opcode', code='NATIVE_UNSUPPORTED')
            if i.op in ('add','mul'):
                a,b=(p.code[j] for j in i.args)
                if a.shape!=i.shape or b.shape!=i.shape: raise AxiomError('Native elementwise broadcasting unsupported', code='NATIVE_UNSUPPORTED')
            lines.append(f'  /* %{i.id} {i.op}: empty ({n}x{m}) */'); continue
        if i.op=='input':
            lines.append(f'  for(size_t q=0;q<{n*m};q++) v[{i.id}][q]=in[{input_index[i.name]}][q];'); 
        elif i.op in ('add','mul'):
            a,b=(p.code[j] for j in i.args)
            if a.shape!=i.shape or b.shape!=i.shape: raise AxiomError('Native elementwise broadcasting unsupported', code='NATIVE_UNSUPPORTED')
            op='+' if i.op=='add' else '*'
            lines.append(f'  for(size_t q=0;q<{n*m};q++) v[{i.id}][q]=v[{a.id}][q]{op}v[{b.id}][q];')
        elif i.op=='matmul':
            a,b=(p.code[j] for j in i.args); k=a.shape[1]
            if k==0:  # L1: empty inner dimension, result is all zeros
                lines.append(f'  for(size_t q=0;q<{n*m};q++) v[{i.id}][q]=0;'); continue
            lines.append(f'  for(size_t r=0;r<{n};r++) for(size_t c=0;c<{m};c++) {{ double s=0; for(size_t k=0;k<{k};k++) s+=v[{a.id}][r*{k}+k]*v[{b.id}][k*{m}+c]; v[{i.id}][r*{m}+c]=s; }}')
        else: raise AxiomError('Unsupported native opcode', code='NATIVE_UNSUPPORTED')
    return '\n'.join(lines+['}'])+'\n'


def emit_executable(p):
    """Generate a standalone process: raw float64 inputs in declaration order, raw output."""
    kernel=emit_c(p)
    counts=[i.shape[0]*i.shape[1] for i in p.code]
    used={i.name for i in p.code if i.op=='input'}
    if used!=set(p.input_order):
        raise AxiomError('Standalone ABI requires every declared input to be used', code='NATIVE_ABI_UNUSED_INPUT')
    lines=[kernel,'#include <stdio.h>','#include <stdlib.h>',
           'int main(void) {','  const double *in['+str(max(1,len(p.input_order)))+'];',
           '  double *v['+str(max(1,len(counts)))+'];']
    for i,n in enumerate(counts):
        lines+= [f'  v[{i}]=malloc(({max(1,n)})*sizeof(double));',
                 f'  if(!v[{i}]) return 2;']
    for j,name in enumerate(p.input_order):
        i=next(i for i in p.code if i.op=='input' and i.name==name)
        n=counts[i.id]
        lines += [f'  in[{j}]=v[{i.id}];',
                  f'  if(fread(v[{i.id}],sizeof(double),{n},stdin)!={n}) return 3;']
    lines += ['  if(getchar()!=EOF) return 4;', '  axiom_run(in,v);',
              f'  if(fwrite(v[{p.output}],sizeof(double),{counts[p.output]},stdout)!={counts[p.output]}) return 5;']
    lines += [f'  free(v[{i}]);' for i in range(len(counts))]
    return '\n'.join(lines+['  return 0;','}'])+'\n'
