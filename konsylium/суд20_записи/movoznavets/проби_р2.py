import subprocess, sys, os
# проби_р2.py ФАЙЛ_ПРОБ — як помилки.py, але в теку р2/ і для чернетки раунду 2: еталон, Атанор, Альбедо (код і вивід)
D = os.path.dirname(os.path.abspath(__file__))
src = open(sys.argv[1], encoding='utf-8').read()
cases = [c.split('\n', 1) for c in src.split('### ')[1:]]
os.makedirs(os.path.join(D, 'р2'), exist_ok=True)
for name, body in cases:
    name = name.strip()
    p = os.path.join(D, 'р2', name.replace(' ', '_').replace('/', '_') + '.ngr')
    open(p, 'w', encoding='utf-8').write('🜂\n' + body.rstrip('\n') + '\n')
    out = {}
    for t in ('нгр18_еталон', 'ngr18', 'альбедо18'):
        r = subprocess.run([os.path.join(D, '..', t + '.sh'), p], capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        out[t] = (r.returncode, r.stdout.strip().replace('\n', ' | ')[:300], r.stderr.strip().replace('\n', ' | ')[:600])
    e, a, b = out['нгр18_еталон'], out['ngr18'], out['альбедо18']
    print(f'### {name}\n  еталон {e[0]}: {e[1]} {e[2]}')
    if a != e: print(f'  АТАНОР ІНАКШЕ {a[0]}: {a[1]} {a[2]}')
    if b[:2] != e[:2]: print(f'  АЛЬБЕДО ІНАКШЕ {b[0]}: {b[1]} {b[2][:300]}')
