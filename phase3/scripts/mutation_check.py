"""Mutation check of Phase 3 code. Run on a COPY of the Phase 3 source dir: python3 mutation_check.py <copy_dir> [names]
Each mutant edits one spot (asserts the spot is unique), runs the full suite, restores the file."""
import sys, os, subprocess, shutil
d = sys.argv[1]
M = {
 # M1 / R4 dump
 'dump_names_ignored': ('compiler.py', "repr(i.name) if names and i.op==\"input\" else i.args", "i.args"),
 'term_repr_left_right_swapped': ('compiler.py', "f'Broadcast(left={cache[id(t.left)]}, right={cache[id(t.right)]})'", "f'Broadcast(left={cache[id(t.right)]}, right={cache[id(t.left)]})'"),
 'shape_repr_no_single_comma': ('compiler.py', "(',' if len(parts)==1 else '')", "''"),
 # M6 location
 'where_node_not_offset': ('compiler.py', "e.node=v-n if v>=n else None", "e.node=v"),
 'where_ignores_graph_flag': ('compiler.py', "if graph and e.value is None", "if e.value is None"),
 'where_overwrites_inner_location': ('compiler.py', "if graph and e.value is None: e.value=v", "if graph: e.value=v"),
 'finish_not_located': ('compiler.py', "            if e.value is None and getattr(e,'_instruction',None) is not None: where(e,low.origin[e._instruction])\n", ""),
 'origin_overwrite': ('compiler.py', "low.origin.setdefault(ins.id,v)", "low.origin.__setitem__(ins.id,v)"),
 'error_code_default_ignored': ('axiom.py', "        if code is not None: self.code = code\n", ""),
 'parse_offset_includes_ws': ('axiom.py', "starts.append(m.start(1))", "starts.append(m.start())"),
 # F1 (audit 0006) tree first-error order
 'f1_bad_raises_in_flatten': ('compiler.py', "        except AxiomError:\n            nodes.append((_BAD,None,None)); vid[id(t)]=('o',len(nodes)-1); keep.append(t); continue\n", "        except AxiomError: raise\n"),
 'f1_unknown_symbol_at_visit': ('compiler.py', "        if len(t)==3 and t[0]!='name' and _hashable(t[0]): return False", "        if len(t)==3 and t[0] in _SYMS: return False"),
 'f1_unknown_symbol_before_operands': ('compiler.py', "                    x=lower(a); y=lower(b)\n                    if op not in _SYMS: raise AxiomError('Invalid expression tree node', code='INVALID_TREE')  # after operands, as Phase 2\n", "                    if op not in _SYMS: raise AxiomError('Invalid expression tree node', code='INVALID_TREE')\n                    x=lower(a); y=lower(b)\n"),
 # L4
 'parse_end_not_rstripped': ('axiom.py', "end=len(source.rstrip())", "end=len(source)"),
 # L1
 'native_k0_no_zero_fill': ('native.py', "            if k==0:  # L1: empty inner dimension, result is all zeros\n                lines.append(f'  for(size_t q=0;q<{n*m};q++) v[{i.id}][q]=0;'); continue\n", ""),
 'native_no_void_line': ('native.py', "    if any(i.shape[0]*i.shape[1]==0 for i in p.code): lines.append('  (void)in; (void)v;')", "    pass"),
 'native_empty_skips_validation': ('native.py', "            if i.op in ('add','mul'):\n                a,b=(p.code[j] for j in i.args)\n                if a.shape!=i.shape or b.shape!=i.shape: raise AxiomError('Native elementwise broadcasting unsupported', code='NATIVE_UNSUPPORTED')\n            lines.append(f'  /* %{i.id} {i.op}: empty ({n}x{m}) */'); continue", "            lines.append(f'  /* %{i.id} {i.op}: empty ({n}x{m}) */'); continue"),
 # L2
 'structured_counts_chars': ('structured.py', "size = len(source.encode('utf-8'))", "size = len(source)"),
 'structured_surrogate_passes': ('structured.py', "except UnicodeEncodeError: size = None", "except UnicodeEncodeError: size = 0"),
 # H3 / L5 / M2 / M3
 'ai_harness_not_excluded': ('benchmark_ai.py', "valid = [t for t in ts if not t['harness_error']]", "valid = ts"),
 'ai_failed_trials_dropped': ('benchmark_ai.py', "    trials = [summarize_trial(k, g) for k, g in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0])))]\n", "    trials = [t for t in (summarize_trial(k, g) for k, g in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0])))) if t['success']]\n"),
 'ai_attempt_check_removed': ('benchmark_ai.py', "    if r['attempt'] < 1: raise ValueError(f'line {lineno}: attempt must be >= 1')\n", ""),
 'ai_oracle_first_shape_only': ('benchmark_ai.py', "    for shapes in SHAPES[case]:", "    for shapes in SHAPES[case][:1]:"),
 'ai_oracle_b_identity': ('benchmark_ai.py', "            vals = {n: rng.uniform(-3, 3, size=s).round(3) + 0.5 for n, s in zip('xwb', shapes)}", "            vals = {n: (np.eye(s[0]) if n == 'b' and s[0] == s[1] else rng.uniform(-3, 3, size=s).round(3) + 0.5) for n, s in zip('xwb', shapes)}"),
 'ai_runtime_abi_check_removed': ('benchmark_ai.py', "                if {i.name for i in p.code if i.op == 'input'} != set(specs):\n                    raise AxiomError('Standalone ABI requires every declared input to be used', code='NATIVE_ABI_UNUSED_INPUT')\n", ""),
 'ai_tokens_status_missing': ('benchmark_ai.py', "        row['tokens_status'] = 'unavailable'; row['tokens_unavailable_reason'] = TOKENS_UNAVAILABLE", "        pass"),
 # M1 / M3 / M4 harness
 'v07_parity_ignores_dump': ('benchmark_v07.py', "(p.dump(), p.output, p.input_order) != (base.dump(), base.output, base.input_order)", "(p.output,) != (base.output,)"),
 'v07_noise_flag_constant': ('benchmark_v07.py', "'effect_below_noise': diff < cc_iqr,", "'effect_below_noise': False,"),
 'v07_min_iterations_removed': ('benchmark_v07.py', "    if iterations < 2 or native_iterations < 0 or native_iterations == 1: raise ValueError('iterations >= 2; native_iterations 0 (skip) or >= 2')\n", ""),
 'v07_cell_tokens_status_missing': ('benchmark_v07.py', "                          'tokens_status': 'measured' if tok else 'unavailable'}", "                          }"),
}
ONLY = sys.argv[2].split(',') if len(sys.argv) > 2 else None
for name, (f, o, n) in M.items():
    if ONLY and name not in ONLY: continue
    p = os.path.join(d, f); base = open(p).read()
    if base.count(o) != 1: print(f'{name}: SPOT NOT UNIQUE ({base.count(o)})', flush=True); continue
    open(p, 'w').write(base.replace(o, n)); shutil.rmtree(os.path.join(d, '__pycache__'), ignore_errors=True)
    r = subprocess.run([sys.executable, '-m', 'unittest'], cwd=d, capture_output=True, text=True, env={**os.environ, 'OPENBLAS_NUM_THREADS': '1'})
    last = [l for l in r.stderr.splitlines() if l.startswith(('OK', 'FAILED'))]
    fails = sorted({l.split('(')[0].split()[-1] for l in r.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))})
    print(f'{name}: killed={r.returncode != 0} {last[-1] if last else "?"} {fails[:4]}', flush=True)
    open(p, 'w').write(base)
