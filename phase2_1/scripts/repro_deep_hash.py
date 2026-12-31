"""Direct compile_tree on a 300,000-deep chain, run in a child process (crash isolation). python3 repro_deep_hash.py <dir>"""
import sys, subprocess
code = f"""
import sys; sys.path.insert(0, {sys.argv[1]!r})
from compiler import Compiler; from axiom import TensorSpec
t=('name','x')
for _ in range(300000): t=('+',t,('name','x'))
try: Compiler({{'x':TensorSpec((2,2))}}).compile_tree(t); print('OK')
except Exception as e: print(type(e).__module__+'.'+type(e).__name__, str(e)[:60])
"""
r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
print(f'{sys.argv[1]}: rc={r.returncode} stdout={r.stdout.strip()!r}')
