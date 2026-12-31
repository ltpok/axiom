"""Phase 3 tests: audit backlog H3, M1-M4, M6, R4, L1-L6. Expected results are pre-registered in
phase3/raw/preregistration.txt (written before this file was run on Phase 2.1).
Classes named Pin* pin behaviour that must not change: they pass on Phase 2.1 and Phase 3.
All other tests are expected to FAIL or ERROR on Phase 2.1 and PASS on Phase 3."""
import ast, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest
import numpy as np
from axiom import TensorSpec, Dim, AxiomError, parse
import axiom
from compiler import Compiler, Runtime
from structured import compile_graph, StructuredError
from compact import compile_compact
from native import emit_executable

HERE = pathlib.Path(__file__).resolve().parent
S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}
CC = shutil.which('cc')

def synthetic_rows():
    return [dict(case='linear', format='text', trial=1, attempt=1, model='SYNTHETIC', source='x @ w + b', generation_ms=0),
            dict(case='linear', format='text', trial=2, attempt=1, model='SYNTHETIC', source='x @ w', generation_ms=0),
            dict(case='linear', format='text', trial=2, attempt=2, model='SYNTHETIC', source='w @ x + b', generation_ms=0)]

def run_replay_cli(rows, *flags):
    td = tempfile.mkdtemp(); f = pathlib.Path(td) / 'r.jsonl'; f.write_text('\n'.join(map(json.dumps, rows)) + '\n')
    return subprocess.run([sys.executable, *flags, str(HERE / 'benchmark_ai.py'), str(f)], cwd=HERE, capture_output=True, text=True)

class H3FailedTrials(unittest.TestCase):
    @unittest.skipUnless(CC, 'needs a C compiler')
    def test_failed_trial_is_reported_with_success_rate(self):
        r = run_replay_cli(synthetic_rows())
        lines = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
        trials = [l for l in lines if 'trial' in l]
        self.assertEqual([t['success'] for t in trials], [True, False])
        self.assertEqual(trials[1]['verdicts'], ['invalid', 'incorrect'])  # x@w: b unused (ABI); w@x+b: wrong numbers on the first (2x2) set
        self.assertTrue(trials[1]['censored'])
        summ = [l for l in lines if 'summary' in l][0]['summary'][0]
        self.assertEqual((summ['trials'], summ['successes'], summ['failed_trials'], summ['success_rate']), (2, 1, 1, 0.5))

    def test_harness_errors_excluded_from_denominator(self):
        import benchmark_ai as B
        verdict = {'x @ w + b': 'correct', 'BROKEN': 'harness_error', 'x': 'invalid'}
        rows = [dict(case='linear', format='text', trial=t, attempt=1, model='M', source=s, generation_ms=1)
                for t, s in ((1, 'x @ w + b'), (2, 'BROKEN'), (3, 'x'))]
        trials, groups = B.replay(rows, lambda c, f, s: {'verdict': verdict[s], 'detail': ''})
        g = groups[0]
        self.assertEqual((g['trials'], g['trials_excluded_harness_error'], g['successes'], g['failed_trials'], g['success_rate']), (3, 1, 1, 1, 0.5))

    def test_validation_survives_python_O(self):
        bad = dict(synthetic_rows()[0], attempt=0)
        r = run_replay_cli([bad], '-O')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('attempt must be >= 1', r.stderr)

class M1DumpNames(unittest.TestCase):
    def test_operand_swap_visible_in_dump(self):
        self.assertNotEqual(Compiler(S2).compile('x @ w').dump(), Compiler(S2).compile('w @ x').dump())
    def test_names_false_is_the_legacy_text(self):
        p = Compiler(S2).compile('x @ w + b')
        legacy = '\n'.join(f'%{i.id} = {i.op} {i.args} : {i.dtype}{i.shape}' for i in p.code)
        self.assertEqual(p.dump(names=False), legacy)
        self.assertEqual(p.dump().splitlines()[0], "%0 = input 'x' : float64(2, 2)")
    def test_benchmark_parity_detects_swap(self):
        import benchmark_v07 as B
        good = {k: B.compile_source(k, v) for k, v in B.sources('linear').items()}
        B.parity(good)
        bad = dict(good, compact=compile_compact('M10 A32', S2))  # w @ x + b
        with self.assertRaises(RuntimeError): B.parity(bad)

