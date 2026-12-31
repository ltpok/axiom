"""Replay measured AI outputs: one JSONL row per model response, no fabricated timing.

Phase 3 (audit H3, M2, M3, L5):
- Every trial is reported, including trials that never succeed (H3). Per trial: success, attempts, attempts_to_success,
  verified_ms (through the first correct attempt, or over all attempts for a failed trial = censored), first-attempt
  correctness, and the verdict of every attempt.
- Attempt verdicts separate model failures from harness failures (L5):
    correct        compiled, ran, matched the reference on every input set
    incorrect      compiled and ran, wrong numbers on at least one input set
    invalid        the model's source was rejected (AxiomError: parse, shape, schema, ABI) -> model failure
    harness_error  the harness itself failed (no C compiler, cc failed on emitted C, executable crashed) -> excluded
  A trial containing a harness_error attempt is reported but excluded from success-rate denominators.
- Oracle (M2): each case is checked on several shape sets (square and non-square) with seeded random non-symmetric
  inputs; b is never the identity. The old oracle used one 2x2 input with b = I and accepted e.g. (b*b)+(x@w).
- Tokens (M3): rows may carry measured counts from model logs (output_tokens, prompt_tokens). Independently, if the
  optional tokenizer tiktoken is importable, every attempt's *source* is counted (source_tokens, o200k_base): that is
  the size of the returned program, not billed model output (no reasoning/preamble tokens). Without logs/tokenizer the
  token fields are reported explicitly as unavailable with the reason. No model is called.
- Input rows are validated with explicit errors (no assert, so python -O cannot disable validation).
"""
import argparse, json, subprocess, tempfile, time, shutil
from pathlib import Path
import numpy as np
from axiom import TensorSpec, AxiomError
from compiler import Compiler, Runtime
from structured import compile_graph
from compact import compile_compact
from native import emit_executable

CASES = ('linear', 'mixed', 'branch')
FORMATS = ('text', 'json', 'compact')
REFERENCE = {'linear': lambda x, w, b: x @ w + b,
             'mixed': lambda x, w, b: (x @ w + b) * x,
             'branch': lambda x, w, b: (x @ w) + (x * b)}
# (x, w, b) shapes per case. The 2x2 set keeps the original task size; the others are non-square so operand swaps
# and identity-only coincidences fail. mixed/branch need w square ((x@w+b)*x and (x@w)+(x*b) need x@w shaped like x).
SHAPES = {'linear': [((2, 2), (2, 2), (2, 2)), ((3, 4), (4, 5), (3, 5))],
          'mixed': [((2, 2), (2, 2), (2, 2)), ((3, 4), (4, 4), (3, 4))],
          'branch': [((2, 2), (2, 2), (2, 2)), ((3, 4), (4, 4), (3, 4))]}
INPUT_SETS = 3
SEED = 20261230
TOKENS_UNAVAILABLE = ('no output_tokens from model logs in the input rows; supply measured counts from model logs as '
                      'output_tokens / prompt_tokens fields (source_tokens, if present, counts only the returned program)')
SOURCE_ENCODING = 'o200k_base'

def default_tokenizer():
    """Optional: tiktoken encoder or None (nothing is installed by this harness)."""
    try:
        import tiktoken
        return tiktoken.get_encoding(SOURCE_ENCODING)
    except Exception:
        return None

def prompt(case, kind):
    fmt = {'text': 'Return only a text expression using x, w, b and operators @ + *.',
           'json': 'Return only JSON with inputs ["x","w","b"], nodes as [op,left,right], and output. Ops: matmul, add, mul. References start with inputs.',
           'compact': 'Return only compact graph. Inputs x,w,b are references 0,1,2. M=matmul, A=add, P=elementwise multiply. Each operation creates the next reference. Single digits or {10} for larger references. Last operation is output unless O<ref> is supplied.'}[kind]
    task = {'linear': 'Compute x @ w + b.', 'mixed': 'Compute (x @ w + b) * x.', 'branch': 'Compute (x @ w) + (x * b).'}[case]
    return task + ' ' + fmt

def input_sets(case):
    """Seeded, deterministic: [(specs, values)] for every shape set x INPUT_SETS random draws. b is never I."""
    rng = np.random.default_rng(SEED); out = []
    for shapes in SHAPES[case]:
        specs = {n: TensorSpec(s) for n, s in zip('xwb', shapes)}
        for _ in range(INPUT_SETS):
            vals = {n: rng.uniform(-3, 3, size=s).round(3) + 0.5 for n, s in zip('xwb', shapes)}
            out.append((specs, vals))
    return out

