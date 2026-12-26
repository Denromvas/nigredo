#!/usr/bin/env python3
"""Проби раунду 1 на старій і новій копії: еталон-1 ↔ еталон-2 ↔ Атанор-2 ↔ Альбедо-2 (вивід, код; для етал./Атанора — слід)."""
import json, os, subprocess, sys, tempfile, glob, concurrent.futures as cf
S = '/home/claude/nigredo/konsylium/суд20_записи/skeptyk'
J = '/home/claude/nigredo/konsylium/суд20_записи'
EX = {'е1': ['python3', '/home/claude/суд20/заморожена/interpreter/ngr.py'],
      'е2': [J + '/нгр18_еталон.sh'], 'а2': [J + '/ngr18.sh'], 'ал2': [J + '/альбедо18.sh'], '17': [J + '/ngr17.sh']}
env = dict(os.environ, NIGREDO_HOME=S + '/дім2')
def norm(p):
    try:
        out = []
        for l in open(p):
            d = json.loads(l)
            for k in ('час', 'запуск', 'хеш', 'попередній', 'версія', 'інтерпретатор', 'sha256'): d.pop(k, None)
            out.append(d)
        return json.dumps(out, ensure_ascii=False, sort_keys=True)
    except FileNotFoundError:
        return None
def run(x, prog, td, extra):
    tr = os.path.join(td, x + '.слід')
    args = EX[x] + [prog] + (['--слід', tr] if x != 'ал2' else []) + extra
    try:
        r = subprocess.run(args, cwd=os.path.dirname(prog), env=env, capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return ('час', '', '', None)
    return (r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace'), norm(tr))
def one(prog):
    with tempfile.TemporaryDirectory() as td:
        return prog, {x: run(x, prog, td, []) for x in EX}
progs = sorted(sys.argv[1:])
for prog, R in cf.ThreadPoolExecutor(6).map(one, progs):
    e1, e2, a2, al = R['е1'], R['е2'], R['а2'], R['ал2']
    f = []
    if e1 != e2: f.append('е1≠е2')
    if e2 != a2: f.append('е2≠а2')
    if al[0] != 120 and (al[0], al[1]) != (e2[0], e2[1]): f.append('ал≠е2')
    tag = ' '.join(f) or 'однаково'
    print(f'{os.path.relpath(prog, S)}: е2 код {e2[0]}; ал {al[0]}; 17 код {R["17"][0]}; {tag}')
    for nm, u, v in (('е1/е2', e1, e2), ('е2/а2', e2, a2), ('е2/ал', e2, al)):
        if nm in ('е1/е2', 'е2/а2') and u == v: continue
        if nm == 'е2/ал' and (al[0] == 120 or (u[0], u[1]) == (v[0], v[1])): continue
        for i, lab in enumerate(('код', 'stdout', 'stderr', 'слід')):
            if nm == 'е2/ал' and i > 1: break
            if u[i] != v[i]:
                print(f'   {nm} {lab}: {str(u[i])[-260:]!r}\n      ↔ {str(v[i])[-260:]!r}')
    if al[0] == 120: print(f'   альбедо 120: {al[2].strip()[-160:]!r}')