class M2Oracle(unittest.TestCase):
    FALSE_ACCEPTS = ['((b*b)+(x@w))', '((b@b)+(x@w))', '((x@w)+(b*b))', '((x@w)+(b@b))']  # Phase 0 E5
    def test_former_false_accepts_rejected(self):
        import benchmark_ai as B
        for e in self.FALSE_ACCEPTS:
            self.assertNotEqual(B.oracle('linear', 'text', e, backend='runtime')['verdict'], 'correct', e)
    def test_true_equivalents_accepted(self):
        import benchmark_ai as B
        for case, e in (('linear', '(b+(x@w))'), ('linear', 'x@w+b'), ('mixed', 'x*(x@w+b)'), ('branch', '(b*x)+(x@w)')):
            self.assertEqual(B.oracle(case, 'text', e, backend='runtime')['verdict'], 'correct', e)
    @unittest.skipUnless(CC, 'needs a C compiler')
    def test_native_oracle_rejects_false_accept_and_accepts_json_compact(self):
        import benchmark_ai as B, benchmark_v07 as V
        self.assertEqual(B.oracle('linear', 'text', '((x@w)+(b@b))')['verdict'], 'incorrect')
        srcs = V.sources('mixed')
        for k in ('json', 'compact'): self.assertEqual(B.oracle('mixed', k, srcs[k])['verdict'], 'correct', k)
    def test_runtime_oracle_applies_native_abi(self):
        import benchmark_ai as B
        r = B.oracle('linear', 'text', 'x @ w', backend='runtime')
        self.assertEqual(r['verdict'], 'invalid'); self.assertIn('NATIVE_ABI_UNUSED_INPUT', r['detail'])
    def test_inputs_non_degenerate(self):
        import benchmark_ai as B
        sets = B.input_sets('linear')
        self.assertGreaterEqual(len(sets), 3)
        self.assertTrue(any(s['x'].shape[0] != s['x'].shape[1] for _, s in sets))
        for _, s in sets:
            if s['b'].shape[0] == s['b'].shape[1]: self.assertFalse(np.allclose(s['b'], np.eye(s['b'].shape[0])))
            if s['x'].shape[0] == s['x'].shape[1]: self.assertFalse(np.allclose(s['x'], s['x'].T))

class M3Tokens(unittest.TestCase):
    def test_tokens_unavailable_is_explicit(self):
        import benchmark_v07 as B
        r = B.run(2, 0, 'o200k_base', cases=['linear'])
        cell = r['cases']['linear']['text']
        if r['tokenizer_status'] == 'unavailable':
            self.assertIsNone(cell['tokens']); self.assertEqual(cell['tokens_status'], 'unavailable'); self.assertTrue(cell['tokens_unavailable_reason'])
        else:
            self.assertIsInstance(cell['tokens'], int)
    def test_replay_tokens_from_logs_or_unavailable(self):
        import benchmark_ai as B
        rows = [dict(case='linear', format='text', trial=1, attempt=1, model='M', source='a', generation_ms=0, output_tokens=7),
                dict(case='linear', format='text', trial=2, attempt=1, model='M', source='a', generation_ms=0)]
        trials, _ = B.replay(rows, lambda c, f, s: {'verdict': 'correct', 'detail': ''})
        self.assertEqual(trials[0]['output_tokens_to_success'], 7)
        self.assertIsNone(trials[1]['output_tokens_to_success']); self.assertEqual(trials[1]['tokens_status'], 'unavailable')

    def test_replay_source_tokens_with_tokenizer(self):
        import benchmark_ai as B
        class Fake:
            def encode(self, s): return s.split()
        rows = [dict(case='linear', format='text', trial=1, attempt=1, model='M', source='x @ w + b', generation_ms=0)]
        trials, _ = B.replay(rows, lambda c, f, s: {'verdict': 'correct', 'detail': ''}, tokenizer=Fake())
        self.assertEqual(trials[0]['source_tokens_to_success'], 5); self.assertTrue(trials[0]['source_tokens_status'].startswith('measured'))
        trials, _ = B.replay(rows, lambda c, f, s: {'verdict': 'correct', 'detail': ''})
        self.assertIsNone(trials[0]['source_tokens_to_success']); self.assertTrue(trials[0]['source_tokens_status'].startswith('unavailable'))

