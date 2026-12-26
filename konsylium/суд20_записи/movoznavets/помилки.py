import subprocess, sys, os, json
# помилки.py ФАЙЛ_ПРОБ — кожна проба: рядок «### назва», далі текст програми (без печатки — 🜂 додається). Пише код і stderr обох виконавців.
D = os.path.dirname(os.path.abspath(__file__))
src = open(sys.argv[1], encoding='utf-8').read()
extra = sys.argv[2:]
cases = [c.split('\n', 1) for c in src.split('### ')[1:]]
os.makedirs(os.path.join(D, 'проби'), exist_ok=True)
for name, body in cases:
    name = name.strip()
    p = os.path.join(D, 'проби', name.replace(' ', '_').replace('/', '_') + '.ngr')
    open(p, 'w', encoding='utf-8').write('🜂\n' + body.rstrip('\n') + '\n')
    out = {}
    for t in ('нгр18_еталон', 'ngr18', 'ngr17'):
        r = subprocess.run([os.path.join(D, '..', t + '.sh')] + extra + [p], capture_output=True, text=True, timeout=300)
        out[t] = (r.returncode, r.stdout.strip().replace('\n', ' | ')[:300], r.stderr.strip().replace('\n', ' | ')[:500])
    e, a, s = out['нгр18_еталон'], out['ngr18'], out['ngr17']
    print(f'### {name}\n  еталон {e[0]}: {e[1]} {e[2]}')
    if a != e: print(f'  АТАНОР ІНАКШЕ {a[0]}: {a[1]} {a[2]}')
    if '-17' in os.environ.get('SHOW17', ''): print(f'  1.7 {s[0]}: {s[2][:150]}')
