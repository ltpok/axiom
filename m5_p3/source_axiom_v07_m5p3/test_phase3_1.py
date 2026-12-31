"""Phase 3.1 tests: parse-offset LOW fix (item 4). See phase3_1/raw/preregistration.txt."""
import random, re, unittest
from axiom import parse, AxiomError

def err(src):
    try: parse(src)
    except AxiomError as e: return str(e), e.offset
    return None

class ParseOffset(unittest.TestCase):
    def test_space_before_bad_char(self):
        self.assertEqual(err('x @ $'), ("Unexpected character at 4: '$'", 4))
    def test_leading_whitespace(self):
        self.assertEqual(err('  $'), ("Unexpected character at 2: '$'", 2))
    def test_unicode_whitespace(self):
        self.assertEqual(err('x +\t\u3000#'), ("Unexpected character at 5: '#'", 5))
    def test_newlines(self):
        self.assertEqual(err('x \n\n ?y'), ("Unexpected character at 5: '?'", 5))
    def test_random_offset_points_at_bad_char(self):
        R = random.Random(31); ws = [' ', '\t', '\n', '\x0b', '\x0c', '\r', '\x1c', '\x85', '\u3000', '\u2028']
        seen = 0
        for _ in range(400):
            parts = [R.choice(['x', 'w', '+', '*', '@', '(', ')', '$', '#', '-']) for _ in range(R.randint(1, 8))]
            src = ''.join(''.join(R.choice(ws) for _ in range(R.randint(0, 2))) + p for p in parts)
            e = err(src)
            if e and e[0].startswith('Unexpected character'):
                seen += 1; n = e[1]
                self.assertEqual(e[0], f'Unexpected character at {n}: {src[n]!r}')
                self.assertFalse(src[n].isspace(), repr(src))
                self.assertIsNone(re.match(r'[A-Za-z_0-9@+*()]', src[n]), repr(src))
                self.assertTrue(src[:n].strip() == '' or re.fullmatch(r'(\s*([A-Za-z_][A-Za-z_0-9]*|[@+*()]))*\s*', src[:n]), repr(src))
        self.assertGreater(seen, 100)

class PinParseOffset(unittest.TestCase):
    def test_no_whitespace_unchanged(self):
        self.assertEqual(err('x@$'), ("Unexpected character at 2: '$'", 2))
        self.assertEqual(err('$'), ("Unexpected character at 0: '$'", 0))
    def test_other_parse_errors_unchanged(self):
        self.assertEqual(err('x @ w )'), ('Unexpected token: )', 6))
        self.assertEqual(err('x @ (w + '), ('Expected operand', 9))
    def test_trailing_whitespace_ok(self):
        self.assertEqual(parse('x  '), ('name', 'x'))

class BenchArgs(unittest.TestCase):
    """Addendum 1: kills mutant v07_min_iterations_removed (Phase 3 called it equivalent; refuted without cc)."""
    def test_invalid_native_iterations_rejected_without_cc(self):
        import benchmark_v07 as B
        from unittest import mock
        with mock.patch.object(B.shutil, 'which', lambda name: None):
            for it, nat in ((2, 1), (2, -1), (1, 0)):
                with self.assertRaises(ValueError) as c: B.run(it, nat, 'o200k_base', cases=['linear'])
                self.assertTrue(str(c.exception).startswith('iterations >= 2'), (it, nat, str(c.exception)))

if __name__ == '__main__': unittest.main()
