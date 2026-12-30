import sys, unittest, importlib
sys.path.insert(0, '.')
base = open('compiler.py').read()
M = {'no_invalidation': ("        if self._in_term.get(r): self._memo.clear()", "        pass"),
     'no_flag_merge': ("            if self._in_term.pop(rb,False): self._in_term[ra]=True\n", ""),
     'no_flag_on_intern': ("                if isinstance(leaf,Dim): self._in_term[self.root(leaf)]=True", "                pass"),
     'memo_noninterned': ("interned=self._terms.get((d.left,d.right)) is d", "interned=True"),
     'no_runtime_memo_store': ("memo[d]=b if a==1 else a; return memo[d]", "return b if a==1 else a")}
for name, (o, n) in M.items():
    assert base.count(o) == 1, name
    open('compiler.py', 'w').write(base.replace(o, n))
    for m in [k for k in sys.modules if k in ('compiler', 'test_phase1b', 'test_phase1a', 'test_regression', 'test_compiler', 'test_symbolic')]: del sys.modules[m]
    suite = unittest.defaultTestLoader.loadTestsFromNames(['test_phase1b', 'test_phase1a', 'test_compiler', 'test_symbolic', 'test_regression'])
    r = unittest.TextTestRunner(stream=open('/dev/null', 'w'), verbosity=0).run(suite)
    print(f'{name}: failures={len(r.failures)} errors={len(r.errors)} killed={bool(r.failures or r.errors)}', [f[0].id().split(".")[-1] for f in r.failures + r.errors][:4], flush=True)
open('compiler.py', 'w').write(base)
