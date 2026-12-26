#!/usr/bin/env python3
"""Раунд 3: E1 — еталон раунду 2 (заморожена2), E2 — еталон раунду 3, A2 — Атанор (обгортка раунду 3), AL2 — Альбедо.
рег.py ВИХІД.json ПРОБА…  (cwd — тека судді)"""
import json, subprocess, sys, os, shutil
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.join(D, 'дім3'); os.makedirs(HOME, exist_ok=True)
EX = {'E1': ['python3', '/home/claude/суд20/заморожена2/interpreter/ngr.py'],
      'E2': [os.path.join(D, '../нгр18_еталон.sh')],
      'A2': [os.path.join(D, '../ngr18.sh')],
      'AL2': [os.path.join(D, '../альбедо18.sh')]}
SKIP = {'час', 'запуск', 'хеш', 'попередній', 'програма', 'sha256', 'версія', 'тека'}
TD = os.path.join(D, 'р3', 'сліди'); os.makedirs(TD, exist_ok=True)
out, progs = sys.argv[1], sys.argv[2:]
res = {}
for p in progs:
    for ex, cmd in EX.items():
        tr = os.path.join(TD, p.replace('/', '_') + f'.{ex}.jsonl')
        for f in (tr, tr + '.дані'):
            if os.path.isdir(f): shutil.rmtree(f)
            elif os.path.exists(f): os.remove(f)
        env = dict(os.environ, NIGREDO_HOME=HOME)
        try:
            r = subprocess.run(cmd + ['--слід', tr, p], cwd=D, capture_output=True, text=True, env=env, timeout=300, stdin=subprocess.DEVNULL)
            rc, so, se = r.returncode, r.stdout, r.stderr
        except subprocess.TimeoutExpired:
            rc, so, se = 'timeout', '', ''
        t, interp = [], ''
        if os.path.exists(tr):
            for x in open(tr, encoding='utf-8'):
                if x.strip():
                    d = json.loads(x)
                    if d.get('подія') == 'початок': interp = d.get('інтерпретатор', '')
                    t.append({k: v for k, v in d.items() if k not in SKIP and not (d.get('подія') == 'початок' and k == 'інтерпретатор')})
        res[f'{p}|{ex}'] = dict(rc=rc, out=so, err=se.replace('1.7', '1.X'), trace=t, interp=interp[:12])
json.dump(res, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
def key(r): return (r['rc'], r['out'], r['trace'])
for p in progs:
    e1, e2, a2, al = (res[f'{p}|{x}'] for x in EX)
    notes = []
    if key(e1) != key(e2) or e1['err'] != e2['err']:
        notes.append('E1≠E2' + (' (лише stderr)' if key(e1) == key(e2) else ''))
    if key(e2) != key(a2) or e2['err'] != a2['err']:
        notes.append('E2≠A2' + (' (лише stderr)' if key(e2) == key(a2) else ''))
    if al['rc'] != 120 and (al['rc'], al['out']) != (e2['rc'], e2['out']):
        notes.append(f'E2≠AL2 (код {al["rc"]})')
    print(f'{p}: E1 {e1["rc"]} E2 {e2["rc"]} A2 {a2["rc"]}/{a2["interp"][:6]} AL2 {al["rc"]}  ' + ('; '.join(notes) or 'однаково'))
