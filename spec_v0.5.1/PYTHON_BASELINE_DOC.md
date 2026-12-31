# Python baseline — reference for benchmark tasks (pairs with Axiom 0.5.1 SPEC)

Status: draft for Axiom M3/M4 evaluation, approved direction by Phillip 2026-12-31 13:17 (information parity, not token parity). This document is given to the model in the Python arm in place of `SPEC.md`. It describes the subset of Python a task solution needs and the behaviours that decide whether a solution passes. It does not restrict what valid Python the model may write. Coverage against `SPEC.md` is listed in `BASELINE_PARITY_CHECKLIST.md`.

## P1. Programs and lexical rules

- Language: **Python 3** (CPython 3.12). **Standard library only: no third-party packages** (no `numpy`, no `pandas`). One file, run as `python3 solution.py`, reading standard input and writing standard output.
- Source is UTF-8. Indentation is significant: a block is the indented lines after a line ending in `:`. Use 4 spaces, never tabs. A statement ends at the end of its line unless it is inside `()`, `[]`, `{}`.
- Comments: `#` to the end of the line.
- Names: letters, digits, `_`, not starting with a digit. Convention: `snake_case` for values and functions, `CamelCase` for classes. Keywords cannot be names (`if`, `for`, `def`, `class`, `return`, `None`, `True`, `False`, ...). Avoid reusing built-in names such as `list`, `str`, `max`, `input`.
- Literals: integers `0`, `42`, `-7` (a leading zero such as `007` is a syntax error; `0` alone is fine); floats `1.5`, `2.0e10`, `1e-05`; strings `"..."` or `'...'` with escapes `\" \\ \n \t \r \u00e9`; f-strings `f"{x}"` are allowed; `True`, `False`, `None`.
- A program is executed top to bottom. A function can call functions defined later in the file as long as the call runs after both definitions exist. Recommended shape:

```python
import sys

def solve(data: str) -> str:
    ...

def main() -> None:
    sys.stdout.write(solve(sys.stdin.read()))

if __name__ == "__main__":
    main()
```

## P2. Types and limits

| Type | Meaning and limits |
|---|---|
| `int` | arbitrary precision; **never overflows** (a task that says "64-bit" must be checked by hand) |
| `float` | IEEE-754 binary64; `float("inf")`, `float("nan")` exist |
| `bool` | `True`/`False`; a subclass of `int` (`True + 1 == 2`) |
| `str` | immutable Unicode text; indexing gives one-character strings |
| `list` | mutable sequence, indexed from 0; negative indices count from the end |
| `tuple` | immutable sequence |
| `dict` | mutable map; any hashable key; iterates in **insertion order** |
| `set` | mutable unordered collection of hashable values; iteration order is not specified, sort before printing |
| `None` | the absence of a value |

Rules:
- Typing is dynamic; type hints are optional and not checked at run time.
- `int` and `float` mix freely: `1 + 1.0 == 2.0`. `"a" + 1` raises `TypeError`; convert with `str(1)`.
- Lists, dicts and sets are **mutable and shared by reference**: `b = a` does not copy; use `a.copy()` or `list(a)`. A mutable default argument (`def f(xs=[])`) is shared between calls.
- Option/Result have no built-in type: use `None` for "no value" and exceptions or a `(ok, value)` pair for failures.

## P3. Declarations

- Records: a `tuple`, a `dict`, or a class. Typical light record:

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: float
    y: float
```

  `Point(1.0, 2.0)` or `Point(x=1.0, y=2.0)`; read `p.x`; copy with changes `dataclasses.replace(p, y=5.0)`. `frozen=True` makes fields read-only; dataclasses compare by field values with `==`.
- Tagged unions: separate classes, or tuples whose first element is a tag (`("circle", r)`), handled with `if`/`elif` or `match`.
- Constants: module-level names in `UPPER_CASE` (not enforced).

## P4. Functions

```python
def add(a: int, b: int) -> int:
    return a + b
```

- A function returns with `return`; without it, it returns `None`. Arguments are evaluated left to right, then the call happens. Keyword arguments: `f(a=1)`. Default values: `def f(n=0)`.
- Lambdas: `lambda x: x + 1` (a single expression). Nested `def` and closures are allowed; a closure sees later changes to captured variables.
- Functions are values: `list(map(str, xs))`, `sorted(xs, key=len)`.
- Methods exist: `s.split()`, `xs.append(x)`, `d.get(k, 0)`.
- **Recursion limit: about 1,000 nested calls** by default (`RecursionError` beyond). There is no tail-call optimisation. For deep recursion use a loop, or `sys.setrecursionlimit(...)` (very deep recursion can still crash the interpreter).

## P5. Blocks, variables, names

- Assignment `x = 1` creates or rebinds a variable; variables are mutable; augmented assignment `x += 1`. A function body that assigns a name makes it local; `global`/`nonlocal` change that.
- Rebinding a name (shadowing) is allowed and silent, including built-ins.
- Using an undefined name raises `NameError` at run time, only when that line runs.
- Expression statements may have any type; their value is discarded.

## P6. Expressions and operators

Precedence, highest first: calls/indexing/attributes `f(x) xs[i] o.a`; `**`; unary `-x`; `* / // %`; `+ -`; comparisons `== != < <= > >= in not in is`; `not`; `and`; `or`; conditional `a if c else b`.

