#!/usr/bin/env python3
import json, os, subprocess, sys, tempfile, glob, concurrent.futures as cf
D = os.path.dirname(os.path.abspath(__file__))
Z = '/home/claude/суд20/заморожена2'
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'інтерпретатор', 'версія'}
progs = sorted(glob.glob(Z+'/examples/*.ngr') + glob.glob(Z+'/tests/помилки/*.ngr') + glob.glob(Z+'/tests/сумісність/**/*.ngr', recursive=True) + glob.glob(Z+'/tests/модулі_з_мережі/**/*.ngr', recursive=True))
runs = [('1.7', '../ngr17.sh'), ('ет18', '../нгр18_еталон.sh'), ('ат18', '../ngr18.sh')]
def one(p):
    out = {}
    for nm, sh in runs:
        home = tempfile.mkdtemp(dir=D+'/tmp')
        tf = home + '/слід.jsonl'
        try:
            r = subprocess.run([os.path.join(D, sh), p, '--слід', tf, '--кроки', '20000000'], cwd=os.path.dirname(p), capture_output=True, text=True, timeout=120, env=dict(os.environ, NIGREDO_HOME=home+'/h'))
            tr = []
            if os.path.exists(tf):
                for l in open(tf):
                    x = json.loads(l); tr.append({k: v for k, v in x.items() if k not in SKIP})
            out[nm] = (r.returncode, r.stdout, r.stderr.replace('1.8', 'X').replace('1.7', 'X'), tr)
        except subprocess.TimeoutExpired:
            out[nm] = ('timeout',)
        subprocess.run(['rm', '-rf', home])
    return p, out
bad = 0; n = 0
with cf.ThreadPoolExecutor(3) as ex:
    for p, out in ex.map(one, progs):
        n += 1
        b = out['1.7']
        for nm in ('ет18', 'ат18'):
            r = out[nm]
            for i, w in ((0, 'код'), (1, 'stdout'), (2, 'stderr'), (3, 'слід')):
                if len(r) <= i or len(b) <= i or r[i] != b[i]:
                    bad += 1
                    print(f'≠ {os.path.relpath(p, Z)} [{nm} проти 1.7] {w}:', repr(r[i])[:300] if len(r) > i else r, '|1.7:', repr(b[i])[:300] if len(b) > i else b)
print(f'програм {n}, розбіжностей {bad}')
