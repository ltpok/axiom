"""H2 reproduction + root-cause evidence on a given source dir.
Usage: python3 h2_rootcause.py <dir> <max_nodes>
Doubling DAG (compact): node k = add(prev, prev). For each n: compile time, number of lower() calls,
number of distinct instructions, and total tuple elements visited by hashing the cache keys (counted by
walking each looked-up key's expanded tree size). Pre-registered (HYPOTHESIS from Phase 0/1B profile):
lower calls ~2n (linear), instructions = n+1, but expanded-tree size of the output key = 2^n → time ~2x per node."""
import sys, time
sys.path.insert(0, sys.argv[1])
from axiom import TensorSpec
import compiler
from compact import compile_compact
S2 = {n: TensorSpec((2, 2)) for n in ('x', 'w', 'b')}
def src(n): return 'A00 ' + ' '.join(f'A{{{i}}}{{{i}}}' if i >= 10 else f'A{i}{i}' for i in range(3, 3 + n - 1))
def tree_size(t, memo=None):
    # size of t if fully expanded (what tuple hash/eq must traverse), computed with sharing-aware memo
    memo = {} if memo is None else memo
    k = id(t)
    if k in memo: return memo[k]
    s = 1 if t[0] == 'name' else 1 + tree_size(t[1], memo) + tree_size(t[2], memo)
    memo[k] = s; return s
orig = compiler.Compiler.compile_tree
for n in range(2, int(sys.argv[2]) + 1, 2):
    stats = {}
    def wrapped(self, tree):
        stats['out_tree_size'] = tree_size(tree)
        return orig(self, tree)
    compiler.Compiler.compile_tree = wrapped
    import cProfile, pstats, io
    pr = cProfile.Profile(); t = time.perf_counter(); pr.enable(); p = compile_compact(src(n), S2); pr.disable(); dt = time.perf_counter() - t
    st = pstats.Stats(pr); lower = [v for k, v in st.stats.items() if k[2] == 'lower']
    calls = lower[0][1] if lower else None; tottime = lower[0][2] if lower else None
    print(f'n={n} compile_s={dt:.4f} instrs={len(p.code)} lower_calls={calls} lower_self_s={tottime:.4f} expanded_output_tree_nodes={stats["out_tree_size"]}', flush=True)