- `/` always gives a `float` (`7 / 2 == 3.5`). `//` is **floor** division: `-7 // 2 == -4` (it rounds toward minus infinity, not toward zero). `%` takes the sign of the right operand: `-7 % 2 == 1`. `int(a / b)` truncates toward zero but goes through `float` and loses precision above 2^53; for truncating integer division use `q = abs(a) // abs(b)` with the sign fixed by hand.
- Division or modulo by zero raises `ZeroDivisionError` (also for floats: `1.0 / 0.0` raises).
- Comparisons chain: `a < b < c` means `a < b and b < c`.
- `==` compares by value for numbers, strings, lists, tuples, dicts, dataclasses. `nan == nan` is `False`, but `[x] == [x]` is `True` when `x` is the same NaN object (identity is checked first in containers).
- `+` concatenates strings and lists; `*` repeats them (`"ab" * 2`). String comparison is by Unicode code point.
- `and`/`or` short-circuit and return one of their operands (`0 or 5 == 5`).
- Lists `[a, b]`, comprehensions `[x * x for x in xs if x > 0]`, dict comprehensions `{k: v for ...}`.

## P7. Control flow

```python
if n < 0:
    sign = -1
elif n == 0:
    sign = 0
else:
    sign = 1
```

- `for x in xs:` iterates any iterable; `for i in range(a, b):` gives `a` to `b - 1`; `enumerate(xs)` gives `(index, value)`; `zip(a, b)` stops at the shorter. `while cond:` loops. `break`, `continue`, and `for ... else` exist.
- `match` (structural pattern matching) is available but not required; `if/elif` chains are usual. Python does **not** check that a `match` or `if` chain is exhaustive.
- Accumulating: `total = 0` then `total += x` in a loop, or `sum(xs)`.

## P8. Errors and exceptions

- Failures raise exceptions: `ValueError` (`int("x")`), `IndexError` (`xs[10]`), `KeyError` (`d["missing"]`), `ZeroDivisionError`, `TypeError`, `RecursionError`.
- Catch with `try: ... except ValueError: ...`. Raise with `raise ValueError("msg")`.
- An uncaught exception prints a traceback to standard error and exits with code 1.
- Safe lookups: `d.get(k)` (returns `None`), `d.get(k, default)`, `xs[i] if 0 <= i < len(xs) else None`.

## P9. Input and output

- Read all input: `data = sys.stdin.read()`. Lines: `sys.stdin.read().splitlines()` (handles LF and CRLF, no empty line after a final line ending). `input()` reads one line without its ending and raises `EOFError` at end of input. `for line in sys.stdin:` keeps the `"\n"` (use `line.rstrip("\n")`, and also `"\r"` for CRLF input).
- Standard input is opened in text mode with universal newlines: `\r\n` arrives as `\n`.
- `print(a, b)` writes the values separated by one space and ends with `"\n"`; `print(x, end="")` suppresses the newline. `sys.stdout.write(s)` writes exactly `s`. Output for many lines: `print("\n".join(lines))` (prints one `"\n"` even when `lines` is empty — check what the task wants for empty output).
- No files, network, clock, randomness, or environment access are needed or allowed in tasks. Output must be deterministic: do not print `set` iteration order or `id()` values.

## P10. Built-ins and standard library most tasks need

