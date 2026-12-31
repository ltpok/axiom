import sys, shutil; sys.path.insert(0, sys.argv[1])
import benchmark_v07 as B
for cc_present in (True, False):
    if not cc_present: B.shutil.which = lambda name: None
    for it, nat in ((2, 1), (2, -1), (1, 0), (2, 0)):
        try: r = B.run(it, nat, 'o200k_base', cases=['linear']); out = 'returned result'
        except Exception as e: out = f'{type(e).__name__}: {e}'
        print(f'cc_present={cc_present} iterations={it} native_iterations={nat}: {out}')