class M4Method(unittest.TestCase):
    @unittest.skipUnless(CC, 'needs a C compiler')
    def test_stage_breakdown_spread_and_noise_flag(self):
        import benchmark_v07 as B
        r = B.run(3, 2, 'o200k_base', cases=['linear'])  # smoke run, descriptive, not a benchmark
        nat = r['cases']['linear']['compact']['native']
        self.assertEqual(set(nat), {'frontend', 'emit_c', 'cc_O2', 'end_to_end'})
        for k in ('n', 'median_us', 'p25_us', 'p75_us', 'iqr_us', 'min_us', 'max_us'): self.assertIn(k, nat['cc_O2'])
        nz = r['noise']['linear']
        self.assertEqual(nz['effect_below_noise'], nz['max_frontend_median_diff_us'] < nz['max_cc_iqr_us'])
        self.assertTrue(r['method']['interleaved'])
    def test_too_few_samples_rejected(self):
        import benchmark_v07 as B
        with self.assertRaises(ValueError): B.run(1, 0, 'o200k_base', cases=['linear'])

class M6Codes(unittest.TestCase):
    def test_json_semantic_error_has_code_and_node(self):
        js = json.dumps({'inputs': ['x', 'w'], 'nodes': [['add', 0, 1], ['matmul', 2, 0]], 'output': 3})
        with self.assertRaises(AxiomError) as c: compile_graph(js, {'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))})
        e = c.exception
        self.assertEqual((e.code, e.node, e.value, str(e)), ('SHAPE_CONTRADICTION', 1, 3, 'Shape contradiction: 2 != 3'))
    def test_compact_semantic_error_has_code_and_value(self):
        with self.assertRaises(AxiomError) as c: compile_compact('A01 P20', {'x': TensorSpec((2,)), 'w': TensorSpec((2,), 'int64')})
        e = c.exception
        self.assertEqual((e.code, e.node, e.value), ('DTYPE_MISMATCH', 0, 2))
    def test_finish_path_contradiction_located(self):
        # Broadcast(A,B) is created at node 0; A=3 and B=2 are learned later (nodes 2, 4); no later op resolves it, so the
        # static contradiction surfaces in finish(); it must be located at node 0 (value 9).
        A, B_, C = Dim('A'), Dim('B'), Dim('C')
        sp = {'x': TensorSpec((1, A)), 'y': TensorSpec((1, B_)), 'z': TensorSpec((C, 1)), 'k3': TensorSpec((3, 3)), 'p': TensorSpec((A, 1)),
              'k2': TensorSpec((2, 2)), 'r': TensorSpec((B_, 1)), 'e': TensorSpec((1, 3)), 'e2': TensorSpec((1, 2))}
        js = json.dumps({'inputs': list(sp), 'nodes': [['add', 0, 1], ['matmul', 9, 2], ['matmul', 3, 4], ['matmul', 7, 11], ['matmul', 5, 6],
                         ['matmul', 8, 13], ['add', 12, 14], ['add', 10, 15], ['matmul', 16, 9]], 'output': 17})
        with self.assertRaises(AxiomError) as c: compile_graph(js, sp)
        e = c.exception
        self.assertEqual((e.code, e.node, e.value, str(e)), ('INCOMPATIBLE_BROADCAST', 0, 9, 'Incompatible broadcast: 3, 2'))
    def test_finish_path_location_is_first_creating_node(self):
        # Same as above but the broadcast node is duplicated (value 18 = CSE hit on value 9's instruction) and the output
        # reaches it through 18; the location must stay the node that first created the instruction (node 0, value 9).
        A, B_, C = Dim('A'), Dim('B'), Dim('C')
        sp = {'x': TensorSpec((1, A)), 'y': TensorSpec((1, B_)), 'z': TensorSpec((C, 1)), 'k3': TensorSpec((3, 3)), 'p': TensorSpec((A, 1)),
              'k2': TensorSpec((2, 2)), 'r': TensorSpec((B_, 1)), 'e': TensorSpec((1, 3)), 'e2': TensorSpec((1, 2))}
        js = json.dumps({'inputs': list(sp), 'nodes': [['add', 0, 1], ['matmul', 9, 2], ['matmul', 3, 4], ['matmul', 7, 11], ['matmul', 5, 6],
                         ['matmul', 8, 13], ['add', 12, 14], ['add', 10, 15], ['add', 0, 1], ['matmul', 16, 17]], 'output': 18})
        with self.assertRaises(AxiomError) as c: compile_graph(js, sp)
        self.assertEqual((c.exception.code, c.exception.node, c.exception.value), ('INCOMPATIBLE_BROADCAST', 0, 9))
    def test_parse_error_offset(self):
        with self.assertRaises(AxiomError) as c: Compiler(S2).compile('x @ (w + ')
        self.assertEqual((c.exception.code, c.exception.offset), ('PARSE_ERROR', 9))
        with self.assertRaises(AxiomError) as c: Compiler(S2).compile('x @ w )')
        self.assertEqual((c.exception.code, c.exception.offset), ('PARSE_ERROR', 6))
    def test_text_semantic_error_code_without_location(self):
        with self.assertRaises(AxiomError) as c: Compiler({'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))}).compile('x @ w')
        self.assertEqual((c.exception.code, c.exception.node, c.exception.value), ('SHAPE_CONTRADICTION', None, None))
    def test_runtime_errors_have_codes(self):
        p = Compiler({'x': TensorSpec((Dim('A'),)), 'y': TensorSpec((Dim('B'),))}).compile('x + y')
        with self.assertRaises(AxiomError) as c: Runtime().run(p, {'x': np.ones(2), 'y': np.ones(3)})
        self.assertEqual(c.exception.code, 'BROADCAST_GUARD_FAILED')
        with self.assertRaises(AxiomError) as c: Runtime().run(p, {'x': np.ones(2)})
        self.assertEqual(c.exception.code, 'MISSING_INPUT')
    def test_every_raise_site_has_a_code(self):
        missing = []
        for mod in ('axiom', 'compiler', 'native', 'structured', 'compact'):
            tree = ast.parse((HERE / f'{mod}.py').read_text())
            for n in ast.walk(tree):
                if isinstance(n, ast.Call) and getattr(n.func, 'id', None) == 'AxiomError':
                    if not any(k.arg == 'code' for k in n.keywords): missing.append(f'{mod}:{n.lineno}')
        self.assertEqual(missing, [])
        self.assertTrue((HERE / 'ERROR_CODES.md').exists())

class R4DeepDump(unittest.TestCase):
    def test_dump_512_deep_symbolic_chain(self):
        names = [f'x{i}' for i in range(512)]
        p = Compiler({n: TensorSpec((Dim(n),)) for n in names}).compile('+'.join(names))
        s = p.dump(names=False)
        self.assertEqual(len(s.splitlines()), len(p.code))
        self.assertTrue(s.splitlines()[-1].endswith('right=x511),)'))

class L1ZeroSizeC(unittest.TestCase):
    @unittest.skipUnless(CC, 'needs a C compiler')
    def test_zero_dims_warning_clean_and_correct(self):
        for src, spec in (('x @ w', {'x': TensorSpec((2, 0)), 'w': TensorSpec((0, 3))}), ('x @ w', {'x': TensorSpec((0, 2)), 'w': TensorSpec((2, 3))}),
                          ('x + w', {'x': TensorSpec((0, 2)), 'w': TensorSpec((0, 2))}), ('x * w', {'x': TensorSpec((2, 0)), 'w': TensorSpec((2, 0))})):
            p = Compiler(spec).compile(src); td = pathlib.Path(tempfile.mkdtemp()); (td / 'p.c').write_text(emit_executable(p))
            b = subprocess.run([CC, '-std=c11', '-O1', '-Wall', '-Wextra', '-Werror', str(td / 'p.c'), '-o', str(td / 'p')], capture_output=True, text=True)
            self.assertEqual(b.returncode, 0, b.stderr)
            vals = {n: np.zeros(spec[n].shape) for n in p.input_order}
            r = subprocess.run([str(td / 'p')], input=b''.join(vals[n].tobytes() for n in p.input_order), capture_output=True)
            self.assertEqual(r.returncode, 0)
            expected = Runtime().run(p, vals)
            self.assertTrue(np.array_equal(np.frombuffer(r.stdout).reshape(expected.shape), expected))

    def test_empty_broadcast_still_rejected(self):
        p = Compiler({'x': TensorSpec((0, 2)), 'w': TensorSpec((1, 2))}).compile('x + w')
        with self.assertRaises(AxiomError) as c: emit_executable(p)
        self.assertEqual(c.exception.code, 'NATIVE_UNSUPPORTED')

class L2SizeUnits(unittest.TestCase):
    def test_structured_counts_utf8_bytes(self):
        big = '{"inputs":["x","w","b"],"nodes":[],"output":0,"pad":"' + 'é' * 600000 + '"}'
        with self.assertRaises(StructuredError) as c: compile_graph(big, S2)
        self.assertEqual(c.exception.code, 'INVALID_SOURCE')
    def test_structured_lone_surrogate_invalid_source(self):
        with self.assertRaises(StructuredError) as c: compile_graph('{"inputs":["x","w","b"],"nodes":[],"output":0} \ud800', S2)
        self.assertEqual(c.exception.code, 'INVALID_SOURCE')

class L3CompactO0(unittest.TestCase):
    def test_o0_documented(self):
        self.assertIn('`O0` alone (zero operations) is accepted', (HERE / 'COMPACT_ENCODING.md').read_text())

class L4ParserLinear(unittest.TestCase):
    def test_no_per_token_slicing(self):
        slices = []
        class S(str):
            def __getitem__(self, k):
                if isinstance(k, slice): slices.append(k)
                return str.__getitem__(self, k)
        parse(S(' + '.join(['x'] * 200) + '   '))
        self.assertEqual(slices, [])

class L6Version(unittest.TestCase):
    def test_single_version_string(self):
        self.assertRegex(axiom.__version__, r'^\d+\.\d+\.\d+')
        self.assertIn(axiom.__version__, (HERE / 'DESIGN.md').read_text())

def legacy_parse(source):
    """Phase 2.1 tokenizer loop (reference for PinParser)."""
    tokens = []; pos = 0
    while pos < len(source):
        if source[pos:].isspace(): break
        m = axiom.TOKEN.match(source, pos)
        if not m: return ('error', pos)
        tokens.append(m.group(1)); pos = m.end()
    return tokens

class F1TreeFirstError(unittest.TestCase):
    """Audit 0006 F1: compile_tree must report the first error in left-first order (Phase 2 behaviour)."""
    def msg(self, t, inputs=None):
        with self.assertRaises(AxiomError) as c: Compiler(inputs if inputs is not None else {}).compile_tree(t)
        return str(c.exception), c.exception.code
    def test_semantic_left_malformed_right(self):
        self.assertEqual(self.msg(('+', ('name', 'missing'), ('-', ('name', 'x'), ('name', 'y')))), ('Unknown input: missing', 'UNKNOWN_INPUT'))
    def test_malformed_left_semantic_right(self):
        self.assertEqual(self.msg(('+', ('-', ('name', 'x')), ('name', 'missing'))), ('Invalid expression tree node', 'INVALID_TREE'))
    def test_shape_error_left_malformed_right(self):
        X = {'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))}
        self.assertEqual(self.msg(('+', ('@', ('name', 'x'), ('name', 'w')), ['bad']), X), ('Shape contradiction: 2 != 3', 'SHAPE_CONTRADICTION'))
    def test_op_error_after_malformed_child_right(self):
        X = {'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))}
        self.assertEqual(self.msg(('@', ('name', 'x'), ('+', ('name', 'w'), 7)), X), ('Invalid expression tree node', 'INVALID_TREE'))

    def test_unknown_symbol_rejected_after_operands(self):
        X = {'x': TensorSpec((2, 2))}
        self.assertEqual(self.msg(('-', ('name', 'x'), ('name', 'y')), X), ('Unknown input: y', 'UNKNOWN_INPUT'))
        self.assertEqual(self.msg(('-', ('name', 'x'), ('name', 'x')), X), ('Invalid expression tree node', 'INVALID_TREE'))

class PinParser(unittest.TestCase):
    def test_tokenizer_equivalent_on_random_whitespace(self):
        import random
        R = random.Random(3); ws = [' ', '\t', '\n', '\x0b', '\x0c', '\r', '\x1c', '\x85', '\u3000', '\u2028']
        for _ in range(400):
            parts = [R.choice(['x', 'w', 'b', '+', '*', '@', '(', ')', '$']) for _ in range(R.randint(0, 8))]
            src = ''.join(p + ''.join(R.choice(ws) for _ in range(R.randint(0, 2))) for p in parts)
            ref = legacy_parse(src)
            try: got = parse(src); ok = True
            except AxiomError as e: got = e; ok = False
            if ref and ref[0] == 'error' and isinstance(ref, tuple):
                self.assertFalse(ok, repr(src)); n = ref[1] + len(src[ref[1]:]) - len(src[ref[1]:].lstrip()); self.assertEqual((str(got), got.offset), (f'Unexpected character at {n}: {src[n]!r}', n))  # Phase 3.1 item 4: legacy offset + skipped whitespace

class PinMessages(unittest.TestCase):
    def test_messages_unchanged(self):
        cases = [(lambda: Compiler({'x': TensorSpec((3, 2)), 'w': TensorSpec((3, 2))}).compile('x @ w'), 'Shape contradiction: 2 != 3'),
                 (lambda: Compiler({'x': TensorSpec((3,)), 'w': TensorSpec((2,))}).compile('x + w'), 'Incompatible broadcast: 3, 2'),
                 (lambda: Compiler(S2).compile('q'), 'Unknown input: q'),
                 (lambda: Compiler(S2).compile('x @'), 'Expected operand'),
                 (lambda: Compiler({'x': TensorSpec((2,))}).compile('x @ x'), 'Matmul requires rank 2')]
        for fn, msg in cases:
            with self.assertRaises(AxiomError) as c: fn()
            self.assertEqual(str(c.exception), msg)

class PinShallowDump(unittest.TestCase):
    def test_symbolic_dump_matches_repr(self):
        names = [f'x{i}' for i in range(40)]
        p = Compiler({n: TensorSpec((Dim(n), 2)) for n in names}).compile('+'.join(names))
        legacy = '\n'.join(f'%{i.id} = {i.op} {i.args} : {i.dtype}{i.shape}' for i in p.code)
        try: self.assertEqual(p.dump(names=False), legacy)
        except TypeError: self.assertEqual(p.dump(), legacy)  # Phase 2.1: no names parameter

if __name__ == '__main__': unittest.main()