def compile_for(kind, source, specs):
    if kind == 'text': return Compiler(specs).compile(source)
    if kind == 'json': return compile_graph(source, specs)
    if kind == 'compact': return compile_compact(source, specs)
    raise ValueError(f'unknown format {kind!r}')

class HarnessError(Exception): pass

def _native(p, vals, cc, td):
    """Build and run the standalone executable; harness failures raise HarnessError (not the model's fault)."""
    c = Path(td) / 'p.c'; exe = Path(td) / 'p'
    c.write_text(emit_executable(p))  # AxiomError here (e.g. unused input) propagates: the model's program is invalid
    b = subprocess.run([cc, '-O2', str(c), '-o', str(exe)], capture_output=True)
    if b.returncode != 0: raise HarnessError(f'cc failed on emitted C (rc={b.returncode})')
    data = b''.join(np.ascontiguousarray(vals[n], dtype=np.float64).tobytes() for n in p.input_order)
    r = subprocess.run([str(exe)], input=data, capture_output=True)
    if r.returncode != 0: raise HarnessError(f'executable failed (rc={r.returncode})')
    return np.frombuffer(r.stdout, dtype=np.float64).reshape(p.code[p.output].shape)

def oracle(case, kind, source, backend='native', cc=None):
    """Return {'verdict': correct|incorrect|invalid|harness_error, 'detail': str}. backend 'runtime' uses the NumPy
    reference Runtime instead of the C path (fast enumeration tests; same compile step, input sets and ABI rule)."""
    if backend == 'native':
        cc = cc or shutil.which('cc')
        if not cc: return {'verdict': 'harness_error', 'detail': 'no C compiler (cc) found'}
    sets = input_sets(case)
    for k, (specs, vals) in enumerate(sets):
        try:
            p = compile_for(kind, source, specs)
            if backend == 'native':
                with tempfile.TemporaryDirectory() as td: actual = _native(p, vals, cc, td)
            else:
                if {i.name for i in p.code if i.op == 'input'} != set(specs):
                    raise AxiomError('Standalone ABI requires every declared input to be used', code='NATIVE_ABI_UNUSED_INPUT')
                actual = Runtime().run(p, vals)
        except AxiomError as e:
            return {'verdict': 'invalid', 'detail': f'input set {k}: {e.code}: {e}'}
        except HarnessError as e:
            return {'verdict': 'harness_error', 'detail': f'input set {k}: {e}'}
        except (OSError, subprocess.SubprocessError) as e:
            return {'verdict': 'harness_error', 'detail': f'input set {k}: {type(e).__name__}: {e}'}
        expected = REFERENCE[case](vals['x'], vals['w'], vals['b'])
        if actual.shape != expected.shape or not np.allclose(actual, expected, rtol=1e-9, atol=1e-9):
            return {'verdict': 'incorrect', 'detail': f'input set {k} (shapes {[specs[n].shape for n in "xwb"]}) mismatch'}
    return {'verdict': 'correct', 'detail': f'{len(sets)} input sets matched'}

REQUIRED = {'case': str, 'format': str, 'trial': (int, str), 'attempt': int, 'model': str, 'source': str, 'generation_ms': (int, float)}

def validate_row(r, lineno):
    if type(r) is not dict: raise ValueError(f'line {lineno}: expected a JSON object')
    for k, t in REQUIRED.items():
        if k not in r: raise ValueError(f'line {lineno}: missing field {k!r}')
        if not isinstance(r[k], t) or isinstance(r[k], bool): raise ValueError(f'line {lineno}: field {k!r} has wrong type')
    if r['case'] not in CASES: raise ValueError(f'line {lineno}: unknown case {r["case"]!r}')
    if r['format'] not in FORMATS: raise ValueError(f'line {lineno}: unknown format {r["format"]!r}')
    if r['attempt'] < 1: raise ValueError(f'line {lineno}: attempt must be >= 1')
    if r['generation_ms'] < 0: raise ValueError(f'line {lineno}: generation_ms must be >= 0')
    for k in ('output_tokens', 'prompt_tokens'):
        if k in r and (type(r[k]) is not int or r[k] < 0): raise ValueError(f'line {lineno}: {k} must be a non-negative integer')

