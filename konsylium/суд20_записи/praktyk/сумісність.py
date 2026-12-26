#!/usr/bin/env python3
"""1.7 (еталон) проти чернетки 1.8 на корпусі: код, stdout, stderr, слід (без часу, хешів, версії, інтерпретатора).
сумісність.py [-P N] [--без-сліду] [--чернетка A|E] СПИСОК_ФАЙЛІВ ВИХІД"""
import json, subprocess, sys, os, concurrent.futures as cf, hashlib
D = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
P = 3; trace = True; dr = 'A'
while args and args[0].startswith('-'):
    a = args.pop(0)
    if a == '-P': P = int(args.pop(0))
    elif a == '--без-сліду': trace = False
    elif a == '--чернетка': dr = args.pop(0)
lst, out = args
EX = {k: os.path.join(D, v) for k, v in {'17': '../ngr17.sh', 'A': '../ngr18.sh', 'E': '../нгр18_еталон.sh'}.items()}
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'sha256', 'версія', 'інтерпретатор', 'тека', 'програма'}
TD = os.path.join(D, 'сліди_сум'); os.makedirs(TD, exist_ok=True)
def run(ex, p):
    h = hashlib.sha1(p.encode()).hexdigest()[:12]
    cmd = [EX[ex]]
    tr = os.path.join(TD, f'{h}.{ex}.{os.getpid()}.jsonl')
    k = 0
    while os.path.exists(tr) or os.path.exists(tr + '.дані'):
        k += 1; tr = os.path.join(TD, f'{h}.{ex}.{k}.jsonl')
    if trace: cmd += ['--слід', tr]
    cmd += [p]
    try:
        r = subprocess.run(cmd, cwd=D, capture_output=True, timeout=40, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return ('timeout', b'', b'', [])
    t = []
    if trace and os.path.exists(tr):
        for x in open(tr, encoding='utf-8', errors='replace'):
            if x.strip():
                try: d = json.loads(x)
                except Exception: t.append(x); continue
                t.append({k: v for k, v in d.items() if k not in SKIP})
    return (r.returncode, r.stdout, r.stderr.replace(b'1.7', b'1.X').replace(b'1.8', b'1.X'), t)
def one(p):
    a = run('17', p); b = run(dr, p)
    st = 'same' if a == b else ('timeout' if 'timeout' in (a[0], b[0]) else 'DIFF')
    det = ''
    if st == 'DIFF':
        for nm, i in (('код', 0), ('stdout', 1), ('stderr', 2)):
            if a[i] != b[i]: det += f' {nm}: {a[i][-200:] if isinstance(a[i], bytes) else a[i]!r} | {b[i][-200:] if isinstance(b[i], bytes) else b[i]!r};'
        if a[3] != b[3]:
            for k, (x, y) in enumerate(zip(a[3], b[3])):
                if x != y: det += f' слід №{k+1}: {json.dumps(x, ensure_ascii=False)[:300]} | {json.dumps(y, ensure_ascii=False)[:300]}'; break
            if len(a[3]) != len(b[3]): det += f' довжина сліду {len(a[3])} {len(b[3])}'
    return p, st, a[0], det
files = [x.strip() for x in open(lst, encoding='utf-8') if x.strip()]
from collections import Counter
c = Counter()
with open(out, 'w', encoding='utf-8') as f, cf.ThreadPoolExecutor(P) as ex:
    for p, st, rc, det in ex.map(one, files):
        c[st] += 1; c[f'код17={rc}'] += 1
        if st != 'same': f.write(f'{st} {p}{det}\n'); f.flush()
    f.write(f'ПІДСУМОК {dict(c)}\n')
print(dict(c))
