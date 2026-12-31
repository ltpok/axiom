"""Three-way benchmark harness (text / JSON / compact). Descriptive measurements only; not an official benchmark.

Phase 3:
- M1: IR parity uses Program.dump(), which now names inputs, plus output index and input order, so operand swaps are
  detected; parity failures raise (no assert, python -O safe).
- M3: token counts are measured only with a real tokenizer (tiktoken) if one is already installed; nothing is installed.
  Otherwise every cell carries tokens=None, tokens_status='unavailable' and the reason.
- M4: methodology. Formats are measured interleaved (round-robin per repetition) to spread drift evenly; every timing
  reports n, median, p25, p75, IQR, min, max. End-to-end is split into frontend, emit_c and cc stages measured in the
  same repetition. Each case gets a 'noise' block: cc IQR across formats, the largest frontend median difference
  between formats, and effect_below_noise=True when that difference is smaller than the cc IQR, in which case
  end-to-end differences between formats must not be interpreted.
"""
import argparse, json, platform, statistics, subprocess, tempfile, time, shutil
from pathlib import Path
from axiom import TensorSpec, __version__
from compiler import Compiler
from structured import compile_graph
from compact import compile_compact
from native import emit_executable

SPECS = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}
CASES = {
 'linear': ('x @ w + b', [['matmul', 0, 1], ['add', 3, 2]], 'M01 A32'),
 'mixed': ('(x @ w + b) * x', [['matmul', 0, 1], ['add', 3, 2], ['mul', 4, 0]], 'M01 A32 P40'),
 'branch': ('(x @ w) + (x * b)', [['matmul', 0, 1], ['mul', 0, 2], ['add', 3, 4]], 'M01 P02 A34')}
FORMATS = ('text', 'json', 'compact')

def sources(case):
    t, n, c = CASES[case]
    return {'text': t, 'json': json.dumps({'inputs': list(SPECS), 'nodes': n, 'output': len(SPECS) + len(n) - 1}, separators=(',', ':')), 'compact': c}

def compile_source(kind, src):
    return {'text': lambda: Compiler(SPECS).compile(src), 'json': lambda: compile_graph(src, SPECS), 'compact': lambda: compile_compact(src, SPECS)}[kind]()

def stats_us(samples):
    """samples in microseconds; needs >= 2 samples."""
    if len(samples) < 2: raise ValueError('need at least 2 samples per timing')
    q = statistics.quantiles(samples, n=4)
    return {'n': len(samples), 'median_us': round(statistics.median(samples), 2), 'p25_us': round(q[0], 2), 'p75_us': round(q[2], 2),
            'iqr_us': round(q[2] - q[0], 2), 'min_us': round(min(samples), 2), 'max_us': round(max(samples), 2)}

def parity(programs):
    base = programs['text']
    for k, p in programs.items():
        if (p.dump(), p.output, p.input_order) != (base.dump(), base.output, base.input_order):
            raise RuntimeError(f'IR parity failed: {k} differs from text')

def tokenizer(encoding):
    try:
        import tiktoken
        return tiktoken.get_encoding(encoding), None
    except Exception as e:
        return None, f'{type(e).__name__}: {e}'

def run(iterations, native_iterations, encoding, cases=None):
    if iterations < 2 or native_iterations < 0 or native_iterations == 1: raise ValueError('iterations >= 2; native_iterations 0 (skip) or >= 2')
    tok, token_error = tokenizer(encoding)
    cc = shutil.which('cc') if native_iterations else None
    result = {'axiom_version': __version__,
              'environment': {'python': platform.python_version(), 'platform': platform.platform(),
                              'cc': subprocess.check_output([cc, '--version'], text=True).splitlines()[0] if cc else None},
              'tokenizer': encoding, 'tokenizer_status': 'measured' if tok else 'unavailable',
              'method': {'interleaved': True, 'frontend_iterations': iterations, 'native_iterations': native_iterations,
                         'note': 'descriptive only; one machine; not an official benchmark'},
              'cases': {}, 'noise': {}}
    if not tok:
        result['tokenizer_error'] = token_error
        result['tokens_unavailable_reason'] = 'no tokenizer available (tiktoken not installed; nothing is installed by this harness)'
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for case in (cases or list(CASES)):
            srcs = sources(case); row = {}; result['cases'][case] = row
            programs = {k: compile_source(k, v) for k, v in srcs.items()}
            parity(programs)
            for k in FORMATS:
                src = srcs[k]
                row[k] = {'source_bytes': len(src.encode()), 'tokens': len(tok.encode(src)) if tok else None,
                          'tokens_status': 'measured' if tok else 'unavailable'}
                if not tok: row[k]['tokens_unavailable_reason'] = result['tokens_unavailable_reason']
                for _ in range(50): compile_source(k, src)  # warm-up
            fe = {k: [] for k in FORMATS}
            for _ in range(iterations):
                for k in FORMATS:  # round-robin
                    t = time.perf_counter_ns(); compile_source(k, srcs[k]); fe[k].append((time.perf_counter_ns() - t) / 1000)
            for k in FORMATS: row[k]['frontend'] = stats_us(fe[k])
            if cc:
                st = {k: {'frontend': [], 'emit_c': [], 'cc_O2': [], 'end_to_end': []} for k in FORMATS}
                for _ in range(native_iterations):
                    for k in FORMATS:
                        cfile = tmp / f'{case}_{k}.c'; exe = tmp / f'{case}_{k}'
                        t0 = time.perf_counter_ns(); q = compile_source(k, srcs[k])
                        t1 = time.perf_counter_ns(); cfile.write_text(emit_executable(q))
                        t2 = time.perf_counter_ns()
                        subprocess.run([cc, '-O2', str(cfile), '-o', str(exe)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        t3 = time.perf_counter_ns()
                        for name, d in (('frontend', t1 - t0), ('emit_c', t2 - t1), ('cc_O2', t3 - t2), ('end_to_end', t3 - t0)):
                            st[k][name].append(d / 1000)
                for k in FORMATS: row[k]['native'] = {name: stats_us(v) for name, v in st[k].items()}
                fe_meds = [row[k]['frontend']['median_us'] for k in FORMATS]
                cc_iqr = max(row[k]['native']['cc_O2']['iqr_us'] for k in FORMATS)
                diff = max(fe_meds) - min(fe_meds)
                result['noise'][case] = {'max_frontend_median_diff_us': round(diff, 2), 'max_cc_iqr_us': cc_iqr,
                                         'effect_below_noise': diff < cc_iqr,
                                         'interpretation': 'end-to-end differences between formats are not interpretable' if diff < cc_iqr else
                                                           'frontend difference exceeds cc spread in this run (still descriptive, single machine)'}
    return result

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--iterations', type=int, default=1000); p.add_argument('--native-iterations', type=int, default=15)
    p.add_argument('--encoding', default='o200k_base'); p.add_argument('--output', default='benchmark_v07_results.json'); a = p.parse_args()
    r = run(a.iterations, a.native_iterations, a.encoding); Path(a.output).write_text(json.dumps(r, indent=2) + '\n'); print(json.dumps(r, indent=2))