def summarize_trial(key, group):
    group = sorted(group, key=lambda r: r['attempt'])
    attempts = [r['attempt'] for r in group]
    if len(set(attempts)) != len(attempts): raise ValueError(f'trial {key}: duplicate attempt numbers')
    verdicts = [r['verdict'] for r in group]
    success = next((i for i, v in enumerate(verdicts) if v == 'correct'), None)
    upto = group if success is None else group[:success + 1]
    toks = [r.get('output_tokens') for r in upto]
    row = {'case': key[0], 'format': key[1], 'model': key[2], 'trial': key[3], 'attempts': len(group),
           'verdicts': verdicts, 'success': success is not None,
           'attempts_to_success': None if success is None else success + 1,
           'first_attempt_correct': verdicts[0] == 'correct',
           'harness_error': 'harness_error' in verdicts[:len(upto)],
           'verified_ms': sum(r['generation_ms'] + r['verification_ms'] for r in upto),
           'censored': success is None,
           'output_tokens_to_success': sum(toks) if all(t is not None for t in toks) else None}
    st = [r.get('source_tokens') for r in upto]
    row['source_tokens_to_success'] = sum(st) if all(t is not None for t in st) else None
    row['source_tokens_status'] = f'measured ({SOURCE_ENCODING}, program text only)' if row['source_tokens_to_success'] is not None else 'unavailable (tiktoken not importable)'
    if row['output_tokens_to_success'] is None:
        row['tokens_status'] = 'unavailable'; row['tokens_unavailable_reason'] = TOKENS_UNAVAILABLE
    return row

def summarize_groups(trials):
    out = []; groups = {}
    for t in trials: groups.setdefault((t['case'], t['format'], t['model']), []).append(t)
    for (case, fmt, model), ts in sorted(groups.items()):
        valid = [t for t in ts if not t['harness_error']]; n = len(valid); ok = [t for t in valid if t['success']]
        out.append({'case': case, 'format': fmt, 'model': model, 'trials': len(ts), 'trials_excluded_harness_error': len(ts) - n,
                    'successes': len(ok), 'failed_trials': n - len(ok),
                    'success_rate': None if n == 0 else len(ok) / n,
                    'first_attempt_success_rate': None if n == 0 else sum(t['first_attempt_correct'] for t in valid) / n,
                    'mean_verified_ms_successful_trials': None if not ok else sum(t['verified_ms'] for t in ok) / len(ok),
                    'note': 'success_rate counts failed (censored) trials; timing over successful trials alone is survivorship-biased'})
    return out

def replay(rows, verify=oracle, tokenizer=None):
    """rows: validated dicts. verify(case, format, source) -> verdict dict. tokenizer: object with .encode(str) or None.
    Returns (trial rows, group summaries)."""
    done = []
    for r in rows:
        start = time.perf_counter(); v = verify(r['case'], r['format'], r['source'])
        extra = {'source_tokens': len(tokenizer.encode(r['source']))} if tokenizer is not None else {}
        done.append({**r, **extra, 'verdict': v['verdict'], 'detail': v['detail'], 'verification_ms': (time.perf_counter() - start) * 1000})
    groups = {}
    for r in done: groups.setdefault((r['case'], r['format'], r['model'], r['trial']), []).append(r)
    trials = [summarize_trial(k, g) for k, g in sorted(groups.items(), key=lambda kv: tuple(map(str, kv[0])))]
    return trials, summarize_groups(trials)

def main():
    a = argparse.ArgumentParser(); a.add_argument('responses', nargs='?'); a.add_argument('--prompts', action='store_true'); args = a.parse_args()
    if args.prompts:
        print(json.dumps([{'case': c, 'format': k, 'prompt': prompt(c, k)} for c in CASES for k in FORMATS], indent=2)); return
    if not args.responses: a.error('provide JSONL responses or --prompts')
    rows = []
    for n, line in enumerate(Path(args.responses).read_text().splitlines(), 1):
        if not line.strip(): continue
        try: r = json.loads(line)
        except ValueError as e: raise SystemExit(f'line {n}: invalid JSON: {e}')
        try: validate_row(r, n)
        except ValueError as e: raise SystemExit(f'invalid response row: {e}')
        rows.append(r)
    cc = shutil.which('cc')
    trials, groups = replay(rows, lambda case, fmt, src: oracle(case, fmt, src, cc=cc), tokenizer=default_tokenizer())
    for t in trials: print(json.dumps(t))
    print(json.dumps({'summary': groups}))

if __name__ == '__main__': main()
