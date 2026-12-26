#!/usr/bin/env python3
"""звір.py ПРОГ [прапорці…] — запускає Атанор (ngr18), еталон 1.8, і, з --17, норму 1.7; порівнює stdout, stderr, код, слід."""
import json, os, subprocess, sys, tempfile
D = os.path.dirname(os.path.abspath(__file__))
os.environ['NIGREDO_HOME'] = os.path.join(D, 'home')
args = sys.argv[1:]
with17 = '--17' in args
if with17: args.remove('--17')
runs = [('атанор', '../ngr18.sh'), ('еталон', '../нгр18_еталон.sh')] + ([('1.7', '../ngr17.sh')] if with17 else [])
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'інтерпретатор', 'sha256', 'версія'}
res = {}
for nm, sh in runs:
    tf = tempfile.mktemp(dir=os.path.join(D, 'сл'))
    a = list(args)
    if '--' in a:
        i = a.index('--'); a = a[:i] + ['--слід', tf] + a[i:]
    else:
        a = a + ['--слід', tf]
    p = subprocess.run([os.path.join(D, sh)] + a, cwd=D, capture_output=True, text=True, timeout=600)
    tr = []
    if os.path.exists(tf):
        for l in open(tf):
            x = json.loads(l); tr.append({k: v for k, v in x.items() if k not in SKIP}); 
        interp = json.loads(open(tf).readline()).get('інтерпретатор', '')[:12]
        os.remove(tf)
    else:
        interp = '-'
    res[nm] = (p.returncode, p.stdout, p.stderr, tr, interp)
base = res['еталон']
for nm, r in res.items():
    print(f'[{nm}] код {r[0]} інтерпретатор {r[4]} записів сліду {len(r[3])}')
print('--- stdout (еталон):'); print(base[1].rstrip()[:3000])
if base[2].strip(): print('--- stderr (еталон):'); print(base[2].rstrip()[:3000])
for nm, r in res.items():
    if nm == 'еталон': continue
    for i, what in ((0, 'код'), (1, 'stdout'), (2, 'stderr'), (3, 'слід')):
        if r[i] != base[i]:
            print(f'!!! {nm} ≠ еталон: {what}')
            if i in (1, 2): print('    ', repr(r[i][:1500]))
            if i == 3:
                for j, (a, b) in enumerate(zip(r[3], base[3])):
                    if a != b: print('     запис', j+1, nm, json.dumps(a, ensure_ascii=False)[:600]); print('     запис', j+1, 'ет', json.dumps(b, ensure_ascii=False)[:600]); break
                if len(r[3]) != len(base[3]): print('     довжина', len(r[3]), len(base[3]))