Conversion:
- `str(n)`; `str(True) == "True"` (Axiom prints `true`; follow the task's expected output, e.g. `str(b).lower()`).
- `repr(x)` / `str(x)` for floats give the shortest round-tripping spelling: `1.0`, `0.1`, `1e+16`, `1.5e-07`, `inf`, `nan`, `-0.0`. `f"{x:.2f}"` for a fixed number of decimals (rounds half to even on the binary value).
- `float(n)`; `int(x)` truncates a float toward zero (`OverflowError` for inf, `ValueError` for nan).
- `int(s)`: accepts surrounding whitespace, a leading `+` or `-`, leading zeros (`int("007") == 7`), underscores between digits (`"1_000"`), and non-ASCII decimal digits; otherwise raises `ValueError`. `float(s)` similarly accepts `"inf"`, `"nan"`, `" 2.5 "`.

Numbers: `abs`, `min`, `max` (also on iterables, `key=`), `sum`, `round(x)` (half to even: `round(2.5) == 2`), `divmod`, `pow(a, b, m)`, `math.sqrt` (raises `ValueError` for negatives), `math.isqrt`, `math.inf`, `math.gcd`.

Strings (indices count code points):
- `len(s)`, `list(s)`, `s[i]`, `s[a:b]`.
- `s.split(sep)`: n separators give n + 1 parts, so `"".split(",") == [""]` and `"a,,b".split(",") == ["a", "", "b"]`; `sep` must not be empty. **`s.split()` without an argument is different**: it splits on runs of any whitespace and drops empty parts (`"".split() == []`, `" a  b ".split() == ["a", "b"]`).
- `sep.join(parts)` (all parts must be `str`), `s.strip()` (all Unicode whitespace), `s.lower()`, `s.upper()` (all Unicode letters), `s in t`, `s.startswith(p)`, `s.endswith(p)`, `s.replace(a, b)`, `s.count(p)`, `s.find(p)` (−1 if absent), `s.isdigit()`.

Lists: `len`, `xs[i]` (raises `IndexError`), `xs.append(x)` (mutates, returns `None`), `xs + ys`, slicing `xs[a:b]` (clamped, never raises), `reversed(xs)`, `xs[::-1]`, `sorted(xs, key=..., reverse=...)` (**stable**, returns a new list), `xs.sort()` (in place, returns `None`), `list(range(a, b))`, `any`, `all`, `filter`, `map`.

Dicts: `d[k] = v` (adds, or replaces keeping the original position), `d.get(k, default)`, `k in d`, `del d[k]` / `d.pop(k, None)` (a key added again after removal goes to the end), `len(d)`, `list(d)` / `d.keys()`, `d.items()` in insertion order. Useful: `collections.Counter`, `collections.defaultdict(int)`, `collections.deque`, `heapq`, `itertools`, `functools.reduce`, `bisect`.

## P11. Numeric arrays (counterpart of Axiom's `tensor` module)

No NumPy. Represent a matrix as a list of rows (`list[list[float]]`). Shape `(len(m), len(m[0]))`. Elementwise add: `[[a + b for a, b in zip(r, s)] for r, s in zip(m, n)]`. Matrix product: `[[sum(a * b for a, b in zip(row, col)) for col in zip(*n)] for row in m]`. Check shapes yourself: `zip` silently truncates mismatched lengths.

## P12. Tests

Self-tests are optional: `assert cond, "message"` raises `AssertionError` (exit code 1 if uncaught); `assert` statements are skipped under `python3 -O`. The benchmark grades only standard output and exit code.

## P13. Evaluation order and determinism

- Expressions are evaluated left to right; arguments before the call; `and`, `or`, `if` expressions and comprehensions' conditions skip evaluation.
- Same input must give byte-identical output: sort keys before printing anything that came from a `set`; `dict` order is insertion order and is deterministic; `hash()` of strings changes between runs.

## P14. Exit codes

`0` normal end · `1` uncaught exception (traceback on standard error), **and also** a syntax error found before running (`SyntaxError`, `IndentationError`; checked by CPython 3.12) · `2` only for a bad command line · `sys.exit(n)` exits with `n` (`sys.exit("msg")` prints `msg` to standard error and exits 1). A syntax error anywhere in the file prevents the whole program from running and reports one error (the first the parser meets). Other mistakes (undefined names, wrong types) are found only when the line runs.

## P15. Edge cases that affect benchmark tasks

- Empty input: `sys.stdin.read()` is `""`; `"".splitlines() == []`; `"".split() == []`; `"".split("\n") == [""]`.
- Trailing newline: input usually ends with `"\n"`; `splitlines()` drops it; `split("\n")` leaves a final `""`.
- CRLF input arrives as LF through `sys.stdin` text mode; `sys.stdin.buffer` would keep `\r`.
- Extra spaces: `int(" 12 ")` works but `int("1 2")` does not; prefer `line.split()` for space-separated numbers.
- Large numbers never overflow; if a task specifies 64-bit range errors, check `-2**63 <= n < 2**63` yourself.
- Integer division and modulo of negatives follow floor rules (P6); Axiom truncates toward zero.
- Float printing: `print(0.1 + 0.2)` gives `0.30000000000000004`; use the format the task asks for.
- `round()` is half-to-even; `int()` truncates.
- Sorting strings is by code point: uppercase before lowercase (`"Z" < "a"`).
- Deep recursion over ~1,000 levels raises `RecursionError`; prefer loops for long inputs.
- Output of an empty list via `"\n".join([])` is `""`; `print("")` still writes `"\n"`.

## P16. Example

Count words from standard input (any whitespace), print `word count` lines in first-seen order:

```python
import sys

def main() -> None:
    counts: dict[str, int] = {}
    for line in sys.stdin.read().splitlines():
        for w in line.split():
            counts[w] = counts.get(w, 0) + 1
    for w, c in counts.items():
        print(w, c)

if __name__ == "__main__":
    main()
```
