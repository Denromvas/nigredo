import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
# три_р3.py ФАЙЛИ… — еталон, Атанор, Альбедо на наявних пробах (код і вивід); друкує розбіжності між виконавцями
D = os.path.dirname(os.path.abspath(__file__))
def one(p):
    out = {}
    for t in ('нгр18_еталон', 'ngr18', 'альбедо18'):
        r = subprocess.run([os.path.join(D, '..', t + '.sh'), os.path.basename(p)], cwd=os.path.dirname(os.path.abspath(p)), capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        out[t] = (r.returncode, r.stdout.strip().replace('\n', ' | ')[:300], r.stderr.strip().replace('\n', ' | ')[:500])
    return p, out
n = da = db = 0
with ThreadPoolExecutor(4) as ex:
    for p, out in ex.map(one, sys.argv[1:]):
        n += 1
        e, a, b = out['нгр18_еталон'], out['ngr18'], out['альбедо18']
        print(f'### {p}\n  еталон {e[0]}: {e[1]} {e[2]}')
        if a != e: da += 1; print(f'  АТАНОР ІНАКШЕ {a[0]}: {a[1]} {a[2]}')
        if b[:2] != e[:2]: db += 1; print(f'  АЛЬБЕДО ІНАКШЕ {b[0]}: {b[1]} {b[2][:300]}')
print(f'проб: {n}; Атанор інакше: {da}; Альбедо інакше (код/вивід): {db}')
