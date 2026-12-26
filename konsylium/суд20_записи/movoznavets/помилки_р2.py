import subprocess, sys, os, re
# помилки_р2.py — проганяє всі проби/*.ngr (раунд 1) на новій копії: еталон 1.8, Атанор 1.8; друкує у форматі помилки1–3.txt
D = os.path.dirname(os.path.abspath(__file__))
from concurrent.futures import ThreadPoolExecutor
files = sorted(f for f in os.listdir(os.path.join(D, 'проби')) if f.endswith('.ngr'))
def one(f):
    p = os.path.join(D, 'проби', f)
    out = {}
    for t in ('нгр18_еталон', 'ngr18'):
        r = subprocess.run([os.path.join(D, '..', t + '.sh')] + [p], capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        out[t] = (r.returncode, r.stdout.strip().replace('\n', ' | ')[:300], r.stderr.strip().replace('\n', ' | ')[:500])
    return f, out
with ThreadPoolExecutor(4) as ex:
    for f, out in ex.map(one, files):
        e, a = out['нгр18_еталон'], out['ngr18']
        print(f'### {f[:-4]}\n  еталон {e[0]}: {e[1]} {e[2]}')
        if a != e: print(f'  АТАНОР ІНАКШЕ {a[0]}: {a[1]} {a[2]}')
