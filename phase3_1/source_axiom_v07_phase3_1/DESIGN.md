# Axiom — design notes

Package version: `axiom.__version__` = `0.7.0+audit.p3` (single source, Phase 3 L6): the owner's v07 compact release plus the audit fixes of Phases 1A–3 (see the bridge repo). Wire formats are versioned separately and unchanged: Structured IR 0.1, Compact encoding 0.1. `test_results.txt` (51 tests, 0.4.1) and `test_v07_results.txt` (64 tests) are historical author logs, not the current suite.

## Historical: 0.4.1 correctness patch

Research prototype; Python 3 and NumPy remain dependencies. This patch does not claim production readiness or performance superiority.

## Changes
- Compiler solver re-evaluates nested broadcast expressions after equality unification. Static contradictions fail during compilation; resolved static dimensions become integers.
- Native Program exposes `input_order`, the declared input order. The C ABI `axiom_run(const double **in, double **v)` uses that order for `in`; `v` is indexed by IR instruction ID. Caller allocates all buffers. Native subset is static rank-2 float64 without elementwise broadcasting. Unproven guards are rejected.
- Graph and Compiler compilation translate recursion-limit failures into `AxiomError`. Deep valid expressions may still be rejected; this is not an iterative compiler.
- Both runtimes reject ndarray subclasses, including `np.matrix`; Graph gradients require an exact ndarray seed. No implicit dtype conversion.
- Graph validates all declared inputs; Compiler Runtime validates only referenced inputs. This intentional legacy divergence remains until unified compiler architecture.

## Reproduction
`OPENBLAS_NUM_THREADS=1 python -m unittest -v`

Environment used: Python 3.13.5, NumPy 2.3.5, Debian cc 14.2.0. See test_results.txt. Native tests require a C compiler and run on Linux with a shared library. The C ABI is unchecked and experimental.

## Remaining limitations
Two compiler paths and separate solvers remain. Native backend lacks dynamic shapes, broadcasting, memory management, ownership and GPU support. No benchmark against Rust. Recursion handling converts errors but does not remove recursion limits. No formal safety proof. F5 parser complexity was not addressed.
